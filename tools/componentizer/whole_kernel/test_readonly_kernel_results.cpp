// SPDX-License-Identifier: GPL-2.0-only
#include "readonly_results.h"
#include "native_scalar_results.h"
#include "../idioms/pointer_predicates.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cassert>
using namespace llvm;
static std::string code(Module &module) {
 auto copy=CloneModule(module);StripDebugInfo(*copy);
 // Source ownership is compiler bookkeeping, separate from executable IR.
 ebpfos::stripSourceScopeRecords(*copy);
 std::string text;raw_string_ostream stream(text);copy->print(stream,nullptr);return text;
}
static void show(Module &module,unsigned phase) {
 for(Function &function:module) {
  auto *scope=function.getSubprogram();if(!scope)continue;
  auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations());if(!annotations)continue;
  for(const auto &operand:annotations->operands()) {
   auto *pair=dyn_cast_or_null<MDNode>(operand.get());
   auto *text=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
   if(text && text->getString().starts_with("ret:"))
    outs()<<phase<<","<<function.getName()<<","<<text->getString()<<"\n";
  }
 }
}
int main(int argc,char **argv) {
 // Preserve short-circuit null tests for both branches and returned values.
 for(bool either:{false,true})for(unsigned mode=0;mode<5;++mode) {
  LLVMContext context;Module m("null-tests",context);
  m.setTargetTriple(mode==4 ? "x86_64" : "bpfel");
  auto *ptr=PointerType::getUnqual(context);
  auto *bit=Type::getInt1Ty(context);
  auto *signature=FunctionType::get(bit,{ptr,ptr,bit},false);
  auto *fn=Function::Create(signature,GlobalValue::ExternalLinkage,"test",m);
  auto *entry=BasicBlock::Create(context,"entry",fn);
  IRBuilder<> b(entry);
  auto *left=either ? b.CreateIsNotNull(fn->getArg(0)) : b.CreateIsNull(fn->getArg(0));
  Value *right=either ? b.CreateIsNotNull(fn->getArg(1)) : b.CreateIsNull(fn->getArg(1));
  if(mode==2)right=fn->getArg(2);
  if(mode==3)right=b.CreateNot(right);
  auto *value=either ? b.CreateSelect(left,b.getTrue(),right) : b.CreateSelect(left,right,b.getFalse());
  if(mode==0) {
   auto *yes=BasicBlock::Create(context,"yes",fn),*no=BasicBlock::Create(context,"no",fn);
   b.CreateCondBr(value,yes,no);
   for(auto *block:{yes,no}) {
    b.SetInsertPoint(block);
    auto *phi=b.CreatePHI(bit,1);phi->addIncoming(fn->getArg(2),entry);
    b.CreateRet(phi);
   }
  } else b.CreateRet(value);
  assert(ebpfos::lowerPointerSelects(m)==unsigned(mode<2));
  assert(!verifyModule(m,&errs()));
  assert(!ebpfos::lowerPointerSelects(m));
  if(mode==0)assert(cast<BranchInst>(entry->getTerminator())->getCondition()==left);
  if(mode==1)assert(isa<FreezeInst>(cast<BranchInst>(entry->getTerminator())->getCondition()));
 }
 // A mixed pointer and flag guard can arrive as either a select or a
 // Boolean operation. Only branches get split, retaining operand order.
 for(bool either:{false,true})for(bool select:{false,true})for(bool swap:{false,true}) {
  LLVMContext context;Module m("mixed-guard",context);m.setTargetTriple("bpfel");
  auto *bit=Type::getInt1Ty(context);
  auto *signature=FunctionType::get(bit,{PointerType::getUnqual(context),bit},false);
  auto *fn=Function::Create(signature,GlobalValue::ExternalLinkage,"test",m);
  auto *entry=BasicBlock::Create(context,"entry",fn);
  auto *yes=BasicBlock::Create(context,"yes",fn),*no=BasicBlock::Create(context,"no",fn);
  IRBuilder<> b(entry);
  Value *left=either ? b.CreateIsNull(fn->getArg(0)) : b.CreateIsNotNull(fn->getArg(0));
  Value *right=fn->getArg(1);
  if(swap)std::swap(left,right);
  auto *condition=select ? (either ? b.CreateSelect(left,b.getTrue(),right) :
                                     b.CreateSelect(left,right,b.getFalse())) :
                           (either ? b.CreateOr(left,right) : b.CreateAnd(left,right));
  b.CreateCondBr(condition,yes,no);
  b.SetInsertPoint(yes);b.CreateRet(b.getTrue());
  b.SetInsertPoint(no);b.CreateRet(b.getFalse());
  assert(!ebpfos::lowerPointerSelects(m));
  auto *ret=cast<ReturnInst>((either ? no : yes)->getTerminator());
  b.SetInsertPoint(ret);
  ret->setOperand(0,b.CreateLoad(bit,fn->getArg(0)));
  assert(ebpfos::lowerPointerSelects(m)==1);
  assert(!verifyModule(m,&errs()));
  auto *first=cast<BranchInst>(entry->getTerminator());
  assert(first->getCondition()==left && first->getSuccessor(!either)==(either ? yes : no));
  auto *second=cast<BranchInst>(first->getSuccessor(either)->getTerminator());
  assert(second->getCondition()==right && second->getSuccessor(0)==yes && second->getSuccessor(1)==no);
 }
 // Materialize logical Boolean results, without deriving byte ranges
 // from a native field's source-only range metadata.
 for(unsigned bits:{1u,8u,16u,32u,64u})for(unsigned mode=0;mode<4;++mode) {
  LLVMContext context;Module check("boolean-result",context);
  check.setTargetTriple(mode==3 ? "x86_64":"bpfel");
  auto *type=IntegerType::get(context,bits);
  auto *signature=FunctionType::get(type,{PointerType::getUnqual(context)},false);
  auto *function=Function::Create(signature,GlobalValue::ExternalLinkage,"result",check);
  if(bits==1 && mode==0)function->addRetAttr(Attribute::ZExt);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
  Value *value;LoadInst *load=nullptr;CallInst *tail=nullptr;
  if(mode==1)value=ConstantInt::get(type,1);
  else if(mode==2) {
   auto *callee=Function::Create(signature,GlobalValue::ExternalLinkage,"tail",check);
   tail=builder.CreateCall(callee,{function->getArg(0)});
   tail->setTailCallKind(CallInst::TCK_MustTail);value=tail;
  } else {
   load=builder.CreateLoad(bits==1 ? builder.getInt8Ty():type,function->getArg(0));
   value=bits==1 ? builder.CreateICmpNE(load,builder.getInt8(0)):load;
   if(bits==1)load->setMetadata(LLVMContext::MD_range,MDNode::get(context,{
       ConstantAsMetadata::get(builder.getInt8(0)),ConstantAsMetadata::get(builder.getInt8(2))}));
  }
  auto *ret=builder.CreateRet(value);
  bool expected=bits==1 && mode==0;
  assert(ebpfos::materializeBooleanResults(check)==unsigned(expected));
  assert(!verifyModule(check,&errs()));
  assert(!ebpfos::materializeBooleanResults(check));
  if(expected) {
   auto *normalized=cast<CallInst>(ret->getReturnValue());
   assert(normalized->getArgOperand(0)==value && normalized->getType()==type);
   assert(cast<InlineAsm>(normalized->getCalledOperand())->getAsmString()=="$0 &= 1");
   assert(load->getMetadata(LLVMContext::MD_range));
  } else assert(ret->getReturnValue()==value);
  if(tail)assert(tail->isMustTailCall());
 }
 assert(argc==2);LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);assert(module);
 for(StringRef name:{"erased_identity","nullable_argument"}) {
  auto *erased=module->getFunction(name);assert(erased);
  auto *scope=erased->getSubprogram();auto *source=scope->getType();
  erased->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{source}));
  SmallVector<Metadata *,4> types;
  for(auto *type:source->getTypeArray())types.push_back(type);
  types[0]=DIBasicType::get(context,dwarf::DW_TAG_base_type,"__ebpfos_address_result",
      64,0,dwarf::DW_ATE_unsigned,DINode::FlagZero);
  scope->replaceType(DISubroutineType::get(context,source->getFlags(),source->getCC(),
      MDTuple::get(context,types)));
 }
 auto before=code(*module);assert((ebpfos::describeReadonlyResults(*module)+ebpfos::describeArgumentResults(*module)));assert(before==code(*module));
 for(StringRef name:{"erased_identity","nullable_argument"}) {
  auto *erased=module->getFunction(name);
  auto *source=cast<DISubroutineType>(erased->getMetadata("ebpfos.source.value-abi")->getOperand(0));
  assert(erased->getSubprogram()->getType()->getTypeArray()[0]==source->getTypeArray()[0]);
 }
 show(*module,0);
 auto *late=module->getNamedGlobal("late_bytes");assert(late);late->setSection(".ksyms");
 before=code(*module);assert((ebpfos::describeReadonlyResults(*module)+ebpfos::describeArgumentResults(*module)));assert(before==code(*module));show(*module,1);
 assert(!(ebpfos::describeReadonlyResults(*module)+ebpfos::describeArgumentResults(*module)));
}
