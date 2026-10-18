// SPDX-License-Identifier: GPL-2.0-only
#include "unused_native_tail.h"
#include "native_entry_abi.h"
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <cassert>
#include <cstdio>

using namespace llvm;
using u32=uint32_t;
#define btf_type_by_id btf__type_by_id
#define btf_type_is_func btf_is_func
#define btf_type_is_func_proto btf_is_func_proto
#define btf_type_vlen btf_vlen
#define btf_name_by_offset btf__name_by_offset
#include "../../../kernel/kernel/ebpfos/function_register_prefix.h"
#include "../../../kernel/kernel/ebpfos/function_arguments.h"
#undef btf_type_by_id
#undef btf_type_is_func
#undef btf_type_is_func_proto
#undef btf_type_vlen
#undef btf_name_by_offset
int main() {
 unsigned checks=0;
 for(unsigned mode=0;mode<14;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();int word=btf__add_int(n,"u64",8,0),ptr=btf__add_ptr(n,word);
  int field=mode==4?btf__add_float(n,"double",8):mode==5?btf__add_struct(n,"record",8):mode==6?btf__add_type_tag(n,"special",word):mode==7?btf__add_int(n,"u128",16,0):word;
  int np=btf__add_func_proto(n,word);
  for(unsigned i=0;i<6;++i)assert(!btf__add_func_param(n,"arg",mode==3&&i==0?ptr:mode==8&&i==5?0:i==5?field:word));
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np);
  if(mode==10)assert(btf__add_decl_tag(n,"arg:untrusted",nf,0)>0);
  int cw=btf__add_int(c,"u64",8,0),cpointer=btf__add_ptr(c,cw),cp=btf__add_func_proto(c,cw);unsigned count=mode==1?0:mode==2?5:mode==9?7:mode==12?6:4;
  for(unsigned i=0;i<count;++i)assert(!btf__add_func_param(c,"arg",mode==3&&i==0?cpointer:cw));
  int cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp);
  if(mode==10)assert(btf__add_decl_tag(c,"arg:trusted",cf,0)>0);
  if(mode==11)assert(btf__add_decl_tag(c,"arg:sz:5",cf,0)>0);
  if(mode==13)assert(btf__add_decl_tag(c,"arg:ctx",cf,0)>0);
  auto *a=btf__type_by_id(n,np),*b=btf__type_by_id(c,cp);bool expected=mode<4||mode==10||mode==11||mode==13;
  if(ebpfos::component_link::entryNativePrefix(n,a,b)!=expected)std::fprintf(stderr,"BTF mode %u expected %d actual %d\n",mode,expected,ebpfos::component_link::entryNativePrefix(n,a,b));assert(ebpfos::component_link::entryNativePrefix(n,a,b)==expected);
  assert(cell_native_prefix(n,a,b)==expected);
  if(expected && mode<4)assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty());
  if(mode==10||mode==11||mode==13)assert(!cell_argument_requirements(n,btf__type_by_id(n,nf),c,cf));
  else if(mode<4)assert(cell_argument_requirements(n,btf__type_by_id(n,nf),c,cf));
  btf__free(n);btf__free(c);++checks;
 }
 for(unsigned mode=0;mode<15;++mode) {
  LLVMContext context;Module module("unused native suffix",context);module.setTargetTriple("bpf");module.setDataLayout("e-p:64:64");
  DIBuilder debug(module);auto *file=debug.createFile("source.c","/");debug.createCompileUnit(dwarf::DW_LANG_C11,file,"controls",false,"",0);
  auto *word=debug.createBasicType("u64",64,dwarf::DW_ATE_unsigned);auto *pointer=debug.createPointerType(word,64);SmallVector<Type *,6> physical(6,Type::getInt64Ty(context));if(mode==8||mode==9||mode==10)physical[0]=PointerType::get(context,0);
  auto *fn=Function::Create(FunctionType::get(Type::getInt64Ty(context),physical,mode==5),GlobalValue::ExternalLinkage,"entry",module);
  SmallVector<Metadata *,7> types={word};for(unsigned i=0;i<6;++i)types.push_back(physical[i]->isPointerTy()?static_cast<Metadata *>(pointer):word);
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray(types));auto *scope=debug.createFunction(file,"entry","entry",file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);if(mode!=7)fn->setSubprogram(scope);
  auto *logical=MDNode::get(context,{signature});fn->setMetadata("ebpfos.source.value-abi",logical);
  if(mode==6)fn->addFnAttr(Attribute::getWithAllocSizeArgs(context,0,std::nullopt));
  if(mode==8)fn->addParamAttr(0,Attribute::getWithByValType(context,Type::getInt64Ty(context)));
  if(mode==11||mode==12)fn->addFnAttr("ebpfos.scalar-tail","r0,1,2,3;4:i64;5:i64;");
  IRBuilder<> builder(BasicBlock::Create(context,"entry",fn));Value *result=builder.getInt64(7);unsigned used=mode==1?5:mode==2?4:0;
  if(mode!=3&&mode!=11)result=physical[0]->isPointerTy()?builder.CreatePtrToInt(fn->getArg(0),builder.getInt64Ty()):static_cast<Value *>(fn->getArg(used));
  if(mode==13){auto *assume=Intrinsic::getDeclaration(&module,Intrinsic::assume);builder.CreateCall(assume,{builder.CreateICmpEQ(fn->getArg(5),builder.getInt64(0))});}
  if(mode==14)result=PoisonValue::get(builder.getInt64Ty());
  auto *ret=builder.CreateRet(result);
  for(unsigned i=0;i<6;++i) {
   SmallVector<Metadata *,1> tags;
   if(i==0&&(mode==9||mode==10))tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,mode==9?"arg:sz:5":"arg:nonnull")}));
   auto *variable=debug.createParameterVariable(scope,"p"+std::to_string(i),i+1,file,1,cast<DIType>(types[i+1]),true,DINode::FlagZero,debug.getOrCreateArray(tags));
   debug.insertDbgValueIntrinsic(fn->getArg(i),variable,debug.createExpression(),DILocation::get(context,1,0,scope),ret);
  }
  if(mode==4){auto *caller=Function::Create(FunctionType::get(builder.getVoidTy(),false),GlobalValue::ExternalLinkage,"caller",module);IRBuilder<> call(BasicBlock::Create(context,"entry",caller));SmallVector<Value *,6> args(6,call.getInt64(0));call.CreateCall(fn,args);call.CreateRetVoid();}
  if(mode==0)fn->setCallingConv(CallingConv::Fast);
  debug.finalize();if(mode!=7)assert(!verifyModule(module,&errs()));
  std::string before;raw_string_ostream text(before);module.print(text,nullptr);text.flush();unsigned instructions=0;for(auto &i:llvm::instructions(fn))instructions+=!isa<DbgInfoIntrinsic>(i);
  auto *next=component_link::eraseUnusedNativeTail(*fn);bool expected=mode==0||mode==2||mode==3||mode==10||mode==11;
  assert(bool(next)==expected);
  if(expected) {
   assert(next->arg_size()==(mode==2?5:mode==3||mode==11?0:1));assert(next->getMetadata("ebpfos.source.value-abi")==logical);assert(next->getCallingConv()==CallingConv::C);
   unsigned after=0;for(auto &i:llvm::instructions(next))after+=!isa<DbgInfoIntrinsic>(i);assert(after==instructions);
   assert(next->getSubprogram()->getType()->getTypeArray().size()==next->arg_size()+1);assert(!verifyModule(module,&errs()));
   for(auto *node:next->getSubprogram()->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(node))assert(v->getArg()<=next->arg_size());
  }else{std::string after;raw_string_ostream text(after);module.print(text,nullptr);text.flush();assert(before==after);}
  ++checks;
 }
 std::printf("unused native suffix: %u host controls;kernel/compiler parity,contracts and unchanged executable instruction counts\n",checks);
}
