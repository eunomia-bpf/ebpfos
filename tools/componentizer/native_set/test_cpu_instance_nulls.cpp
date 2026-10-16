// SPDX-License-Identifier: GPL-2.0-only
// Retained source NULL tests must reuse only the same checked CPU producer.
#include "bound_cpu_nulls.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==2);std::string prefix=argv[1];unsigned controls=0;
 std::ofstream csv(prefix+".csv");csv<<"case,expected,rewritten,passed\n";
 for(StringRef mode:{"equal","unequal","swapped","constant-expression","cleanup-edge","live-offset","live-template",
     "no-producer","no-witness","stale-witness","different-cpu","no-dominance","volatile","atomic",
     "wrong-array","nonzero-head","other-offset-array","interior","negative","padding","crossed-allocation",
     "missing-root-identity","wrong-root-identity","wrong-extent","local-root","root-initializer",
     "wrong-return","signed-argument","wide-argument","wrong-prototype-id","ordered-comparison",
     "missing-nonnull-edge","wrong-nonnull-edge","attribute-only",
     "late-source-check","late-mutable-offsets","late-unbound-offsets",
     "late-source-layout","late-physical-layout","late-offset-tag"}) {
  LLVMContext context;Module module(mode,context);module.setTargetTriple("bpf");
  module.setDataLayout("e-p:64:64-i64:64-n32:64-S128");
  btf *raw=btf__new_empty();assert(raw);
  unsigned word=btf__add_int(raw,"unsigned long",8,0),u32=btf__add_int(raw,"unsigned int",4,0);
  unsigned s32=btf__add_int(raw,"int",4,BTF_INT_SIGNED);
  unsigned object=btf__add_struct(raw,"sample",16);btf__add_field(raw,"value",word,0,0);
  unsigned other=btf__add_struct(raw,"different",16);btf__add_field(raw,"value",word,0,0);
  unsigned rootType=btf__add_struct(raw,"__percpu_layout",64);btf__add_field(raw,"object",object,16*8,0);
  if(mode=="crossed-allocation")btf__add_field(raw,"overlap",other,16*8,0);
  unsigned variable=btf__add_var(raw,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,rootType);
  unsigned section=btf__add_datasec(raw,".data..percpu",64);btf__add_datasec_var_info(raw,variable,0,64);
  unsigned offsetsType=btf__add_array(raw,u32,word,8);
  unsigned offsetsVariable=btf__add_var(raw,"__per_cpu_offset",BTF_VAR_GLOBAL_ALLOCATED,offsetsType);
  unsigned offsetsSection=btf__add_datasec(raw,mode=="late-mutable-offsets"?".data":
      mode=="late-unbound-offsets"?".init.data":".data..ro_after_init",64);
  btf__add_datasec_var_info(raw,offsetsVariable,0,64);
  if(mode=="late-offset-tag")btf__add_decl_tag(raw,"ownership",offsetsVariable,-1);
  unsigned pointer=btf__add_ptr(raw,mode=="wrong-return"?other:object);
  unsigned prototype=btf__add_func_proto(raw,pointer);btf__add_func_param(raw,"cpu",mode=="signed-argument"?s32:mode=="wide-argument"?word:u32);
  auto nativeName=ebpfos::native_set::cpuInstanceName("object");
  unsigned nativeId=btf__add_func(raw,nativeName.c_str(),BTF_FUNC_GLOBAL,prototype);
  __u32 bytes=0;auto *data=btf__raw_data(raw,&bytes);std::string path=prefix+".btf";
  {std::ofstream out(path,std::ios::binary);out.write((const char *)data,bytes);}btf__free(raw);
  ebpfos::BTF image(path.c_str());assert(image.data);
  auto *i64=Type::getInt64Ty(context),*i32=Type::getInt32Ty(context);
  auto *ptr=PointerType::get(context,0);
  auto *root=new GlobalVariable(module,ArrayType::get(Type::getInt8Ty(context),64),false,GlobalValue::ExternalLinkage,nullptr,"__percpu_area");
  root->setSection(mode=="local-root"?".data":".ksyms");
  if(mode=="root-initializer")root->setInitializer(ConstantAggregateZero::get(root->getValueType()));
  auto number=[&](uint64_t x){return ConstantAsMetadata::get(ConstantInt::get(i32,x));};
  if(mode!="missing-root-identity")root->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{number(variable),number(rootType+(mode=="wrong-root-identity"))}));
  root->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,number(mode=="wrong-extent"?63:64)));
  auto *array=ArrayType::get(i64,mode=="wrong-array" || mode=="late-physical-layout"?9:8);
  auto *offsets=new GlobalVariable(module,array,false,GlobalValue::ExternalLinkage,nullptr,"__per_cpu_offset");offsets->setSection(".ksyms");
  if(mode.starts_with("late-")) {
   DIBuilder debug(module);auto *file=debug.createFile("cpu-offset-control.c","/");
   debug.createCompileUnit(dwarf::DW_LANG_C11,file,"cpu-offset-control",false,"",0);
   auto *wordType=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
   auto *description=debug.createArrayType(64*8,64,wordType,
       debug.getOrCreateArray({debug.getOrCreateSubrange(0,mode=="late-source-layout"?7:8)}));
   offsets->addDebugInfo(debug.createGlobalVariableExpression(file,"__per_cpu_offset",
       "__per_cpu_offset",file,1,description,false,false));debug.finalize();
  }
  auto *foreign=new GlobalVariable(module,array,false,GlobalValue::ExternalLinkage,nullptr,"foreign_offsets");foreign->setSection(".ksyms");
  auto *native=Function::Create(FunctionType::get(ptr,{i32},false),GlobalValue::ExternalLinkage,nativeName,module);native->setSection(".ksyms");
  auto *witness=MDNode::get(context,{MDString::get(context,nativeName),MDString::get(context,nativeName),number(nativeId),number(prototype+(mode=="wrong-prototype-id"))});
  native->setMetadata("ebpfos.native.entry",witness);
  auto *function=Function::Create(FunctionType::get(Type::getInt1Ty(context),{i32,i32,Type::getInt1Ty(context)},false),GlobalValue::ExternalLinkage,"check",module);
  auto *entry=BasicBlock::Create(context,"entry",function);IRBuilder<> builder(entry);
  CallInst *selected=nullptr;
  if(mode=="no-dominance") {
   auto *left=BasicBlock::Create(context,"left",function),*right=BasicBlock::Create(context,"right",function),*join=BasicBlock::Create(context,"join",function);
   builder.CreateCondBr(function->getArg(2),left,right);builder.SetInsertPoint(left);
   selected=builder.CreateCall(native,{function->getArg(0)});builder.CreateBr(join);
   builder.SetInsertPoint(right);builder.CreateBr(join);builder.SetInsertPoint(join);
  } else if(mode!="no-producer")selected=builder.CreateCall(native,{function->getArg(mode=="different-cpu"?1:0)});
  if(selected && mode!="no-witness")ebpfos::native_set::markNativeCall(*selected,witness);
  if(selected && mode=="stale-witness")selected->setMetadata("ebpfos.native.entry",MDNode::get(context,{MDString::get(context,nativeName),MDString::get(context,nativeName),number(nativeId+1),number(prototype)}));
  if(selected && mode=="attribute-only")selected->addRetAttr(Attribute::NonNull);
  if(selected && !mode.starts_with("late-") && mode!="no-dominance" && mode!="missing-nonnull-edge" && mode!="attribute-only") {
   auto *invalid=BasicBlock::Create(context,"invalid",function),*valid=BasicBlock::Create(context,"valid",function);
   auto *condition=mode=="wrong-nonnull-edge"?builder.CreateIsNotNull(selected):builder.CreateIsNull(selected);
   builder.CreateCondBr(condition,invalid,valid);
   builder.SetInsertPoint(invalid);builder.CreateRet(builder.getTrue());builder.SetInsertPoint(valid);
  }
  auto *index=builder.CreateSExt(function->getArg(0),i64);
  auto *slot=builder.CreateGEP(array,mode=="other-offset-array"?foreign:offsets,{builder.getInt64(mode=="nonzero-head"?1:0),index});
  auto *load=builder.CreateLoad(i64,slot,"offset");
  if(mode=="volatile")load->setVolatile(true);
  if(mode=="atomic")load->setAtomic(AtomicOrdering::Acquire);
  unsigned displacement=mode=="interior"?24:mode=="padding"?8:mode=="negative"?unsigned(-1):16;
  Value *address=nullptr;
  if(mode=="constant-expression")address=builder.CreateGEP(builder.getInt8Ty(),root,builder.getInt64(displacement));
  else address=GetElementPtrInst::Create(builder.getInt8Ty(),root,{builder.getInt64(displacement)},"template",builder.GetInsertBlock());
  auto *bits=builder.CreatePtrToInt(address,i64);auto *negative=builder.CreateSub(builder.getInt64(0),bits,"negative");
  auto *event=Function::Create(FunctionType::get(Type::getVoidTy(context),{i64},false),GlobalValue::ExternalLinkage,"event",module);
  if(mode=="live-offset")builder.CreateCall(event,{load});
  if(mode=="live-template")builder.CreateCall(event,{negative});
  auto predicate=mode=="unequal"?CmpInst::ICMP_NE:mode=="ordered-comparison"?CmpInst::ICMP_ULT:CmpInst::ICMP_EQ;
  auto *comparison=builder.CreateICmp(predicate,mode=="swapped"?negative:load,mode=="swapped"?load:negative);
  if(mode=="cleanup-edge") {
   auto *skip=BasicBlock::Create(context,"skip",function),*cleanup=BasicBlock::Create(context,"cleanup",function);
   builder.CreateCondBr(comparison,skip,cleanup);
   builder.SetInsertPoint(skip);builder.CreateRet(builder.getTrue());
   builder.SetInsertPoint(cleanup);builder.CreateCall(event,{builder.getInt64(1)});builder.CreateRet(builder.getFalse());
  } else builder.CreateRet(comparison);
  assert(!verifyModule(module,&errs()));
  auto save=[&](StringRef suffix){std::error_code error;raw_fd_ostream out(prefix+suffix.str(),error);assert(!error);WriteBitcodeToFile(module,out);};
  if(mode=="cleanup-edge")save("-before.bc");
  if(mode=="missing-nonnull-edge")save("-unguarded-before.bc");
  unsigned blocks=function->size();
  if(mode.starts_with("late-")) {
   ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());
   auto storageMatches=[&](Type *physical,unsigned id) {
    auto *native=types.image.type(types.image.strip(id));
    auto *shape=dyn_cast<ArrayType>(physical);
    return native && btf_is_array(native) && shape &&
        shape->getElementType()->isIntegerTy(64) &&
        shape->getNumElements()==btf_array(native)->nelems;
   };
   assert(!ebpfos::native_set::reuseBoundCpuInstanceNullComparisons(module,types,path.c_str(),storageMatches));
   save("-"+mode.str()+"-early.bc");
   // The existing source-use pass supplies this checked edge after early
   // storage binding. Its failure path remains present during reconciliation.
   IRBuilder<> check(cast<Instruction>(comparison));
   auto *invalid=check.CreateIsNull(selected);
   auto *end=SplitBlockAndInsertIfThen(invalid,cast<Instruction>(comparison),true);
   IRBuilder<> failure(end);failure.CreateRet(check.getTrue());end->eraseFromParent();
   save("-"+mode.str()+"-before.bc");
   unsigned expected=mode=="late-source-check";
   unsigned changed=ebpfos::native_set::reuseBoundCpuInstanceNullComparisons(module,types,path.c_str(),storageMatches);
   assert(changed==expected);assert(!verifyModule(module,&errs()));
   assert(!ebpfos::native_set::reuseBoundCpuInstanceNullComparisons(module,types,path.c_str(),storageMatches));
   save("-"+mode.str()+"-after.bc");
   csv<<mode.str()<<','<<expected<<','<<changed<<",1\n";++controls;continue;
  }
  unsigned changed=ebpfos::native_set::reuseCpuInstanceNullComparisons(module,image,*offsets,8);
  bool expected=mode=="equal" || mode=="unequal" || mode=="swapped" || mode=="constant-expression" || mode=="cleanup-edge" || mode=="live-offset" || mode=="live-template";
  assert(changed==unsigned(expected));assert(!verifyModule(module,&errs()));assert(function->size()==blocks);
  if(expected) {
   auto *result=cast<ICmpInst>(comparison);assert(result->getOperand(0)==selected && isa<ConstantPointerNull>(result->getOperand(1)) && result->getPredicate()==predicate);
   unsigned calls=0,loads=0,casts=0;
   for(Instruction &instruction:instructions(function)) {
    if(auto *call=dyn_cast<CallInst>(&instruction);call && call->getCalledFunction()==native)++calls;
    loads+=isa<LoadInst>(instruction);casts+=isa<PtrToIntInst>(instruction);
   }
   assert(calls==1 && loads==unsigned(mode=="live-offset") && casts==unsigned(mode=="live-template"));
   assert(!ebpfos::native_set::reuseCpuInstanceNullComparisons(module,image,*offsets,8));
  }
  if(mode=="cleanup-edge")save("-after.bc");
  if(mode=="missing-nonnull-edge")save("-unguarded-after.bc");
  csv<<mode.str()<<','<<expected<<','<<changed<<",1\n";++controls;
 }
 outs()<<"CPU_NULL_COMPARISONS controls="<<controls<<" lost=0\n";
}
