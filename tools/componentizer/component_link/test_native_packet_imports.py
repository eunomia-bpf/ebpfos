#!/usr/bin/env python3
"""Mutate actual native packet calls; check pointer/alias/ABI refusal boundaries."""
import argparse
import csv
import json
from pathlib import Path
import shlex
import subprocess

MUTATOR = r'''
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Operator.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
int main(int argc,char **argv){
 LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m)return 2;
 StringRef mode(argv[2]);CallInst *call=nullptr;StoreInst *store=nullptr;
 for(auto &f:*m)for(auto &i:instructions(f))if(auto *x=dyn_cast<CallInst>(&i))
  if(x->getFnAttr("ebpfos.scalar-tail").isStringAttribute() && x->getMetadata("ebpfos.native.entry"))call=x;
 if(!call)return 3;auto *callee=call->getCalledFunction();
 for(auto &i:instructions(call->getFunction()))if(auto *x=dyn_cast<StoreInst>(&i))
  if(isa<PtrToIntOperator>(x->getValueOperand()))store=x;
 if(!store)return 4;
 IRBuilder<> b(store);auto *word=b.getInt64Ty();
 if(mode=="integer-address")store->setOperand(0,ConstantInt::get(word,4096));
 else if(mode=="null")store->setOperand(0,ConstantInt::get(word,0));
 else if(mode=="volatile")store->setVolatile(true);
 else if(mode=="atomic")store->setAtomic(AtomicOrdering::Monotonic);
 else if(mode=="duplicate-store")b.CreateStore(store->getValueOperand(),store->getPointerOperand());
 else if(mode=="missing-store")store->eraseFromParent();
 else if(mode=="extra-read")b.CreateLoad(word,store->getPointerOperand());
 else if(mode=="captured"){
  auto f=m->getOrInsertFunction("packet_escape",FunctionType::get(b.getVoidTy(),{b.getPtrTy()},false));
  b.CreateCall(f,{call->getArgOperand(call->arg_size()-1)});
 }else if(mode=="second-call")call->clone()->insertBefore(call);
 else if(mode=="byval")call->addParamAttr(call->arg_size()-1,Attribute::getWithByValType(c,word));
 else if(mode=="not-native")callee->setSection(".text");
 else if(mode=="wrong-width"){
  auto attr=call->getFnAttr("ebpfos.scalar-tail").getValueAsString().str();auto p=attr.find("i64");if(p==std::string::npos)return 5;
  attr.replace(p,3,"i32");call->removeFnAttr("ebpfos.scalar-tail");call->addFnAttr(Attribute::get(c,"ebpfos.scalar-tail",attr));
 }else if(mode=="wrong-witness"){
  auto *node=callee->getMetadata("ebpfos.native.entry");SmallVector<Metadata *,4> values(node->operands());
  values[2]=ConstantAsMetadata::get(b.getInt32(1));auto *bad=MDNode::get(c,values);
  callee->setMetadata("ebpfos.native.entry",bad);call->setMetadata("ebpfos.native.entry",bad);
 }else if(mode=="address-space"){
  auto *bits=cast<PtrToIntOperator>(store->getValueOperand());
  auto *p=b.CreateAddrSpaceCast(bits->getPointerOperand(),PointerType::get(c,1));store->setOperand(0,b.CreatePtrToInt(p,word));
 }else if(mode=="non-dominating"){
  auto *block=BasicBlock::Create(c,"unreachable.packet.write",call->getFunction());
  IRBuilder<> dead(block);dead.CreateStore(store->getValueOperand(),store->getPointerOperand());dead.CreateUnreachable();store->eraseFromParent();
 }else if(mode!="original")return 6;
 if(verifyModule(*m,&errs()))return 7;
 std::error_code ec;raw_fd_ostream out(argv[3],ec,sys::fs::OF_None);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--members', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source, generator = args.out/'mutator.cpp', args.out/'mutator'
    source.write_text(MUTATOR)
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'all'], text=True))
    subprocess.run(['clang++-18', source, *flags, '-std=c++17', '-O2', '-o', generator], check=True)
    cases = ['original', 'null', 'integer-address', 'volatile', 'atomic', 'duplicate-store',
             'missing-store', 'extra-read', 'captured', 'second-call', 'byval',
             'not-native', 'wrong-width', 'wrong-witness', 'address-space', 'non-dominating']
    checks = []
    for case in cases:
        folder = args.out/case
        folder.mkdir()
        unit = folder/'input.bc'
        subprocess.run([generator, args.input.resolve(), case, unit], check=True)
        command = [str(p.resolve()) for p in [args.tool, unit, args.image, args.members, folder/'output.bc', folder/'report.json']]
        run = subprocess.run(command, capture_output=True)
        (folder/'command.json').write_text(json.dumps(dict(argv=command, rc=run.returncode,
            stdout=run.stdout.decode(), stderr=run.stderr.decode())))
        assert run.returncode == 0, (case, run.stderr.decode())
        report = json.loads((folder/'report.json').read_text())
        restored = sum(row.get('calls', 0) for row in report if row['status'] == 'native_packet_restored')
        assert restored == int(case in ['original', 'null']), (case, report)
        subprocess.run(['opt-18', '-passes=verify', folder/'output.bc', '-disable-output'], check=True)
        text = subprocess.check_output(['llvm-dis-18', folder/'output.bc', '-o', '-'], text=True)
        original = subprocess.check_output(['llvm-dis-18', unit, '-o', '-'], text=True)
        assert text.count('inttoptr') <= original.count('inttoptr')
        checks.append(dict(case=case, native_packet_calls_restored=restored,
            expected_restored=int(case in ['original', 'null']), IR_verified=1,
            introduced_inttoptr=0, execution_claim=0))
    with (args.out/'checks.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(checks[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(checks)
    print('Native-packet controls:', len(checks))


if __name__ == '__main__':
    main()
