#!/usr/bin/env python3
"""Check native-entry rejection boundaries using an actual erased-FWD unit.

Control modules are never offered to the runtime. LLVM constructs each typed
mutation; Python only runs the ordinary checker and records its diagnoses.
"""
import argparse
import csv
import json
from pathlib import Path
import shlex
import subprocess

GENERATOR = r'''
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Transforms/Utils/Cloning.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext c;SMDiagnostic diagnostic;auto m=parseIRFile(argv[1],diagnostic,c);
 if(!m)return 3;auto *f=m->getFunction(argv[2]);unsigned variant=std::stoul(argv[3]);
 if(!f||f->isDeclaration()||f->arg_empty()||!f->getArg(0)->getType()->isIntegerTy(64))return 4;
 auto *saved=f->getMetadata("ebpfos.source.value-abi");
 auto *logical=saved?dyn_cast<DISubroutineType>(saved->getOperand(0)):nullptr;
 if(!logical||logical->getTypeArray().size()<2)return 5;
 auto *pointer=dyn_cast<DIDerivedType>(logical->getTypeArray()[1]);
 auto *record=pointer?dyn_cast<DICompositeType>(pointer->getBaseType()):nullptr;
 if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||!record||!record->isForwardDecl())return 6;
 if(variant==1){IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());b.CreateAdd(f->getArg(0),b.getInt64(1),"executable.address.use");}
 if(variant==9||variant==10){
  SmallVector<Type *,4> args;for(auto &a:f->args())args.push_back(a.getType());
  args[0]=variant==9?static_cast<Type *>(Type::getInt32Ty(c)):PointerType::get(c,0);
  std::string name=f->getName().str();f->setName(name+".prior");
  auto *next=Function::Create(FunctionType::get(f->getReturnType(),args,false),f->getLinkage(),name,m.get());
  next->setAttributes(f->getAttributes());next->setCallingConv(f->getCallingConv());
  ValueToValueMapTy map;unsigned i=0;for(auto &a:f->args())map[&a]=next->getArg(i++);
  SmallVector<ReturnInst *,4> returns;CloneFunctionInto(next,f,map,CloneFunctionChangeType::LocalChangesOnly,returns);
  f->eraseFromParent();f=next;
 }
 DIBuilder debug(*m,true);DIType *replacement=pointer;
 if(variant==2||variant==3||variant==11){
  auto *other=debug.createForwardDecl(variant==3?dwarf::DW_TAG_union_type:dwarf::DW_TAG_structure_type,
    variant==2?record->getName().str()+"_different":record->getName(),record->getScope(),record->getFile(),record->getLine(),0,variant==11?64:0);
  replacement=debug.createPointerType(other,64);
 }
 if(variant==4)replacement=debug.createPointerType(record,32);
 if(variant==5)replacement=debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,record),64);
 if(variant==6)replacement=debug.createPointerType(debug.createStructType(record->getScope(),record->getName(),record->getFile(),record->getLine(),64,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({})),64);
 if(variant==7)replacement=debug.createTypedef(pointer,"opaque_address_alias",record->getFile(),record->getLine(),record->getScope());
 if(variant==8)replacement=debug.createPointerType(debug.createTypedef(record,"opaque_record_alias",record->getFile(),record->getLine(),record->getScope()),64);
 if(variant==12)replacement=debug.createPointerType(record,64,0,1);
 SmallVector<Metadata *,4> types;for(auto *type:logical->getTypeArray())types.push_back(type);
 types[1]=replacement;auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray(types));
 f->setMetadata("ebpfos.source.value-abi",MDNode::get(c,signature));debug.finalize();
 if(verifyModule(*m,&errs()))return 7;
 std::error_code error;raw_fd_ostream output(argv[4],error,sys::fs::OF_None);if(error)return 8;WriteBitcodeToFile(*m,output);
 return 0;
}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'before', 'input', 'image', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--function', required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    source = a.out/'generate.cpp'
    source.write_text(GENERATOR)
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'all'], text=True))
    build = ['clang++-18', str(source), *flags, '-std=c++17', '-O2', '-o', str(a.out/'generate')]
    q = subprocess.run(build, capture_output=True)
    (a.out/'build.json').write_text(json.dumps(dict(argv=build, rc=q.returncode,
        stdout=q.stdout.decode(), stderr=q.stderr.decode())))
    if q.returncode:
        raise RuntimeError(q.stderr.decode())
    names = ['unused_forward_address', 'executable_word_use', 'wrong_record_name',
             'wrong_record_kind', 'pointer_width', 'pointee_const', 'complete_source_record',
             'pointer_typedef', 'pointee_typedef', 'physical_word_width', 'physical_pointer',
             'forward_with_size', 'address_space']
    positive = {0, 7, 8}
    members = a.out/'members'
    members.write_text(a.function+'\n')
    rows = []
    for i, name in enumerate(names):
        unit = a.out/(name+'.bc')
        subprocess.run([str(a.out/'generate'), str(a.input), a.function, str(i),
                        str(unit)], check=True)
        for arm, tool in [('before', a.before), ('after', a.tool)]:
            report = a.out/(name+'-'+arm+'.json')
            argv = list(map(str, [tool, unit, a.image, members, report]))
            q = subprocess.run(argv, capture_output=True)
            (a.out/(name+'-'+arm+'-command.json')).write_text(json.dumps(dict(
                argv=argv, rc=q.returncode, stdout=q.stdout.decode(), stderr=q.stderr.decode())))
            expected = 0 if arm == 'after' and i in positive else 6
            assert q.returncode == expected, (name, arm, q.returncode, q.stderr.decode())
            data = json.loads(report.read_text())
            row = data['functions'][0]
            rows.append(dict(control=name, arm=arm, rc=q.returncode,
                status=row['status'], expected=expected, passed=1,
                scope='host compiler check; control never linked or executed'))
    with (a.out/'controls.csv').open('w', newline='') as f:
        c = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        c.writeheader()
        c.writerows(rows)
    print(len(names), 'controls /', len(rows), 'paired checker results pass')


if __name__ == '__main__':
    main()
