// SPDX-License-Identifier: GPL-2.0-only
// Host compiler controls, with no verifier or execution claim.
#include "../btf_image_types.h"
#include "global_identities.h"
#include "initializer_references.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf/btf_storage_types.h"

int main(int argc,char **argv) {
  if(argc<2 || argc>3)return 2;
  std::string path=std::string(argv[1])+"/identities.btf";
  auto *btf=btf__new_empty();
  int word=btf__add_int(btf,"long int",8,BTF_INT_SIGNED);
  int proto=btf__add_func_proto(btf,word);btf__add_func_param(btf,"n",word);
  int pointer=btf__add_ptr(btf,proto);
  int record=btf__add_struct(btf,"operations",16);
  btf__add_field(btf,"call",pointer,0,0);btf__add_field(btf,"flag",word,64,0);
  int qualified=btf__add_const(btf,record);
  int variable=btf__add_var(btf,"operations",BTF_VAR_GLOBAL_ALLOCATED,qualified);
  int section=btf__add_datasec(btf,".rodata",16);
  btf__add_datasec_var_info(btf,variable,0,16);
  __u32 size;auto *bytes=btf__raw_data(btf,&size);
  if(!bytes)return 2;std::ofstream file(path,std::ios::binary);file.write(static_cast<const char *>(bytes),size);file.close();btf__free(btf);
  unsigned controls=0;
  SmallVector<StringRef,32> cases={"eq","ne","ordered","field_read","field_write","escape","return_address",
      "select","mixed","retained","missing_native","missing_marker","private","externally_initialized",
      "thread_local","no_debug","wrong_member","wrong_extent","debug_offset","missing_var",
      "duplicate_var","freed_section","var_tag"};
  cases.append({"packet_callback","packet_callback_call","packet_callback_escape"});
  if(argc==3)cases.append({"static_eq","static_ne","static_wrong_debug","static_missing_image",
      "static_duplicate_symbol","static_wrong_size","static_global_symbol","static_nonalloc",
      "static_tls","static_executable","static_undefined"});
  cases.append({"read_field_read","read_unread_prototype","read_pointer_presence",
      "read_field_write","read_escape","read_return_address","read_mixed","read_retained",
      "read_missing_native","read_missing_marker","read_private","read_externally_initialized",
      "read_thread_local","read_no_debug","read_wrong_member","read_wrong_extent","read_debug_offset",
      "read_missing_var","read_duplicate_var","read_freed_section","read_var_tag",
      "read_pointer_call","read_pointer_escape","read_pointer_dereference",
      "read_pointer_dereference_atomic"});
  for(StringRef label:cases) {
    StringRef test=label;bool scalarReads=test.consume_front("read_");
    bool local=test.starts_with("static_");
    LLVMContext context;Module module("identities",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *integer=Type::getInt64Ty(context);auto *ptr=PointerType::getUnqual(context);
    auto *storage=StructType::create(context,{ptr,integer},"struct.operations");
    bool packet=test.starts_with("packet_callback");
    SmallVector<Type *,6> arguments(packet ? 6 : 1,integer);
    auto *target=Function::Create(FunctionType::get(integer,arguments,false),GlobalValue::ExternalLinkage,"native",module);
    target->setSection(test=="missing_native" || packet ? "" : ".ksyms");
    if(test!="missing_marker" && !packet)target->setMetadata("ebpfos.native.entry",MDNode::get(context,{
      MDString::get(context,"native"),MDString::get(context,"native"),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),1)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),proto))}));
    auto *initial=ConstantStruct::get(storage,{target,ConstantInt::get(integer,7)});
    auto *global=new GlobalVariable(module,storage,true,test=="private" ? GlobalValue::PrivateLinkage : GlobalValue::ExternalLinkage,
      initial,test=="missing_var" ? "missing" : "operations");
    if(test=="externally_initialized")global->setExternallyInitialized(true);
    if(test=="thread_local")global->setThreadLocal(true);
    DIBuilder debug(module);auto *source=debug.createFile("source.c",".");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,source,"controls",false,"",0);
    auto *longType=debug.createBasicType("long int",64,dwarf::DW_ATE_signed);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray(
        test=="unread_prototype" ? ArrayRef<Metadata *>({longType}) : ArrayRef<Metadata *>({longType,longType})));
    auto *functionPointer=debug.createPointerType(signature,64);
    auto *call=debug.createMemberType(unit,test=="wrong_member" ? "other" : "call",source,1,64,64,0,DINode::FlagZero,functionPointer);
    auto *flag=debug.createMemberType(unit,"flag",source,1,64,64,64,DINode::FlagZero,longType);
    auto *description=debug.createStructType(unit,"operations",source,1,test=="wrong_extent" ? 192 : 128,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({call,flag}));
    if(test!="no_debug")global->addDebugInfo(debug.createGlobalVariableExpression(unit,global->getName(),global->getName(),source,1,
      debug.createQualifiedType(dwarf::DW_TAG_const_type,description),local && test!="static_wrong_debug",true,
      debug.createExpression(test=="debug_offset" ? ArrayRef<uint64_t>({dwarf::DW_OP_plus_uconst,8}) : ArrayRef<uint64_t>())));
    debug.finalize();
    auto *owner=Function::Create(FunctionType::get(integer,{ptr},false),GlobalValue::ExternalLinkage,"compare",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));auto *argument=owner->getArg(0);
    Value *comparison=scalarReads ? nullptr : builder.CreateICmp(test=="ne" || test=="static_ne" ? ICmpInst::ICMP_NE : test=="ordered" ? ICmpInst::ICMP_ULT : ICmpInst::ICMP_EQ,argument,global);
    Value *returned=scalarReads ? builder.CreateLoad(integer,builder.CreateStructGEP(storage,global,1)) : builder.CreateZExt(comparison,integer);
    if(test=="pointer_presence" || test=="pointer_call" || test=="pointer_escape") {
      auto *callback=builder.CreateLoad(ptr,builder.CreateStructGEP(storage,global,0));
      if(test=="pointer_presence")returned=builder.CreateZExt(builder.CreateICmpEQ(callback,ConstantPointerNull::get(ptr)),integer);
      if(test=="pointer_call")returned=builder.CreateCall(target->getFunctionType(),callback,{builder.getInt64(1)});
      if(test=="pointer_escape")builder.CreateStore(callback,argument);
    }
    if(test.starts_with("pointer_dereference")) {
      auto *callback=builder.CreateLoad(ptr,builder.CreateStructGEP(storage,global,0));
      auto *value=builder.CreateLoad(integer,callback);value->setVolatile(true);
      if(test=="pointer_dereference_atomic")value->setAtomic(AtomicOrdering::Monotonic);
      returned=value;
    }
    if(test=="field_read" || test=="field_write") {
      auto *address=builder.CreateStructGEP(storage,global,1);
      if(test=="field_read")returned=builder.CreateLoad(integer,address);
      else builder.CreateStore(builder.getInt64(8),address);
    }
    if(test=="escape")builder.CreateStore(global,argument);
    if(test=="return_address")returned=builder.CreatePtrToInt(global,integer);
    if(test=="select")returned=builder.CreatePtrToInt(builder.CreateSelect(comparison,global,argument),integer);
    if(test=="mixed") {
      auto *observer=Function::Create(FunctionType::get(Type::getVoidTy(context),{ptr},false),GlobalValue::ExternalLinkage,"observer",module);
      builder.CreateCall(observer,{global});
    }
    if(test=="retained")appendToCompilerUsed(module,{global});
    if(test=="packet_callback_call")builder.CreateCall(target,
        {builder.getInt64(1),builder.getInt64(2),builder.getInt64(3),
         builder.getInt64(4),builder.getInt64(5),builder.getInt64(6)});
    if(test=="packet_callback_escape")builder.CreateStore(target,argument);
    builder.CreateRet(returned);
    SmallVector<std::pair<Instruction *,SmallVector<Value *,8>>,16> operands;
    for(auto &block:*owner)for(auto &instruction:block)
      operands.push_back({&instruction,SmallVector<Value *,8>(instruction.operands())});
    std::string imagePath=path;
    if(test=="duplicate_var" || test=="freed_section" || test=="var_tag" || local) {
      auto *variant=btf__new_empty();
      int vword=btf__add_int(variant,"long int",8,BTF_INT_SIGNED);
      int vproto=btf__add_func_proto(variant,vword);btf__add_func_param(variant,"n",vword);
      int vpointer=btf__add_ptr(variant,vproto);
      int vrecord=btf__add_struct(variant,"operations",16);
      btf__add_field(variant,"call",vpointer,0,0);btf__add_field(variant,"flag",vword,64,0);
      int vqualified=btf__add_const(variant,vrecord);
      int vvariable=btf__add_var(variant,"operations",local ? BTF_VAR_STATIC : BTF_VAR_GLOBAL_ALLOCATED,vqualified);
      btf__add_datasec(variant,test=="freed_section" ? ".init.rodata" : ".rodata",16);
      btf__add_datasec_var_info(variant,vvariable,0,16);
      if(test=="duplicate_var") {
        int duplicate=btf__add_var(variant,"operations",BTF_VAR_GLOBAL_ALLOCATED,vqualified);
        btf__add_datasec(variant,".data",16);
        btf__add_datasec_var_info(variant,duplicate,0,16);
      }
      if(test=="var_tag")btf__add_decl_tag(variant,"contract",variable,-1);
      imagePath=std::string(argv[1])+"/"+test.str()+".btf";
      __u32 length;auto *raw=btf__raw_data(variant,&length);if(!raw)return 2;
      std::ofstream output(imagePath,std::ios::binary);output.write(static_cast<const char *>(raw),length);output.close();btf__free(variant);
    }
    ImageTypes types(imagePath.c_str(),module.getDataLayout());
    bool expected=scalarReads ? test=="field_read" || test=="unread_prototype" || test=="pointer_presence" :
        test=="eq" || test=="ne" || test=="static_eq" || test=="static_ne" ||
        test=="missing_native" || test=="missing_marker" || packet;
    SmallPtrSet<Function *,16> discharged;
    std::string symbolImage=argc==3 ? std::string(argv[2])+"/"+test.str()+".elf" : "";
    const auto &identities=types.storageIdentities(symbolImage.c_str());
    if(&identities!=&types.storageIdentities(symbolImage.c_str()) ||
       (!symbolImage.empty() && &identities==&types.storageIdentities(nullptr)))return 1;
    auto import=[&](){return scalarReads ? ebpfos::native_set::importNativeGlobalScalarReads(module,types,
      [&](Type *value,unsigned id){return matchesStorage(types,value,id);},symbolImage.c_str()) :
      ebpfos::native_set::importNativeGlobalIdentities(module,types,
      [&](Type *value,unsigned id){return matchesStorage(types,value,id);},symbolImage.c_str(),&discharged);};
    const char *metadata=scalarReads ? "ebpfos.native.global.scalar.read" : "ebpfos.native.global.identity";
    unsigned changed=import();
    if(changed!=unsigned(expected) || global->hasInitializer()==expected ||
       bool(global->getMetadata(metadata))!=expected ||
       (expected && (global->getSection()!=".ksyms" || global->isDSOLocal())) ||
       (!expected && global->getInitializer()!=initial) || verifyModule(module,&errs())) {
      errs()<<"FAIL "<<label<<" changed="<<changed<<"\n";return 1;
    }
    if(expected) {
      if(!scalarReads && !discharged.contains(target))return 1;
      if(packet && target->hasZeroLiveUses()!=bool(test=="packet_callback"))return 1;
      auto *evidence=global->getMetadata(metadata);
      if(mdconst::dyn_extract<Constant>(evidence->getOperand(2))!=initial ||
         ebpfos::native_set::nativeDataInitializer(*target))return 1;
    }
    for(auto &entry:operands)for(unsigned n=0;n<entry.second.size();++n)
      if(entry.first->getOperand(n)!=entry.second[n])return 1;
    if(import())return 1;
    ++controls;outs()<<label<<" PASS\n";
  }
  outs()<<controls<<" global identity controls pass; executable operands unchanged\n";
}
