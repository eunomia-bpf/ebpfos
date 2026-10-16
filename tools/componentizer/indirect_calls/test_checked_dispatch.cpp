// SPDX-License-Identifier: GPL-2.0-only
// A single class PoC: ops tables, callback registration, tracepoint probes,
// scalar/void/pointer results. Host controls, not stock admission evidence.
#include "checked_exports.h"
#include "../component_link/exception_paths.h"
#include "../native_set/native_boundary_addresses.h"
#include "../native_set/native_private_symbols.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/FileSystem.h"
#include <bpf/btf.h>
#include <cassert>
#include <cstring>
#include <fstream>
#include "../../../kernel/kernel/ebpfos/checked_dispatch_types.h"
using namespace llvm;
static const btf_type *getType(const void *b,unsigned id) {return btf__type_by_id((const btf *)b,id);}
static const char *getName(const void *b,unsigned id) {return btf__name_by_offset((const btf *)b,id);}
int main(int argc,char **argv) {
  if(argc!=4 && argc!=5)return 2;
  bool terminal=argc==5 && StringRef(argv[4])=="terminal";
  bool destructive=argc==5 && StringRef(argv[4])=="destructive";
  bool status=terminal || destructive || (argc==5 && StringRef(argv[4])=="status");if(argc==5 && !status)return 2;
  auto *b=btf__new_empty();assert(b);assert(!btf__set_pointer_size(b,8));
  int integer=btf__add_int(b,"int",4,BTF_INT_SIGNED),word=btf__add_int(b,"long",8,BTF_INT_SIGNED);
  int byte=btf__add_int(b,"char",1,BTF_INT_SIGNED),bytes=btf__add_ptr(b,byte),opaque=btf__add_ptr(b,0);
  int boolean=btf__add_int(b,"_Bool",1,BTF_INT_BOOL),unsignedWord=btf__add_int(b,"unsigned long",8,0),
    unsignedInteger=btf__add_int(b,"unsigned int",4,0);
  int file=btf__add_struct(b,"file",8);assert(!btf__add_field(b,"value",word,0,0));
  int other=btf__add_struct(b,"other",8);assert(!btf__add_field(b,"value",word,0,0));
  int filePointer=btf__add_ptr(b,file),otherPointer=btf__add_ptr(b,other),wordPointer=btf__add_ptr(b,word);
  int enumeration=btf__add_enum(b,"dispatch_enum",4);assert(enumeration>0);
  assert(!btf__add_enum_value(b,"DISPATCH_ZERO",0));
  auto proto=[&](unsigned ret,std::initializer_list<int> args)->unsigned {
    int id=btf__add_func_proto(b,ret);assert(id>0);unsigned i=0;
    for(auto type:args)assert(!btf__add_func_param(b,("argument"+std::to_string(i++)).c_str(),type));return id;
  };
  std::vector<unsigned> prototypes={proto(word,{filePointer,bytes,word,wordPointer}),
    proto(word,{filePointer,bytes,word,wordPointer}),proto(integer,{opaque}),
    proto(0,{opaque,integer}),proto(integer,{opaque,word,opaque}),
    proto(word,{word}),proto(0,{}),proto(filePointer,{filePointer}),
    proto(0,{opaque,filePointer,integer,unsignedWord,unsignedWord}),
    proto(0,{opaque,boolean,filePointer,filePointer,unsignedInteger})};
  if(status)prototypes.push_back(proto(word,{filePointer,filePointer,wordPointer,wordPointer,integer}));
  unsigned pointerWrong=proto(word,{otherPointer,bytes,word,wordPointer}),returnWrong=proto(integer,{word}),
    variadic=proto(word,{word,0});
  unsigned pointerOnly=proto(0,{opaque,opaque,opaque,opaque,opaque});
  unsigned sizeContract=btf__add_func_proto(b,0);
  unsigned contractedTypes[]={unsigned(opaque),unsigned(filePointer),unsigned(integer),unsigned(unsignedWord),unsigned(unsignedWord)};
  for(unsigned i=0;i<5;++i)
    assert(!btf__add_func_param(b,i==2?"bytes__sz":"argument",contractedTypes[i]));
  int alias=btf__add_typedef(b,"alias",word);unsigned aliased=proto(alias,{alias});
  int tagged=btf__add_type_tag(b,"user",byte),taggedPointer=btf__add_ptr(b,tagged);
  unsigned tagProto=proto(word,{taggedPointer});
  int named=btf__add_func_proto(b,word);assert(!btf__add_func_param(b,"count__sz",word));
  assert(btf__add_func(b,"source",BTF_FUNC_GLOBAL,prototypes[0])>0);
  const char *names[]={"read_case","write_case","register_case","trace_case","notifier_case","scalar_case","void_case","pointer_case",
    "wide_energy_case","wide_switch_case","four_pointer_case"};
  for(unsigned i=0;i<prototypes.size();++i)assert(btf__add_func(b,names[i],BTF_FUNC_GLOBAL,prototypes[i])>0);
  assert(btf__add_func(b,"fast_case",BTF_FUNC_STATIC,prototypes[5])>0);
  assert(btf__add_func(b,"removed_formal",BTF_FUNC_STATIC,prototypes[5])>0);
  assert(btf__add_func(b,"weak_case",BTF_FUNC_GLOBAL,prototypes[5])>0);
  int flagged=btf__add_func(b,"flagged_case",BTF_FUNC_GLOBAL,prototypes[5]);assert(flagged>0);
  assert(btf__add_decl_tag(b,"bpf_kfunc",flagged,-1)>0);
  unsigned terminalId=btf__add_func(b,"bpf_ebpfos_kop_ud2_terminal",BTF_FUNC_GLOBAL,proto(0,{}));
  int recursive=btf__add_struct(b,"recursive_node",16);
  assert(!btf__add_field(b,"next",recursive+1,0,0));
  assert(!btf__add_field(b,"value",word,64,0));
  int recursivePointer=btf__add_ptr(b,recursive);assert(recursivePointer==recursive+1);
  int envelope=btf__add_struct(b,"envelope",8);
  assert(!btf__add_field(b,"node",recursivePointer,0,0));
  __u32 size=0;const void *data=btf__raw_data(b,&size);assert(data && size);
  {std::ofstream out(argv[1],std::ios::binary);out.write((const char *)data,size);assert(out);}
  ebpfos_checked_types checks{b,getType,getName};unsigned count=0;
  auto require=[&](bool condition){++count;if(!condition)errs()<<"failed_control="<<count<<"\n";assert(condition);};
  require(ebpfos_checked_type_equal(&checks,prototypes[0],prototypes[1],0));
  require(ebpfos_checked_type_equal(&checks,prototypes[5],aliased,0));
  require(!ebpfos_checked_type_equal(&checks,prototypes[0],pointerWrong,0));
  require(!ebpfos_checked_type_equal(&checks,prototypes[5],returnWrong,0));
  require(!ebpfos_checked_type_equal(&checks,variadic,variadic,0));
  require(!ebpfos_checked_type_equal(&checks,tagProto,proto(word,{bytes}),0));
  require(!ebpfos_checked_type_equal(&checks,prototypes[5],named,0));
  require(!ebpfos_checked_type_equal(&checks,999999,999999,0));
  require(!ebpfos_checked_type_equal(&checks,prototypes[0],prototypes[0],65));
  LLVMContext c;Module native("checked-control",c),caller("caller",c);
  native.setTargetTriple("x86_64-pc-linux-gnu");native.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  caller.setDataLayout(native.getDataLayout());
  auto *bindings=caller.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
  auto *binding=MDNode::get(c,{MDString::get(c,"ud2_terminal"),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),terminalId))});
  bindings->addOperand(binding);
  ebpfos::ImageTypes source(argv[1],native.getDataLayout());
  for(bool preload:{false,true}) {
    Module records("recursive-declaration",c);DIBuilder debug(records);
    auto *file=debug.createFile("recursive.c","test");
    ebpfos::DebugTypes types(source,debug,file,true);
    if(preload)require(types.get(envelope));
    auto *record=cast<DICompositeType>(types.get(recursive));
    auto *member=cast<DIDerivedType>(record->getElements()[0]);
    auto *pointer=cast<DIDerivedType>(member->getBaseType());
    require(types.supported && pointer->getBaseType()==record);
    require(!source.describeMismatch(recursivePointer,pointer,true,true));
    auto *wrong=debug.createStructType(file,"recursive_node",file,1,64,64,
      DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
    auto *wrongPointer=debug.createPointerType(wrong,64);
    auto mismatch=source.describeMismatch(recursivePointer,wrongPointer,true,true);
    require(mismatch && mismatch->type==unsigned(recursive) && mismatch->description==wrong);
    auto fields=ebpfos::checkedRecordMismatch(source,mismatch->type,mismatch->description);
    auto *missing=fields.getArray("missing_native_members");
    require(missing && missing->size()==2 && (*missing)[0].getAsString()=="next" &&
            (*missing)[1].getAsString()=="value");
    require(fields.getArray("extra_native_members")->empty() &&
            fields.getArray("changed_member_offsets")->empty());
    auto *renamed=debug.createStructType(file,"recursive_node",file,1,128,64,DINode::FlagZero,
      nullptr,debug.getOrCreateArray({debug.createMemberType(file,"extra",file,1,64,64,0,
        DINode::FlagZero,wrongPointer),debug.createMemberType(file,"value",file,1,64,64,0,
        DINode::FlagZero,debug.createBasicType("long",64,dwarf::DW_ATE_signed))}));
    auto changed=ebpfos::checkedRecordMismatch(source,recursive,renamed);
    require(changed.getArray("missing_native_members")->size()==1 &&
      (*changed.getArray("missing_native_members"))[0].getAsString()=="next");
    require(changed.getArray("extra_native_members")->size()==1 &&
      (*changed.getArray("extra_native_members"))[0].getAsString()=="extra");
    auto *offsets=changed.getArray("changed_member_offsets");
    require(offsets && offsets->size()==1 && (*offsets)[0].getAsObject()->getInteger("source_btf_bits")==64 &&
      (*offsets)[0].getAsObject()->getInteger("native_debug_bits")==0);
    require(ebpfos::checkedRecordMismatch(source,recursivePointer,pointer).empty());
    // Explaining a refusal must neither alter later verdicts nor retain the
    // prior diagnostic sink after this call (including recursive graphs).
    require(!source.describeMismatch(recursivePointer,pointer,true,true));
    std::set<std::pair<unsigned,DIType *>> seen;
    require(source.describes(recursivePointer,pointer,seen,true,true));
    debug.finalize();
  }
  {
    Module enums("enum-description",c);DIBuilder debug(enums);auto *file=debug.createFile("enum.c","test");
    ebpfos::DebugTypes types(source,debug,file,true);
    auto *description=dyn_cast<DICompositeType>(types.get(enumeration));
    auto *underlying=description ? dyn_cast_or_null<DIBasicType>(description->getBaseType()) : nullptr;
    require(underlying && !underlying->getName().empty() && underlying->getSizeInBits()==32);
    require(description && description->getName()=="dispatch_enum" && description->getSizeInBits()==32);
    debug.finalize();
  }
  auto *ptr=PointerType::getUnqual(c);auto *i32=Type::getInt32Ty(c),*i64=Type::getInt64Ty(c);
  std::vector<FunctionType *> physical={FunctionType::get(i64,{ptr,ptr,i64,ptr},false),
    FunctionType::get(i64,{ptr,ptr,i64,ptr},false),FunctionType::get(i32,{ptr},false),
    FunctionType::get(Type::getVoidTy(c),{ptr,i32},false),FunctionType::get(i32,{ptr,i64,ptr},false),
    FunctionType::get(i64,{i64},false),FunctionType::get(Type::getVoidTy(c),false),FunctionType::get(ptr,{ptr},false),
    FunctionType::get(Type::getVoidTy(c),{ptr,ptr,i32,i64,i64},false),
    FunctionType::get(Type::getVoidTy(c),{ptr,Type::getInt1Ty(c),ptr,ptr,i32},false)};
  if(status)physical.push_back(FunctionType::get(i64,{ptr,ptr,ptr,ptr,i32},false));
  std::ofstream map(argv[3]);map<<"case,prototype,entry\n";
  {
    ebpfos::CheckedDispatch dispatch(native,source,status,0,destructive);
    for(unsigned i=0;i<physical.size();++i) {
      auto *entry=dispatch.entry(physical[i],prototypes[i]);require(entry);
      map<<i<<','<<prototypes[i]<<','<<entry->getName().str()<<'\n';
      auto *f=Function::Create(FunctionType::get(Type::getVoidTy(c),{ptr},false),GlobalValue::ExternalLinkage,"caller"+std::to_string(i),caller);
      IRBuilder<> builder(BasicBlock::Create(c,"entry",f));SmallVector<Value *> args;
      for(auto *type:physical[i]->params())args.push_back(Constant::getNullValue(type));
      auto *old=builder.CreateCall(physical[i],f->getArg(0),args);builder.CreateRetVoid();
      if(status) {
        f->addFnAttr(Attribute::NoUnwind);f->addFnAttr(Attribute::WillReturn);f->setMemoryEffects(MemoryEffects::none());
      }
      old->addFnAttr(Attribute::NoUnwind);old->addFnAttr(Attribute::WillReturn);old->setMemoryEffects(MemoryEffects::none());
      auto *import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),caller);
      Function *abort=nullptr;
      if(status) {
        abort=caller.getFunction("bpf_throw");
        if(!abort)abort=Function::Create(FunctionType::get(Type::getVoidTy(c),{i64},false),GlobalValue::ExternalLinkage,"bpf_throw",caller);
        abort->setSection(".ksyms");
      }
      require(!ebpfos::CheckedDispatch::replace(*old,*import,abort));import->setSection(".ksyms");
      if(status) {
        require(!ebpfos::CheckedDispatch::replace(*old,*import));
        abort->setCallingConv(CallingConv::Fast);require(!ebpfos::CheckedDispatch::replace(*old,*import,abort));
        abort->setCallingConv(CallingConv::C);
      }
      import->addFnAttr(Attribute::NoUnwind);import->setMemoryEffects(MemoryEffects::none());
      if(terminal) {
        bindings->clearOperands();
        require(!ebpfos::CheckedDispatch::replace(*old,*import,nullptr,terminalId));
        bindings->addOperand(binding);
        require(!ebpfos::CheckedDispatch::replace(*old,*import,nullptr,terminalId+1));
        require(!ebpfos::CheckedDispatch::replace(*old,*import,abort,terminalId));
      }
      auto *rewritten=ebpfos::CheckedDispatch::replace(*old,*import,terminal ? nullptr : abort,terminal ? terminalId : 0);require(rewritten);
      require(!rewritten->hasFnAttr(Attribute::NoUnwind) && !rewritten->hasFnAttr(Attribute::WillReturn) && !rewritten->doesNotAccessMemory());
      require(!import->hasFnAttribute(Attribute::NoUnwind) && !import->doesNotAccessMemory());
      ebpfos::CheckedDispatchABI layout(physical[i],status);
      require(rewritten->getFunctionType()==layout.nativeType());
      if(layout.packed) {
        for(unsigned p=0;p<layout.pointers.size();++p)require(rewritten->getArgOperand(p)==args[layout.pointers[p]]);
        if(!layout.fixed)require(cast<ConstantInt>(rewritten->getArgOperand(rewritten->arg_size()-1))->getZExtValue()==layout.bytes());
        else {
          require(layout.pointers.size()==4 && rewritten->arg_size()==5);
          auto *packet=entry->getSubprogram()->getType()->getTypeArray()[5];
          auto *pointer=dyn_cast<DIDerivedType>(packet);
          auto *record=pointer ? dyn_cast_or_null<DICompositeType>(pointer->getBaseType()) : nullptr;
          require(record && record->getTag()==dwarf::DW_TAG_structure_type && record->getSizeInBits()==uint64_t(layout.bytes())*8);
          require(record->getElements().size()==layout.bytes()/8);
          for(unsigned j=0;j<record->getElements().size();++j) {
            auto *member=dyn_cast<DIDerivedType>(record->getElements()[j]);
            require(member && member->getOffsetInBits()==uint64_t(j)*64 && member->getSizeInBits()==64 && isa<DIBasicType>(member->getBaseType()));
          }
          auto *branch=dyn_cast<BranchInst>(entry->getEntryBlock().getTerminator());
          auto *condition=branch && branch->isConditional() ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
          require(condition && condition->getPredicate()==CmpInst::ICMP_NE && condition->getOperand(0)==entry->getArg(4) && isa<ConstantPointerNull>(condition->getOperand(1)));
        }
        unsigned stores=0;for(auto &instruction:instructions(f))stores+=isa<StoreInst>(instruction);
        require(stores==layout.scalars.size()+1+unsigned(status) && isa<AllocaInst>(f->getEntryBlock().front()));
      } else for(unsigned p=0;p<args.size();++p)require(rewritten->getArgOperand(p)==args[p]);
      if(status) {
        require(!f->hasFnAttribute(Attribute::WillReturn) && !f->hasFnAttribute(Attribute::NoUnwind) && !f->doesNotAccessMemory());
        unsigned throws=0,traps=0;
        for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)) {
          throws+=call->getCalledFunction()==abort;
          if(ebpfos::existingKoperationMetadata(*call,"ebpfos.koperation.func")) {
            ++traps;auto *operation=dyn_cast<InlineAsm>(call->getCalledOperand());
            require(operation && operation->getAsmString().find("asm_exc_invalid_op")!=std::string::npos);
          }
        }
        require(throws==unsigned(!terminal));require(traps==unsigned(terminal));
        for(auto &block:*f)require(!isa<UnreachableInst>(block.getTerminator()));
      }
    }
    require(!dispatch.entry(FunctionType::get(i64,{ptr},false),prototypes[5]));
    require(!dispatch.entry(FunctionType::get(i64,{i64},true),prototypes[5]));
    require(!dispatch.entry(FunctionType::get(Type::getDoubleTy(c),{i64},false),prototypes[5]));
    require(!dispatch.entry(FunctionType::get(Type::getVoidTy(c),{ptr,ptr,ptr,ptr,ptr},false),pointerOnly));
    require(!dispatch.entry(physical[8],sizeContract));
    auto *symbol=Function::Create(physical[5],GlobalValue::ExternalLinkage,"scalar_case",caller);
    auto *reference=dispatch.reference(*symbol,prototypes[5]);require(reference);
    require(reference==dispatch.reference(*symbol,prototypes[5]));
    require(!dispatch.reference(*symbol,returnWrong));
    std::error_code error;raw_fd_ostream requests(std::string(argv[2])+".requests.json",error);assert(!error);
    requests<<formatv("{0:2}\n",json::Value(dispatch.requests()));
    raw_fd_ostream negative(std::string(argv[2])+".negative-references.json",error);assert(!error);
    negative<<formatv("{0:2}\n",json::Value(json::Array{json::Object{{"prototype",pointerWrong},
      {"symbol","read_case"},{"result","i64"},{"parameters",json::Array{"ptr","ptr","i64","ptr"}}}}));
  }
  {
    auto *leaf=caller.getFunction("caller0");
    auto *outer=Function::Create(leaf->getFunctionType(),GlobalValue::ExternalLinkage,"outer",caller);
    IRBuilder<> builder(BasicBlock::Create(c,"entry",outer));auto *call=builder.CreateCall(leaf,{outer->getArg(0)});builder.CreateRetVoid();
    for(auto *function:{leaf,outer}) {
      function->setMemoryEffects(MemoryEffects::none());function->addFnAttr(Attribute::Speculatable);
      function->addFnAttr(Attribute::NoUnwind);function->addFnAttr(Attribute::WillReturn);
      function->addParamAttr(0,Attribute::NonNull);
    }
    call->setMemoryEffects(MemoryEffects::none());call->addFnAttr(Attribute::NoUnwind);
    SmallPtrSet<Function *,16> roots;roots.insert(leaf);component_link::invalidateFailureEffects(caller,roots);
    require(roots.contains(outer));require(!call->doesNotAccessMemory() && !call->hasFnAttr(Attribute::NoUnwind));
    for(auto *function:{leaf,outer})require(!function->doesNotAccessMemory() &&
      !function->hasFnAttribute(Attribute::Speculatable) && !function->hasFnAttribute(Attribute::WillReturn) &&
      !function->hasFnAttribute(Attribute::NoUnwind) && function->hasParamAttribute(0,Attribute::NonNull));
    outer->eraseFromParent();
  }
  {
    Module catalog("native-originals",c);catalog.setDataLayout(native.getDataLayout());
    DIBuilder catalogDebug(catalog);auto *catalogFile=catalogDebug.createFile("original.c","test");
    catalogDebug.createCompileUnit(dwarf::DW_LANG_C,catalogFile,"test",false,"",0);
    catalog.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    ebpfos::DebugTypes catalogTypes(source,catalogDebug,catalogFile,true);
    auto body=[&](StringRef name,FunctionType *type) {
      auto *f=Function::Create(type,GlobalValue::ExternalLinkage,name,catalog);
      IRBuilder<> b(BasicBlock::Create(c,"entry",f));
      if(type->getReturnType()->isVoidTy())b.CreateRetVoid();else b.CreateRet(Constant::getNullValue(type->getReturnType()));
      return f;
    };
    for(unsigned i=0;i<prototypes.size();++i) {
      auto *f=body(names[i],physical[i]);auto *p=source.image.type(prototypes[i]);
      f->setSubprogram(catalogDebug.createFunction(catalogFile,names[i],names[i],catalogFile,1,
        cast<DISubroutineType>(catalogTypes.get(prototypes[i])),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));
      for(auto &arg:f->args()) {
        auto kind=ebpfos::CheckedDispatch::extension(source,arg.getType(),btf_params(p)[arg.getArgNo()].type);
        if(kind!=Attribute::None)f->addParamAttr(arg.getArgNo(),kind);
      }
    }
    body("fast_case",physical[5])->setCallingConv(CallingConv::Fast);
    body("removed_formal",FunctionType::get(i64,false));
    body("weak_case",physical[5])->setLinkage(GlobalValue::WeakAnyLinkage);
    body("flagged_case",physical[5]);
    catalogDebug.finalize();
    auto [accepted,refused]=ebpfos::CheckedDispatch::nativeCatalog(catalog,source,{names[0]});
    require(accepted==prototypes.size()-1 && refused==5);require(!verifyModule(catalog,&errs()));
    auto *originalBody=catalog.getFunction(names[0])->getEntryBlock().getTerminator();
    auto *originalScope=catalog.getFunction(names[0])->getSubprogram();
    auto [refreshed,remaining]=ebpfos::CheckedDispatch::nativeCatalog(catalog,source,{},true);
    require(refreshed==prototypes.size() && remaining==4);
    auto [repeated,repeatedRefused]=ebpfos::CheckedDispatch::nativeCatalog(catalog,source,{},true);
    require(repeated==refreshed && repeatedRefused==remaining && !verifyModule(catalog,&errs()));
    require(catalog.getFunction(names[0])->getEntryBlock().getTerminator()==originalBody &&
      catalog.getFunction(names[0])->getSubprogram()==originalScope);
  }
  // Equal registers alone cannot establish a source prototype or discharge
  // a function's context/argument contract through an ordinary callback.
  for(unsigned control=0;control<5;++control) {
    Module catalog("native-catalog-contract",c);catalog.setDataLayout(native.getDataLayout());
    auto *f=Function::Create(physical[0],GlobalValue::ExternalLinkage,"read_case",catalog);
    IRBuilder<> body(BasicBlock::Create(c,"entry",f));body.CreateRet(Constant::getNullValue(f->getReturnType()));
    DIBuilder debug(catalog);auto *file=debug.createFile("original.c","test");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
    catalog.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    ebpfos::DebugTypes types(source,debug,file,true);
    if(control!=1) {
      DINodeArray annotations;
      if(control==3)annotations=DINodeArray(MDNode::get(c,{MDNode::get(c,{
        MDString::get(c,"btf_decl_tag"),MDString::get(c,"context_acquire:resource")})}));
      f->setSubprogram(debug.createFunction(file,"read_case","read_case",file,1,
        cast<DISubroutineType>(types.get(control==2?pointerWrong:prototypes[0])),1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition,nullptr,nullptr,nullptr,annotations));
    }
    debug.finalize();
    auto [accepted,refused]=ebpfos::CheckedDispatch::nativeCatalog(catalog,source,
      control==4 ? std::set<std::string>{"read_case"} : std::set<std::string>{});
    require(accepted==(control==0?1u:0u) && refused==(control==0?0u:1u));
    require(!verifyModule(catalog,&errs()));
    // A refused callback target can still have an ordinary registered kfunc
    // interface. Retaining that address must never grant callback permission.
    if(control==4) {
      ebpfos::native_set::List list;list.entries["read_case"]={"NATIVE_FUNCTION",{"read_case","read_case","0"}};
      auto *scope=f->getSubprogram();auto *ret=f->getEntryBlock().getTerminator();
      auto *copy=Function::Create(physical[0],GlobalValue::InternalLinkage,"read_case.unit_copy",catalog);
      IRBuilder<> second(BasicBlock::Create(c,"entry",copy));second.CreateRet(Constant::getNullValue(copy->getReturnType()));
      copy->setSubprogram(MDNode::replaceWithDistinct(scope->clone()));
      require(ebpfos::native_set::nativeBoundaryAddresses(catalog,list)==2 && f->hasAddressTaken() && copy->hasAddressTaken());
      require(f->getSubprogram()==scope && f->getEntryBlock().getTerminator()==ret && !verifyModule(catalog,&errs()));
      auto *copyScope=copy->getSubprogram();auto *copyRet=copy->getEntryBlock().getTerminator();
      auto renamed=ebpfos::native_set::nativePrivateSymbols(catalog,list);
      require(renamed.size()==1 && renamed[0].getAsObject()->getString("status")=="renamed");
      require(copy->getName().starts_with("__ebpfos_native_private_") &&
        copy->getSubprogram()->getType()==copyScope->getType() &&
        copy->getSubprogram()->getFile()==copyScope->getFile() &&
        copy->getEntryBlock().getTerminator()==copyRet && f->getSubprogram()==scope);
      require(ebpfos::native_set::nativePrivateSymbols(catalog,list).empty() && !verifyModule(catalog,&errs()));
    }
  }
  for(auto text:{".quad read_case.copy\n","call read_case.copy\n",
                 ".set alias, read_case.copy + 4\n",".globl read_case.copy\n"}) {
    Module module("assembly-private-binding",c);module.setDataLayout(native.getDataLayout());
    auto *f=Function::Create(physical[0],GlobalValue::InternalLinkage,"read_case.copy",module);
    IRBuilder<> body(BasicBlock::Create(c,"entry",f));body.CreateRet(Constant::getNullValue(f->getReturnType()));
    DIBuilder debug(module);auto *file=debug.createFile("original.c","test");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
    module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    ebpfos::DebugTypes types(source,debug,file,true);
    f->setSubprogram(debug.createFunction(file,"read_case","read_case",file,1,
      cast<DISubroutineType>(types.get(prototypes[0])),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));
    debug.finalize();module.setModuleInlineAsm(text);
    auto rows=ebpfos::native_set::nativePrivateSymbols(module,{});
    require(rows.size()==1 && rows[0].getAsObject()->getString("status")=="refused assembly binding");
    require(f->getName()=="read_case.copy" && !verifyModule(module,&errs()));
  }
  {
    Module actual("private-native-original",c);actual.setDataLayout(native.getDataLayout());
    actual.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    auto *target=Function::Create(physical[5],GlobalValue::InternalLinkage,"scalar_case",actual);
    IRBuilder<> b(BasicBlock::Create(c,"entry",target));b.CreateRet(target->getArg(0));
    {
      ebpfos::CheckedDispatch dispatch(actual,source);
      require(dispatch.reference(*target,prototypes[5]));
      require(actual.getFunction("scalar_case")==target && target->hasInternalLinkage() && target->size()==1);
    }
    require(!verifyModule(actual,&errs()));
    // The export consumer runs in the original module, including a private
    // target with its original source signature and body.
    Module original("private-export",c);original.setDataLayout(native.getDataLayout());
    auto *privateTarget=Function::Create(physical[5],GlobalValue::InternalLinkage,"scalar_case",original);
    IRBuilder<> body(BasicBlock::Create(c,"entry",privateTarget));auto *ret=body.CreateRet(privateTarget->getArg(0));
    {
      DIBuilder debug(original);auto *file=debug.createFile("original.c","test");
      debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
      original.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
      ebpfos::DebugTypes types(source,debug,file,true);
      privateTarget->setSubprogram(debug.createFunction(file,"scalar_case","scalar_case",file,1,
        cast<DISubroutineType>(types.get(prototypes[5])),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));
      debug.finalize();
    }
    json::Object requests{{"dispatch",json::Array{}},{"references",json::Array{json::Object{
      {"prototype",prototypes[5]},{"symbol","scalar_case"},{"result","i64"},{"parameters",json::Array{"i64"}}}}}};
    std::string definitions;raw_string_ostream output(definitions);
    auto exports=ebpfos::checkedExports(original,source,requests,output);
    require(exports.getInteger("reference_entries")==1);
    require(privateTarget->hasInternalLinkage() && privateTarget->getEntryBlock().size()==1 &&
      privateTarget->getEntryBlock().getTerminator()==ret && ret->getReturnValue()==privateTarget->getArg(0));
    require(!verifyModule(original,&errs()));
  }
  // A source prototype and identical physical register types do not prove
  // the native ABI. These addresses can escape through callback registration.
  std::ofstream abiMap(std::string(argv[2])+".reference-abi.csv");
  abiMap<<"attribute,expected_exports,actual_exports\n";
  for(auto attribute:{Attribute::None,Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,
      Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,
      Attribute::StructRet,Attribute::SExt}) {
    Module original("reference-abi-attributes",c);original.setDataLayout(native.getDataLayout());
    unsigned index=attribute==Attribute::StructRet ? 3 : attribute==Attribute::SExt ? 9 : 0;
    auto *f=Function::Create(physical[index],GlobalValue::InternalLinkage,"original",original);
    IRBuilder<> body(BasicBlock::Create(c,"entry",f));
    if(f->getReturnType()->isVoidTy())body.CreateRetVoid();
    else body.CreateRet(Constant::getNullValue(f->getReturnType()));
    auto *p=source.image.type(prototypes[index]);
    for(auto &arg:f->args()) {
      auto kind=ebpfos::CheckedDispatch::extension(source,arg.getType(),btf_params(p)[arg.getArgNo()].type);
      if(kind!=Attribute::None)f->addParamAttr(arg.getArgNo(),kind);
    }
    unsigned argument=attribute==Attribute::InAlloca ? 3 : attribute==Attribute::SExt ? 1 : 0;
    if(attribute==Attribute::ByVal || attribute==Attribute::ByRef || attribute==Attribute::Preallocated ||
       attribute==Attribute::InAlloca || attribute==Attribute::StructRet)
      f->addParamAttr(argument,Attribute::get(c,attribute,StructType::get(i64)));
    else if(attribute!=Attribute::None) {
      if(attribute==Attribute::SExt)f->removeParamAttr(argument,Attribute::ZExt);
      f->addParamAttr(argument,attribute);
    }
    {
      DIBuilder debug(original);auto *file=debug.createFile("original.c","test");
      debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
      original.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
      ebpfos::DebugTypes types(source,debug,file,true);
      f->setSubprogram(debug.createFunction(file,"original","original",file,1,
        cast<DISubroutineType>(types.get(prototypes[index])),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));
      debug.finalize();
    }
    require(!verifyModule(original,&errs()));
    json::Array args;for(auto *type:f->getFunctionType()->params())
      args.push_back(type->isPointerTy() ? "ptr" : "i"+std::to_string(type->getIntegerBitWidth()));
    json::Object requests{{"dispatch",json::Array{}},{"references",json::Array{json::Object{
      {"prototype",prototypes[index]},{"symbol","original"},{"result",f->getReturnType()->isVoidTy() ? "void" : "i64"},
      {"parameters",std::move(args)}}}}};
    std::string definitions;raw_string_ostream output(definitions);
    auto exports=ebpfos::checkedExports(original,source,requests,output);
    auto expected=unsigned(attribute==Attribute::None);
    abiMap<<(attribute==Attribute::None ? "none" : Attribute::getNameFromAttrKind(attribute).str())
      <<','<<expected<<','<<*exports.getInteger("reference_entries")<<std::endl;
    require(exports.getInteger("reference_entries")==expected);
    if(!expected) {
      auto *row=(*exports.getArray("entries"))[0].getAsObject();
      require(row && row->getString("reason")=="original native ABI attributes differ from requested BTF");
    }
    require(!verifyModule(original,&errs()));
  }
  {
    Module phis("symbol-reference-phi",c);phis.setDataLayout(native.getDataLayout());
    auto *target=Function::Create(physical[5],GlobalValue::ExternalLinkage,"scalar_case",phis);
    auto *getter=Function::Create(FunctionType::get(i64,false),GlobalValue::ExternalLinkage,"getter",phis);
    auto *f=Function::Create(FunctionType::get(ptr,{Type::getInt1Ty(c)},false),GlobalValue::ExternalLinkage,"phi_case",phis);
    auto *start=BasicBlock::Create(c,"start",f),*side=BasicBlock::Create(c,"side",f),*end=BasicBlock::Create(c,"end",f);
    IRBuilder<> b(start);b.CreateCondBr(f->getArg(0),end,side);b.SetInsertPoint(side);b.CreateBr(end);
    b.SetInsertPoint(end);auto *phi=b.CreatePHI(ptr,2);phi->addIncoming(target,start);phi->addIncoming(target,side);b.CreateRet(phi);
    for(unsigned i=0;i<2;++i) {
      auto *call=ebpfos::CheckedDispatch::replaceReference(phi->getOperandUse(i),*getter);
      require(call && call->getParent()==phi->getIncomingBlock(i));
    }
    require(&end->front()==phi && !verifyModule(phis,&errs()));
  }
  {
    Module phis("symbol-reference-duplicate-edges",c);phis.setDataLayout(native.getDataLayout());
    auto *target=Function::Create(physical[5],GlobalValue::ExternalLinkage,"scalar_case",phis);
    auto *other=Function::Create(physical[5],GlobalValue::ExternalLinkage,"other_case",phis);
    auto *getter=Function::Create(FunctionType::get(i64,false),GlobalValue::ExternalLinkage,"getter",phis);
    auto *otherGetter=Function::Create(FunctionType::get(i64,false),GlobalValue::ExternalLinkage,"getter_other",phis);
    SmallVector<std::pair<PHINode *,bool>,8> sites;
    for(unsigned edges:{2u,3u,5u})for(bool reverse:{false,true}) {
      auto *f=Function::Create(FunctionType::get(ptr,{i32},false),GlobalValue::ExternalLinkage,
        "phi_duplicate_"+std::to_string(edges)+"_"+std::to_string(reverse),phis);
      auto *start=BasicBlock::Create(c,"start",f),*side=BasicBlock::Create(c,"side",f),*end=BasicBlock::Create(c,"end",f);
      IRBuilder<> b(start);auto *branch=b.CreateSwitch(f->getArg(0),side,edges);
      for(unsigned i=0;i<edges;++i)branch->addCase(b.getInt32(i),end);
      b.SetInsertPoint(side);b.CreateBr(end);b.SetInsertPoint(end);
      auto *phi=b.CreatePHI(ptr,edges+1);
      for(unsigned i=0;i<edges;++i)phi->addIncoming(target,start);
      phi->addIncoming(other,side);b.CreateRet(phi);sites.push_back({phi,reverse});
    }
    require(!verifyModule(phis,&errs()));
    auto save=[&](StringRef suffix) {
      std::error_code error;raw_fd_ostream out(std::string(argv[2])+suffix.str(),error);assert(!error);
      WriteBitcodeToFile(phis,out);
    };
    save(".reference-phi.before.bc");
    for(auto [phi,reverse]:sites) {
      SmallVector<CallInst *,8> calls;
      for(unsigned n=0;n<phi->getNumIncomingValues();++n) {
        unsigned i=reverse?phi->getNumIncomingValues()-n-1:n;
        auto *selected=phi->getIncomingValue(i)==other?otherGetter:getter;
        auto *call=ebpfos::CheckedDispatch::replaceReference(phi->getOperandUse(i),*selected);
        require(call && call->getParent()==phi->getIncomingBlock(i));calls.push_back(call);
      }
      for(unsigned i=1;i+1<phi->getNumIncomingValues();++i)
        require(phi->getIncomingValue(0)==phi->getIncomingValue(i));
      SmallPtrSet<CallInst *,8> unique(calls.begin(),calls.end());require(unique.size()==2);
      require(&phi->getParent()->front()==phi && !verifyFunction(*phi->getFunction(),&errs()));
    }
    require(!verifyModule(phis,&errs()));save(".reference-phi.after.bc");
  }
  if(status) {
    unsigned traps=0;for(auto &f:native)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
      traps+=call->getIntrinsicID()==Intrinsic::trap;
    require(!traps);
  }
  require(!verifyModule(native,&errs()));require(!verifyModule(caller,&errs()));
  std::error_code error;raw_fd_ostream output(argv[2],error);assert(!error);WriteBitcodeToFile(native,output);
  raw_fd_ostream sourceOutput(std::string(argv[2])+".callers.bc",error);assert(!error);
  WriteBitcodeToFile(caller,sourceOutput);
  outs()<<"checked_dispatch_controls="<<count<<" cases="<<prototypes.size()<<" host_only=1\n";btf__free(b);
}
