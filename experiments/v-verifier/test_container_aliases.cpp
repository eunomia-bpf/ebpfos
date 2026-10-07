// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext context;SMDiagnostic error;
 if(StringRef(argv[1])=="--mutate") {
  auto module=parseIRFile(argv[2],error,context);if(!module)return 2;
  ImageTypes types(argv[4],module->getDataLayout());unsigned changed=0;
  for(Function &f:*module) {
   if(f.isDeclaration() || f.arg_size()!=3)continue;
   LoadInst *target=nullptr;
   for(Instruction &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i)) {
    auto raw=rawAddress(types,load->getPointerOperand());
    if(raw && raw->root==f.getArg(0) && raw->offset==16) {
     if(target)return 1;target=load;
    }
   }
   if(!target)return 1;
   auto *predecessor=target->getParent();
   auto *block=predecessor->splitBasicBlock(target,"view.bridge");
   auto *alias=PHINode::Create(f.getArg(0)->getType(),1,"enclosing.alias",&block->front());
   alias->addIncoming(f.getArg(0),predecessor);
   IRBuilder<> at(target);Value *base=alias;int64_t offset=16;
   auto *pick=at.CreateICmpNE(f.getArg(2),at.getInt32(0));
   if(f.getName()=="nested") {
    auto *second=PHINode::Create(alias->getType(),1,"second.alias",&block->front());
    second->addIncoming(f.getArg(0),predecessor);base=at.CreateSelect(pick,alias,second);
   } else if(f.getName()=="equal_offset") {
    base=at.CreateSelect(pick,at.CreateGEP(at.getInt8Ty(),alias,at.getInt64(8)),
        at.CreateGEP(at.getInt8Ty(),f.getArg(0),at.getInt64(8)));offset-=8;
   } else if(f.getName()=="different_roots")base=at.CreateSelect(pick,alias,f.getArg(1));
   else if(f.getName()=="different_offsets")base=at.CreateSelect(pick,alias,
       at.CreateGEP(at.getInt8Ty(),f.getArg(0),at.getInt64(8)));
   else if(f.getName()=="nullable")base=at.CreateSelect(pick,alias,ConstantPointerNull::get(at.getPtrTy()));
   else if(f.getName()=="unknown_offset")base=at.CreateGEP(at.getInt8Ty(),alias,at.CreateSExt(f.getArg(2),at.getInt64Ty()));
   else if(f.getName()=="narrowed")base=at.CreateIntToPtr(at.CreateZExt(
       at.CreateTrunc(at.CreatePtrToInt(alias,at.getInt64Ty()),at.getInt32Ty()),at.getInt64Ty()),at.getPtrTy());
   else if(f.getName()=="cyclic") {
    // A valid self-backedge retains an unresolved identity root.
    auto *exit=block->splitBasicBlock(target,"cycle.exit");
    block->getTerminator()->eraseFromParent();at.SetInsertPoint(block);
    at.CreateCondBr(pick,block,exit);alias->addIncoming(alias,block);at.SetInsertPoint(target);
   }
   target->setOperand(0,at.CreateGEP(at.getInt8Ty(),base,at.getInt64(offset)));++changed;
  }
  if(changed!=11 || verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 2;WriteBitcodeToFile(*module,out);return 0;
 }
 LLVMContext afterContext;
 auto before=parseIRFile(argv[1],error,context),after=parseIRFile(argv[2],error,afterContext);
 if(!before || !after || verifyModule(*before,&errs()) || verifyModule(*after,&errs()))return 2;
 before->setModuleIdentifier("fixture");after->setModuleIdentifier("fixture");
 std::string left,right;raw_string_ostream a(left),b(right);
 before->print(a,nullptr);after->print(b,nullptr);
 return left==right?0:1;
}
