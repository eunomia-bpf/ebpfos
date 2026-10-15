// SPDX-License-Identifier: GPL-2.0-only
#define main unused_cut_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/InlineAsm.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
int main(int argc,char **argv){if(argc!=3)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}
 const char *names[]={"strnlen","strcmp","strncmp","strlen"};
 for(unsigned id=0;id<4;id++){
  auto *original=m->getFunction(names[id]);auto *f=m->getFunction(("source_"+Twine(id)).str());if(!original||!f||!f->isDeclaration())return 4;
  clearDebug(*original);original->setAttributes(AttributeList());original->setMetadata("ebpfos.source.value-abi",nullptr);
  ValueToValueMapTy map;IRBuilder<> b(BasicBlock::Create(c,"source.entry",f));
  for(unsigned n=0;n<original->arg_size();n++){auto *type=original->getArg(n)->getType();Value *value=f->getArg(n);if(type->isPointerTy())value=b.CreateIntToPtr(value,type);else value=b.CreateTruncOrBitCast(value,type);map[original->getArg(n)]=value;}
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,original,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&original->getEntryBlock()]));
  f->setAttributes(AttributeList());f->setLinkage(GlobalValue::InternalLinkage);f->addFnAttr(Attribute::AlwaysInline);clearDebug(*f);
  for(auto *ret:returns){IRBuilder<> at(ret);auto *v=ret->getReturnValue();Value *wide=v->getType()->isPointerTy()?at.CreatePtrToInt(v,at.getInt64Ty()):at.CreateZExtOrBitCast(v,at.getInt64Ty());auto *r=at.CreateRet(wide);ret->eraseFromParent();(void)r;}
  SmallVector<LoadInst*,8> loads;for(auto &bb:*f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i))loads.push_back(load);
  for(auto *load:loads){if(!load->getType()->isIntegerTy(8))report_fatal_error("Unexpected source read");IRBuilder<> at(load);auto *value=at.CreateCall(m->getFunction("read_byte"),{at.CreatePtrToInt(load->getPointerOperand(),at.getInt64Ty()),f->getArg(3)});load->replaceAllUsesWith(at.CreateTrunc(value,load->getType()));load->eraseFromParent();}
  DominatorTree dom(*f);LoopInfo loops(dom);SmallVector<std::pair<BasicBlock*,BasicBlock*>,8> edges;
  for(auto *loop:loops.getLoopsInPreorder()){SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});}
  auto *failed=BasicBlock::Create(c,"may_goto.exhausted",f);b.SetInsertPoint(failed);auto *count=b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(3),2);b.CreateStore(b.getInt64(1),count);b.CreateRet(b.getInt64(-110));
  for(auto [latch,header]:edges){outs()<<names[id]<<","<<latch->getName()<<","<<header->getName()<<"\n";auto *gate=SplitEdge(latch,header);gate->setName("may_goto.backedge");auto *normal=BasicBlock::Create(c,"may_goto.continue",f,header);b.SetInsertPoint(normal);b.CreateBr(header);header->replacePhiUsesWith(gate,normal);
   auto *old=gate->getTerminator();b.SetInsertPoint(old);auto *edgeCount=b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(3),1);b.CreateStore(b.CreateAdd(b.CreateLoad(b.getInt64Ty(),edgeCount),b.getInt64(1)),edgeCount);
   auto *type=FunctionType::get(b.getVoidTy(),false);auto *assembly=InlineAsm::get(type,"1:.byte 0xe5; .byte 0; .long ((${0:l} - 1b - 8) / 8) & 0xffff; .short 0","!i",true);b.CreateCallBr(type,assembly,normal,{failed});old->eraseFromParent();
  }
  if(edges.empty())report_fatal_error("No source loop");original->setLinkage(GlobalValue::InternalLinkage);outs()<<"function,"<<names[id]<<",loops,"<<edges.size()<<",loads,"<<loads.size()<<"\n";
 }
 m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");m->setModuleInlineAsm("");if(verifyModule(*m,&errs()))return 5;std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);return 0;}
