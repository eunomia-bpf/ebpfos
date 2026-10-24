// SPDX-License-Identifier: GPL-2.0-only
// Host controls for the generic caller binding, not native-body differentials.
#include "user_write_results.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
using namespace llvm;
using namespace ebpfos::native_set;
#ifndef EXPECT_STATUS_SHIFTS
#define EXPECT_STATUS_SHIFTS 1
#endif
int main(int argc,char **argv) {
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
  Value *status=call;
  if (variant.starts_with("aggregate-")) {
   auto *tuple=StructType::get(context,{pointer,b.getInt64Ty()});
   Value *transport=b.CreateInsertValue(PoisonValue::get(tuple),call,0);
   transport=b.CreateInsertValue(transport,b.getInt64(7),1);
   if (variant=="aggregate-nested") {
    auto *outer=StructType::get(context,{b.getInt64Ty(),tuple});
    transport=b.CreateInsertValue(PoisonValue::get(outer),transport,1);
    transport=b.CreateExtractValue(transport,1);
   }
   if (variant=="aggregate-select")
    transport=b.CreateSelect(b.CreateICmpEQ(caller->getArg(1),Constant::getNullValue(value)),transport,Constant::getNullValue(tuple));
   if (variant=="aggregate-phi") {
    auto *left=BasicBlock::Create(context,"left",caller),*right=BasicBlock::Create(context,"right",caller),*join=BasicBlock::Create(context,"join",caller);
    b.CreateCondBr(b.CreateICmpEQ(caller->getArg(1),Constant::getNullValue(value)),left,right);
    b.SetInsertPoint(left);b.CreateBr(join);b.SetInsertPoint(right);b.CreateBr(join);b.SetInsertPoint(join);
    auto *phi=b.CreatePHI(tuple,2);phi->addIncoming(transport,left);phi->addIncoming(Constant::getNullValue(tuple),right);transport=phi;
   }
   if (variant=="aggregate-freeze")transport=b.CreateFreeze(transport);
   if (variant=="aggregate-escape")b.CreateStore(transport,b.CreateAlloca(tuple));
   if (variant=="aggregate-disjoint") {
    b.CreatePtrToInt(b.CreateIntToPtr(b.CreateExtractValue(transport,1),pointer),b.getInt64Ty());
    transport=b.CreateInsertValue(transport,ConstantPointerNull::get(pointer),0);
   }
   if (variant=="aggregate-overwrite")transport=b.CreateInsertValue(transport,ConstantPointerNull::get(pointer),0);
   status=b.CreateExtractValue(transport,0);
  }
  if (variant=="pointer-status" || variant=="aggregate-pointer-status")b.CreateLoad(b.getInt32Ty(),status);
  auto *integer=b.CreatePtrToInt(status,b.getInt64Ty());
  if (variant=="wide-status" || variant=="aggregate-wide-status") b.CreateICmpEQ(integer,b.getInt64(1ull<<40));
  b.CreateRet(b.CreateTrunc(integer,b.getInt32Ty()));
  List list;std::string native="ebpfos_native_put_user_"+std::to_string(width);list.sources[native]=native;
  unsigned bound=bindUserWriteResults(module,list);
  if (bool(bound)!=expected || verifyModule(module,&errs())) {errs()<<"projected control failed "<<variant<<"\n";std::abort();}
  if (expected)for (auto &instruction:instructions(caller))
   if (auto *c=dyn_cast<CallInst>(&instruction);c && c->getCalledFunction() && c->getCalledFunction()->getName()==native)
    assert(c->hasFnAttr("ebpfos.asm.stack-identity"));
  ++controls;
 };
 for (unsigned width:{1,2,4,8}) projected(width,"ordinary-abi",true);
 projected(4,"alias",true);
 for (StringRef variant:{"aggregate-ordinary","aggregate-nested","aggregate-select","aggregate-phi","aggregate-freeze","aggregate-disjoint","aggregate-overwrite"})projected(4,variant,true);
 for (StringRef variant:{"aggregate-escape","aggregate-wide-status","aggregate-pointer-status"})projected(4,variant,false);
 for (StringRef variant:{"ordinary","unbound-stack","nocheck","wrong-width","pointer-status","wide-status"}) projected(4,variant,false);
 // Original inline-asm tuples may merge before either field is extracted.
 // The status leaf remains a low-word scalar; the stack leaf retains its
 // separate checked identity. Whole-tuple escapes still observe upper bits.
 for (StringRef variant:{"phi","select","freeze","nested","escape","wide","pointer"}) {
  Module module("raw-user-status-transport",context);
  module.setDataLayout("e-m:e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *pointer=PointerType::get(context,0);
  auto *tuple=StructType::get(context,{pointer,Type::getInt64Ty(context)});
  auto *function=Function::Create(FunctionType::get(Type::getInt32Ty(context),
      {pointer,Type::getInt32Ty(context)},false),GlobalValue::ExternalLinkage,"caller",module);
  IRBuilder<> b(BasicBlock::Create(context,"entry",function));
  auto *reg=MetadataAsValue::get(context,MDNode::get(context,MDString::get(context,"rsp")));
  auto *read=Intrinsic::getDeclaration(&module,Intrinsic::read_register,{b.getInt64Ty()});
  auto *write=Intrinsic::getDeclaration(&module,Intrinsic::write_register,{b.getInt64Ty()});
  Value *stack=b.CreateCall(read,{reg});
  auto *signature=FunctionType::get(tuple,{pointer,b.getInt32Ty(),b.getInt64Ty(),b.getInt64Ty()},false);
  std::string assemblyText="call __put_user_";assemblyText.push_back('$');assemblyText+="{4:c}";
  auto *assembly=InlineAsm::get(signature,assemblyText,
      "={cx},={rsp},0,{rax},i,{rsp},~{ebx},~{dirflag},~{fpsr},~{flags}",true);
  auto *call=b.CreateCall(assembly,{function->getArg(0),function->getArg(1),b.getInt64(4),stack});
  Value *transport=call;
  if (variant=="phi") {
   auto *left=BasicBlock::Create(context,"left",function),*right=BasicBlock::Create(context,"right",function),*join=BasicBlock::Create(context,"join",function);
   b.CreateCondBr(b.CreateICmpEQ(function->getArg(1),b.getInt32(0)),left,right);
   b.SetInsertPoint(left);b.CreateBr(join);b.SetInsertPoint(right);b.CreateBr(join);b.SetInsertPoint(join);
   auto *phi=b.CreatePHI(tuple,2);phi->addIncoming(call,left);phi->addIncoming(call,right);transport=phi;
  }
  if (variant=="select") {
   Value *other=b.CreateInsertValue(PoisonValue::get(tuple),ConstantPointerNull::get(pointer),0);
   other=b.CreateInsertValue(other,stack,1);
   transport=b.CreateSelect(b.CreateICmpEQ(function->getArg(1),b.getInt32(0)),transport,other);
  }
  if (variant=="freeze")transport=b.CreateFreeze(transport);
  if (variant=="nested") {
   auto *outer=StructType::get(context,{b.getInt64Ty(),tuple});
   transport=b.CreateExtractValue(b.CreateInsertValue(PoisonValue::get(outer),transport,1),1);
  }
  if (variant=="escape")b.CreateStore(transport,b.CreateAlloca(tuple));
  Value *status=b.CreateExtractValue(transport,0),*sp=b.CreateExtractValue(transport,1);
  b.CreateCall(write,{reg,sp});Value *integer=b.CreatePtrToInt(status,b.getInt64Ty());
  if (variant=="wide")b.CreateICmpEQ(integer,b.getInt64(1ull<<40));
  if (variant=="pointer")b.CreateLoad(b.getInt32Ty(),status);
  b.CreateRet(b.CreateTrunc(integer,b.getInt32Ty()));
  List list;list.sources["ebpfos_native_put_user_4"]="ebpfos_native_put_user_4";
  unsigned bound=bindUserWriteResults(module,list);
  bool expected=variant!="escape"&&variant!="wide"&&variant!="pointer";
  if (bool(bound)!=expected||verifyModule(module,&errs())) {
   errs()<<"raw tuple control failed: "<<variant<<" bound="<<bound<<"\n";std::abort();
  }
  if (expected)for (auto &i:instructions(function))
   if (auto *c=dyn_cast<CallInst>(&i))assert(c->getIntrinsicID()!=Intrinsic::write_register);
  ++controls;
 }
 // One optional executable family diagnostic. Upper status bits vary while
 // the source only observes its defined low word through nested SSA tuples.
 // These host callees model the register/C surfaces, not Linux native bodies.
 if (argc==2) {
  Module module("user-status-transport",context);
  module.setTargetTriple("x86_64-pc-linux-gnu");
  module.setDataLayout("e-m:e-p:64:64-i64:64-n8:16:32:64-S128");
  IRBuilder<> b(context);auto *pointer=b.getPtrTy();
  auto *word=new GlobalVariable(module,b.getInt64Ty(),false,GlobalValue::ExternalLinkage,b.getInt64(0),"status_word");
  auto *counter=new GlobalVariable(module,b.getInt64Ty(),false,GlobalValue::ExternalLinkage,b.getInt64(0),"call_count");
  auto *source=Function::Create(FunctionType::get(pointer,{pointer,b.getInt32Ty()},false),GlobalValue::ExternalLinkage,"__ebpfos_asm_role___put_user_4_u_s_",module);
  source->addFnAttr("ebpfos.asm.register-abi");source->addFnAttr("ebpfos.asm.stack-identity");
  b.SetInsertPoint(BasicBlock::Create(context,"entry",source));
  b.CreateStore(source->getArg(1),source->getArg(0));
  b.CreateStore(b.CreateAdd(b.CreateLoad(b.getInt64Ty(),counter),b.getInt64(1)),counter);
  b.CreateRet(b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),word),pointer));
  auto *caller=Function::Create(FunctionType::get(b.getInt32Ty(),{pointer,b.getInt32Ty(),b.getInt1Ty()},false),GlobalValue::ExternalLinkage,"subject",module);
  b.SetInsertPoint(BasicBlock::Create(context,"entry",caller));auto *status=b.CreateCall(source,{caller->getArg(0),caller->getArg(1)});
  auto *tuple=StructType::get(context,{pointer,b.getInt64Ty()});
  Value *transport=b.CreateInsertValue(PoisonValue::get(tuple),status,0);
  transport=b.CreateInsertValue(transport,b.getInt64(7),1);
  auto *outer=StructType::get(context,{b.getInt64Ty(),tuple});
  transport=b.CreateInsertValue(PoisonValue::get(outer),transport,1);
  transport=b.CreateSelect(caller->getArg(2),transport,Constant::getNullValue(outer));
  auto *inner=b.CreateExtractValue(transport,1);
  b.CreateRet(b.CreateTrunc(b.CreatePtrToInt(b.CreateExtractValue(inner,0),b.getInt64Ty()),b.getInt32Ty()));
  auto save=[&](StringRef suffix) {
   if (verifyModule(module,&errs()))std::abort();
   std::error_code error;raw_fd_ostream out((Twine(argv[1])+suffix).str(),error,sys::fs::OF_None);
   if (error)std::abort();WriteBitcodeToFile(module,out);
  };
  save("-before.bc");List list;list.sources["ebpfos_native_put_user_4"]="ebpfos_native_put_user_4";
  if (bindUserWriteResults(module,list)!=1)std::abort();
  auto *native=module.getFunction("ebpfos_native_put_user_4");
  b.SetInsertPoint(BasicBlock::Create(context,"entry",native));
  b.CreateStore(native->getArg(0),native->getArg(1));
  b.CreateStore(b.CreateAdd(b.CreateLoad(b.getInt64Ty(),counter),b.getInt64(1)),counter);
  b.CreateRet(b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),word),b.getInt32Ty()));save("-after.bc");
 }
 outs()<<controls<<" checked-user-write caller controls passed\n";
}
