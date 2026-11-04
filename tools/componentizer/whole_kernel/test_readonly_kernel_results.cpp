// SPDX-License-Identifier: GPL-2.0-only
#include "readonly_results.h"
#include "native_scalar_results.h"
#include "llvm/IR/Verifier.h"
#include <bpf/btf.h>
#include "../../../kernel/kernel/ebpfos/function_layout.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cassert>
using namespace llvm;
static std::string code(Module &module) {
 auto copy=CloneModule(module);StripDebugInfo(*copy);
 // Source ownership is compiler bookkeeping, separate from executable IR.
 for(Function &function:*copy) {
  function.setMetadata("ebpfos.source.scopes",nullptr);
  function.setMetadata("ebpfos.source.scope.gaps",nullptr);
 }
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
 // Input-relative Native results retain complete original subobjects.
 {
  auto *types=btf__new_empty();assert(types);
  int word=btf__add_int(types,"word",4,0);
  int cword=btf__add_const(types,word);
  int inner=btf__add_struct(types,"inner",8);
  assert(!btf__add_field(types,"first",word,0,0));
  assert(!btf__add_field(types,"last",word,32,0));
  int pointer=btf__add_ptr(types,inner);
  int array=btf__add_array(types,word,inner,3);
  int flexible=btf__add_array(types,word,word,0);
  int outer=btf__add_struct(types,"outer",48);
  assert(!btf__add_field(types,"prefix",word,0,0));
  assert(!btf__add_field(types,"nested",inner,32,0));
  assert(!btf__add_field(types,"items",array,96,0));
  assert(!btf__add_field(types,"pointer",pointer,320,0));
  // A deliberately malformed/outside member must not authorize a result.
  assert(!btf__add_field(types,"outside",word,384,0));
  assert(!btf__add_field(types,"tail",flexible,384,0));
  int cinner=btf__add_const(types,inner),couter=btf__add_const(types,outer);
  auto accepts=[&](unsigned object,unsigned result,unsigned offset) {
   return cell_result_subobject(types,object,result,offset,0,0);
  };
  assert(accepts(outer,inner,4));
  assert(accepts(outer,word,8));
  assert(accepts(outer,inner,20));
  assert(accepts(outer,word,32));
  assert(accepts(couter,cinner,4));
  assert(accepts(couter,cword,32));
  assert(!accepts(couter,inner,4)); // aggregate const reaches its member
  assert(!accepts(outer,inner,8)); // spans two separate subobjects
  assert(!accepts(outer,inner,44)); // beyond complete input extent
  assert(!accepts(outer,word,48)); // outside member/flexible storage
  assert(!accepts(outer,inner,2)); // interior bytes are not a typed member
  assert(!accepts(outer,inner,40)); // no traversal through pointer field
  assert(!accepts(outer,word,~0u)); // no negative/enclosing displacement
  int bits=btf__add_struct(types,"bits",4);
  assert(!btf__add_field(types,"partial",word,0,16));
  assert(!accepts(bits,word,0));
  int u=btf__add_union(types,"variant",8);
  assert(!btf__add_field(types,"member",inner,0,0));
  assert(!accepts(u,inner,0)); // no active union member proof
  int incomplete=btf__add_fwd(types,"incomplete",BTF_FWD_STRUCT);
  assert(!accepts(incomplete,word,0));
  // A checked input identity can erase its pointee without adding extent.
  int cvoid=btf__add_const(types,0);
  int vword=btf__add_volatile(types,word),vvoid=btf__add_volatile(types,0);
  int alias=btf__add_typedef(types,"untyped_result",cvoid);
  for(unsigned object:{unsigned(word),unsigned(outer),unsigned(pointer),
                       unsigned(array),unsigned(incomplete),unsigned(u)})
    assert(accepts(object,0,0));
  assert(accepts(0,0,0));
  assert(accepts(cword,cvoid,0) && accepts(couter,alias,0));
  assert(accepts(vword,vvoid,0));
  assert(!accepts(cword,0,0) && !accepts(vword,0,0));
  assert(!accepts(word,cvoid,0)); // qualifiers must agree, not be invented
  assert(!accepts(outer,0,4) && !accepts(word,0,4));
  int prototype=btf__add_func_proto(types,word);
  int user=btf__add_type_tag(types,"user",word);
  assert(!accepts(prototype,0,0) && !accepts(user,0,0));
  assert(!accepts(0,word,0)); // void grants no typed object or size
  btf__free(types);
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
