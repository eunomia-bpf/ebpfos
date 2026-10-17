// SPDX-License-Identifier: GPL-2.0-only
// Prototype: one load entry for the actual linked scheduler exports.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/IR/InlineAsm.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/IPO/GlobalDCE.h>
#include <llvm/Transforms/IPO/StripSymbols.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <map>
#include <set>
#include <cstdio>
using namespace llvm;
static std::string prefix(unsigned id,uint64_t p){
 unsigned char x[]={0xb7,(unsigned char)(0x30|(p&15)),(unsigned char)(p>>4),(unsigned char)(p>>12),(unsigned char)(p>>20),(unsigned char)(p>>28),(unsigned char)(p>>36),(unsigned char)(p>>44),0x85,0x40,0,0,(unsigned char)id,(unsigned char)(id>>8),(unsigned char)(id>>16),(unsigned char)(id>>24)};
 std::string s;char part[16];for(unsigned i=0;i<16;i++){snprintf(part,sizeof(part),"%s0x%02x",i%8?",":".byte ",x[i]);s+=part;if(i==7)s+='\n';}return s;
}
static unsigned relocate(Module &m,const char *path){
 auto *btf=btf__parse(path,nullptr);if(libbpf_get_error(btf))report_fatal_error("cannot read execution BTF");
 std::map<unsigned,std::string> names;auto *bindings=m.getNamedMetadata("ebpfos.koperation.bindings");
 if(bindings)for(auto *row:bindings->operands()){
  auto *name=row->getNumOperands()==2?dyn_cast<MDString>(row->getOperand(0)):nullptr;auto *id=row->getNumOperands()==2?mdconst::dyn_extract<ConstantInt>(row->getOperand(1)):nullptr;
  if(!name||!id)report_fatal_error("malformed compiler operation binding");auto old=id->getZExtValue();if(names.count(old)&&names[old]!=name->getString())report_fatal_error("conflicting compiler operation binding");names[old]=name->getString().str();
 }
 unsigned count=0;std::set<std::pair<unsigned,unsigned>> changes;
 for(auto &f:m)for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i))if(auto *a=dyn_cast<InlineAsm>(call->getCalledOperand())){
  auto attr=call->getFnAttr("ebpfos.koperation.func"),payload=call->getFnAttr("ebpfos.koperation.payload");if(!attr.isStringAttribute()||!payload.isStringAttribute())continue;
  unsigned old=0;uint64_t p=0;if(attr.getValueAsString().getAsInteger(10,old)||payload.getValueAsString().getAsInteger(10,p)||!names.count(old))report_fatal_error("unbound compiler operation");
  int target=btf__find_by_name_kind(btf,("bpf_ebpfos_kop_"+names[old]).c_str(),BTF_KIND_FUNC);if(target<1)report_fatal_error(Twine("execution operation missing: ")+names[old]);
  if((unsigned)target==old)continue;uint64_t next;
  if(call->getMetadata("ebpfos.koperation.percpu-rmw")||call->getMetadata("ebpfos.koperation.percpu-cmpxchg"))next=p;else if(p==old)next=target;else if((p>>8)==old)next=(uint64_t(target)<<8)|(p&255);else if((p>>24)==old)next=(uint64_t(target)<<24)|(p&0xffffff);else report_fatal_error(Twine("unsupported compiler operation relocation recipe: ")+names[old]+" id="+Twine(old)+" payload="+Twine(p));
  std::string before=prefix(old,p);StringRef text=a->getAsmString();if(!text.starts_with(before))report_fatal_error("operation bytes disagree with compiler binding");
  std::string after=prefix(target,next)+text.drop_front(before.size()).str();call->setCalledOperand(InlineAsm::get(a->getFunctionType(),after,a->getConstraintString(),a->hasSideEffects(),a->isAlignStack(),a->getDialect(),a->canThrow()));
  call->addFnAttr(Attribute::get(m.getContext(),"ebpfos.koperation.func",std::to_string(target)));call->addFnAttr(Attribute::get(m.getContext(),"ebpfos.koperation.payload",std::to_string(next)));
  call->setMetadata("ebpfos.koperation.func",MDNode::get(m.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(m.getContext()),target))));call->setMetadata("ebpfos.koperation.payload",MDNode::get(m.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(m.getContext()),next))));
  changes.insert({old,(unsigned)target});count++;
 }
 for(auto [old,id]:changes)outs()<<"relocation,"<<names[old]<<','<<old<<','<<id<<'\n';
 // Keep the operation-name mapping coherent with the relocated symbolic uses.
 if(bindings)for(unsigned i=0;i<bindings->getNumOperands();i++){
  auto *row=bindings->getOperand(i);auto old=mdconst::extract<ConstantInt>(row->getOperand(1))->getZExtValue();for(auto [from,to]:changes)if(from==old){bindings->setOperand(i,MDNode::get(m.getContext(),{row->getOperand(0),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(m.getContext()),to))}));break;}
 }
 btf__free(btf);return count;
}
static void describe(Function &f){auto &m=*f.getParent();DIBuilder d(m);auto *file=d.createFile("scheduler-linked-entry",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"linked scheduler load entry",false,"",0);auto *u64=d.createBasicType("u64",64,dwarf::DW_ATE_unsigned),*u32=d.createBasicType("u32",32,dwarf::DW_ATE_unsigned);auto *ptr=d.createPointerType(u64,64);auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({u32,ptr})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);f.setSubprogram(sp);d.createParameterVariable(sp,"context",1,file,1,ptr,true);d.finalize();for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));}
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}unsigned relocated=StringRef(argv[2])=="-"?0:relocate(*m,argv[2]);
 if(auto *units=m->getNamedMetadata("llvm.dbg.cu"))for(auto *n:units->operands())if(auto *u=dyn_cast<DICompileUnit>(n)){u->replaceRetainedTypes(nullptr);u->replaceGlobalVariables(nullptr);u->replaceImportedEntities(nullptr);u->replaceEnumTypes(nullptr);u->replaceMacros(nullptr);}
 if(auto *root=m->getFunction("__wk_load_component")) {
  unsigned members=0,functions=0;for(auto &bb:*root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *target=call->getCalledFunction())if(!target->isDeclaration() && !target->isIntrinsic())members++;
  if(members!=135)report_fatal_error("complete load root must call every selected member");
  for(auto &f:*m)functions+=!f.isDeclaration();outs()<<"complete_members,"<<members<<"\nfunctions,"<<functions<<"\nrelocated_uses,"<<relocated<<'\n';
  if(verifyModule(*m,&errs()))return 4;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 5;WriteBitcodeToFile(*m,out);return 0;
 }
 SmallVector<Function*,160> entries;for(auto &f:*m)if(f.getName().starts_with("__wk_load_test_"))entries.push_back(&f);if(entries.size()!=135)report_fatal_error("expected the complete 135-member source object");
 for(auto *f:entries){f->setSection(".text");f->setLinkage(GlobalValue::InternalLinkage);}
 auto *root=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::get(c,0)},false),GlobalValue::ExternalLinkage,"scheduler_set_root",*m);root->setSection("syscall");root->addFnAttr(Attribute::NoInline);root->addFnAttr(Attribute::OptimizeNone);IRBuilder<> b(BasicBlock::Create(c,"entry",root));auto *exit=BasicBlock::Create(c,"outside",root);b.SetInsertPoint(exit);b.CreateRet(b.getInt32(0));b.SetInsertPoint(&root->getEntryBlock());auto *which=b.CreateLoad(b.getInt32Ty(),root->getArg(0));auto *sw=b.CreateSwitch(which,exit,entries.size());
 SmallVector<CallInst*,160> calls;unsigned ordinal=0;for(auto *f:entries){auto *bb=BasicBlock::Create(c,"member",root);sw->addCase(b.getInt32(ordinal++),bb);b.SetInsertPoint(bb);calls.push_back(b.CreateCall(f,{root->getArg(0)}));b.CreateRet(calls.back());}
 for(auto *call:calls){InlineFunctionInfo info;auto result=InlineFunction(*call,info);if(!result.isSuccess())report_fatal_error(Twine("cannot inline load-only caller: ")+result.getFailureReason());}
 for(auto *f:entries){if(!f->use_empty())report_fatal_error("load-only caller still referenced");f->eraseFromParent();}
 describe(*root);m->getFunctionList().splice(m->getFunctionList().begin(),m->getFunctionList(),root->getIterator());ModuleAnalysisManager analyses;GlobalDCEPass().run(*m,analyses);StripDeadDebugInfoPass().run(*m,analyses);
 unsigned functions=0;for(auto &f:*m)functions+=!f.isDeclaration();outs()<<"complete_members,"<<entries.size()<<"\nfunctions,"<<functions<<"\nrelocated_uses,"<<relocated<<'\n';if(verifyModule(*m,&errs()))return 4;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 5;WriteBitcodeToFile(*m,out);return 0;}
