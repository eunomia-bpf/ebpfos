// SPDX-License-Identifier: GPL-2.0-only
// Host controls for the generic caller binding, not native-body differentials.
#include "user_write_results.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;
using namespace ebpfos::native_set;
#ifndef EXPECT_STATUS_SHIFTS
#define EXPECT_STATUS_SHIFTS 1
#endif
int main() {
 LLVMContext context;unsigned controls=0;
 auto check=[&](unsigned width,StringRef variant,bool expected) {
  Module module("checked-user-write",context);
  module.setDataLayout("e-m:e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *pointer=PointerType::get(context,0), *otherPointer=PointerType::get(context,1);
  auto *value=Type::getIntNTy(context,width*8);
  auto *tuple=StructType::get(context,{pointer,Type::getInt64Ty(context)});
  bool shifted=variant.starts_with("shift-");
  auto *function=Function::Create(FunctionType::get(shifted ? Type::getInt64Ty(context) : Type::getInt32Ty(context),
      {pointer,value},false),GlobalValue::ExternalLinkage,"caller",module);
  IRBuilder<> b(BasicBlock::Create(context,"entry",function));
  auto *read=Intrinsic::getDeclaration(&module,Intrinsic::read_register,{b.getInt64Ty()});
  auto *write=Intrinsic::getDeclaration(&module,Intrinsic::write_register,{b.getInt64Ty()});
  auto *reg=MetadataAsValue::get(context,MDNode::get(context,MDString::get(context,variant=="wrong-stack"?"rbp":"rsp")));
  Value *stack=b.CreateCall(read,{reg});
  Value *destination=function->getArg(0), *data=function->getArg(1);
  if (variant=="pointer-data") data=destination;
  if (variant=="address-space") destination=b.CreateAddrSpaceCast(destination,otherPointer);
  auto *signature=FunctionType::get(tuple,{destination->getType(),data->getType(),b.getInt64Ty(),b.getInt64Ty()},false);
  std::string text="call __put_user_${4:c}";
  if (variant=="nocheck") text="call __put_user_nocheck_${4:c}";
  if (variant=="extra-code") text+="\nnop";
  if (variant=="sidecar") text+="\n.pushsection __ex_table,\"a\"\n.long 0\n.popsection";
  std::string constraints="={cx},={rsp},0,{rax},i,{rsp},~{ebx},~{dirflag},~{fpsr},~{flags}";
  if (variant=="wrong-value-bank") constraints="={cx},={rsp},0,{rdx},i,{rsp},~{ebx},~{dirflag},~{fpsr},~{flags}";
  if (variant=="extra-clobber") constraints+=",~{rdi}";
  auto *assembly=InlineAsm::get(signature,text,constraints,variant!="pure");
  auto *call=b.CreateCall(assembly,{destination,data,b.getInt64(variant=="wrong-width"?16:width),stack});
  Value *status=b.CreateExtractValue(call,0), *sp=b.CreateExtractValue(call,1);
  if (variant=="unproved-call") {
   auto *other=Function::Create(FunctionType::get(b.getVoidTy(),false),GlobalValue::ExternalLinkage,"other",module);
   b.CreateCall(other);
  }
  b.CreateCall(write,{reg,sp});
  Value *integer=b.CreatePtrToInt(status,b.getInt64Ty());
  if (variant=="wide-status") b.CreateICmpEQ(integer,b.getInt64(1ull<<40));
  if (variant=="pointer-status") b.CreateLoad(b.getInt32Ty(),status);
  if (variant=="merged-status") integer=b.CreateSelect(b.CreateICmpEQ(data,Constant::getNullValue(data->getType())),integer,b.getInt64(0));
  if (shifted) {
   if (variant=="shift-count") integer=b.CreateShl(b.getInt64(1),integer);
   else {
    auto *shift=cast<BinaryOperator>(b.CreateShl(integer,b.getInt64(variant=="shift-wide" ? 31 : variant=="shift-poison" ? 64 : 32)));
    if (variant=="shift-nuw") shift->setHasNoUnsignedWrap();
    if (variant=="shift-nsw") shift->setHasNoSignedWrap();
    integer=b.CreateAShr(shift,b.getInt64(32));
   }
   b.CreateRet(integer);
  } else b.CreateRet(b.CreateTrunc(integer,b.getInt32Ty()));
  List list;std::string native="ebpfos_native_put_user_"+std::to_string(width);
  if (variant!="undeclared") list.sources[native]=native;
  unsigned bound=bindUserWriteResults(module,list);
  if (bool(bound)!=expected || verifyModule(module,&errs())) {
   errs()<<"control failed: "<<width<<" "<<variant<<" count="<<bound<<"\n";module.print(errs(),nullptr);std::abort();
  }
  if (expected) {
   unsigned calls=0;for (auto &instruction:instructions(function))
    if (auto *c=dyn_cast<CallInst>(&instruction);c && c->getCalledFunction() && c->getCalledFunction()->getName()==native) {
     assert(c->arg_size()==2 && c->getArgOperand(0)==data && c->getArgOperand(1)==destination);++calls;
    }
   assert(calls==1);
   unsigned hints=0;for (auto &instruction:instructions(function))
    if (auto *c=dyn_cast<CallInst>(&instruction);c &&
        c->getIntrinsicID()==Intrinsic::write_register) ++hints;
   assert((hints!=0)==(variant=="unproved-call"));
  }
  ++controls;
 };
 for (unsigned width:{1,2,4,8}) check(width,"ordinary",true);
 check(8,"merged-status",true);
 check(8,"unproved-call",true);
 for (unsigned width:{1,2,4,8}) check(width,"shift-status",EXPECT_STATUS_SHIFTS);
 for (StringRef variant:{"shift-wide","shift-count","shift-nuw","shift-nsw","shift-poison"})
  check(8,variant,false);
 for (StringRef variant:{"nocheck","extra-code","sidecar","wrong-stack","pointer-data","address-space",
       "wrong-value-bank","extra-clobber","pure","wrong-width","wide-status","pointer-status","undeclared"})
  check(8,variant,false);
 auto projected=[&](unsigned width,StringRef variant,bool expected) {
  Module module("projected-user-write",context);auto *pointer=PointerType::get(context,0);
  auto *value=Type::getIntNTy(context,variant=="wrong-width"?64:width*8);
  auto *signature=FunctionType::get(pointer,{pointer,value},false);
  std::string name="__put_user_"+std::to_string(width);
  if (variant=="alias") name="__ebpfos_asm_role_"+name+"_u_s_";
  if (variant=="nocheck") name="__put_user_nocheck_"+std::to_string(width);
  auto *source=Function::Create(signature,GlobalValue::ExternalLinkage,name,module);
  if (variant!="ordinary") source->addFnAttr("ebpfos.asm.register-abi");
  if (variant!="unbound-stack") source->addFnAttr("ebpfos.asm.stack-identity");
  auto *caller=Function::Create(FunctionType::get(Type::getInt32Ty(context),{pointer,value},false),GlobalValue::ExternalLinkage,"caller",module);
  IRBuilder<> b(BasicBlock::Create(context,"entry",caller));auto *call=b.CreateCall(source,{caller->getArg(0),caller->getArg(1)});
  if (variant=="pointer-status") b.CreateLoad(b.getInt32Ty(),call);
  auto *integer=b.CreatePtrToInt(call,b.getInt64Ty());
  if (variant=="wide-status") b.CreateICmpEQ(integer,b.getInt64(1ull<<40));
  b.CreateRet(b.CreateTrunc(integer,b.getInt32Ty()));
  List list;std::string native="ebpfos_native_put_user_"+std::to_string(width);list.sources[native]=native;
  unsigned bound=bindUserWriteResults(module,list);
  if (bool(bound)!=expected || verifyModule(module,&errs())) {errs()<<"projected control failed "<<variant<<"\n";std::abort();}
  ++controls;
 };
 for (unsigned width:{1,2,4,8}) projected(width,"ordinary-abi",true);
 projected(4,"alias",true);
 for (StringRef variant:{"ordinary","unbound-stack","nocheck","wrong-width","pointer-status","wide-status"}) projected(4,variant,false);
 outs()<<controls<<" checked-user-write caller controls passed\n";
}
