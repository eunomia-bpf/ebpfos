// SPDX-License-Identifier: GPL-2.0-only
// Relocate original object fields and object-keyed or cached additions.
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/ModRef.h"
#include "object_roots.h"
#include <linux/bpf.h>

namespace {
GlobalVariable *objectSideMap(Module &module,DIBuilder &debug,DIFile *file,
 StructType *view,DICompositeType *viewDebug,StringRef name,uint32_t entries) {
 auto &context=module.getContext();auto *pointer=PointerType::get(context,0);
 auto *integer=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
 auto *key=debug.createBasicType("side_object_key",64,dwarf::DW_ATE_unsigned);
 SmallVector<Type *,6> cells(6,pointer);SmallVector<Metadata *,6> members;
 unsigned index=0;
 for(auto [label,value]:{std::pair<const char *,uint32_t>{"type",BPF_MAP_TYPE_HASH},{"max_entries",entries},{"map_flags",0},{"pinning",1}}) {
  auto *array=debug.createArrayType(uint64_t(value)*32,32,integer,
   debug.getOrCreateArray({debug.getOrCreateSubrange(0,value)}));
  members.push_back(debug.createMemberType(file,label,file,1,64,64,64*index++,DINode::FlagZero,debug.createPointerType(array,64)));
 }
 members.push_back(debug.createMemberType(file,"key",file,1,64,64,64*index++,DINode::FlagZero,debug.createPointerType(key,64)));
 members.push_back(debug.createMemberType(file,"value",file,1,64,64,64*index++,DINode::FlagZero,debug.createPointerType(viewDebug,64)));
 auto *type=StructType::create(context,cells,"object_side_map");
 auto *description=debug.createStructType(file,"object_side_map",file,1,384,64,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
 // Ordinary weak map definitions coalesce across producer units and remain
 // allocated variables in BTF. Linkonce-ODR variables lose that BTF record.
 auto *map=new GlobalVariable(module,type,false,GlobalValue::WeakAnyLinkage,ConstantAggregateZero::get(type),name);
 map->setDSOLocal(true);map->setSection(".maps");map->setAlignment(Align(8));
 map->addDebugInfo(debug.createGlobalVariableExpression(file,name,name,file,1,description,false));
 return map;
}
Function *objectSideService(Module &module,DIBuilder &debug,DIFile *file,
 StructType *view,GlobalVariable *map,Function *initialize,StringRef lookupName,bool forget) {
 auto &context=module.getContext();auto *pointer=PointerType::get(context,0);
 auto *result=forget?Type::getInt64Ty(context):cast<Type>(pointer);
 auto *signature=FunctionType::get(result,{pointer},false);
 auto callee=module.getOrInsertFunction(lookupName,signature);auto *function=cast<Function>(callee.getCallee());
 auto *voidPointer=debug.createPointerType(nullptr,64);
 auto *integer=debug.createBasicType("long",64,dwarf::DW_ATE_signed);
 auto *scope=debug.createFunction(file,lookupName,lookupName,file,1,
  debug.createSubroutineType(debug.getOrCreateTypeArray({forget?cast<DIType>(integer):cast<DIType>(voidPointer),voidPointer})),
  1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 function->setSubprogram(scope);function->setDSOLocal(true);
 function->setLinkage(GlobalValue::LinkOnceODRLinkage);
 if(initialize->hasFnAttribute(Attribute::NoRedZone))function->addFnAttr(Attribute::NoRedZone);
 IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
 builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
 function->getArg(0)->setName("object");
 debug.insertDbgValueIntrinsic(function->getArg(0),
  debug.createParameterVariable(scope,"object",1,file,1,voidPointer,true),
  debug.createExpression(),DILocation::get(context,1,0,scope),builder.GetInsertBlock());
 auto *key=builder.CreateAlloca(builder.getInt64Ty());builder.CreateStore(builder.CreatePtrToInt(function->getArg(0),builder.getInt64Ty()),key);
 auto helper=[&](unsigned id,Type *returnType,ArrayRef<Value *> arguments) {
  SmallVector<Type *,4> types;for(auto *argument:arguments)types.push_back(argument->getType());
  auto *type=FunctionType::get(returnType,types,false);
  return builder.CreateCall(type,ConstantExpr::getIntToPtr(builder.getInt64(id),pointer),arguments);
 };
 if(forget) {
  builder.CreateRet(helper(BPF_FUNC_map_delete_elem,builder.getInt64Ty(),{map,key}));return function;
 }
 auto *payload=builder.CreateAlloca(view);auto alignment=module.getDataLayout().getABITypeAlign(view);payload->setAlignment(alignment);
 auto *present=helper(BPF_FUNC_map_lookup_elem,pointer,{map,key});
 auto *found=BasicBlock::Create(context,"found",function),*missing=BasicBlock::Create(context,"missing",function);
 builder.CreateCondBr(builder.CreateICmpNE(present,ConstantPointerNull::get(pointer)),found,missing);
 builder.SetInsertPoint(found);builder.CreateRet(present);
 builder.SetInsertPoint(missing);
 builder.CreateMemSet(payload,builder.getInt8(0),module.getDataLayout().getTypeAllocSize(view).getFixedValue(),alignment);
 builder.CreateCall(initialize,{function->getArg(0),payload,ConstantPointerNull::get(pointer)});
 helper(BPF_FUNC_map_update_elem,builder.getInt64Ty(),{map,key,payload,builder.getInt64(BPF_NOEXIST)});
 // A competing first user may have inserted the same object. Read the
 // table's winner; never replace an already-live payload with defaults.
 builder.CreateRet(helper(BPF_FUNC_map_lookup_elem,pointer,{map,key}));return function;
}
}

int main(int argc,char **argv) {
 if(argc<9){errs()<<"object-fields OLD.bc NEW.bc OUT.bc REPORT.json OWNER DATA_FIELD STATE INITIALIZER [--lookup=FUNCTION] [FIELD=INTEGER ...]\n";return 2;}
 try {
  LLVMContext context;SMDiagnostic diagnostic;auto before=parseIRFile(argv[1],diagnostic,context),after=parseIRFile(argv[2],diagnostic,context);
  if(!before||!after){diagnostic.print(argv[0],errs());return 2;}
  const auto &layout=after->getDataLayout();
  auto *oldState=description(*before,argv[7]),*newState=description(*after,argv[7]);
  std::set<std::pair<DIType *,DIType *>> seen;
  // The original representation belongs to the described record, not to
  // every function that starts using it in the candidate. Reuse one complete
  // original owner-slot shape across all candidate readers, including new
  // functions and old functions whose original body did not read the slot.
  auto *oldShape=ownerShape(*before,argv[5],argv[6],oldState);
  auto *newShape=ownerShape(*after,argv[5],argv[6],newState);
  if(!oldShape)throw std::runtime_error("original owner module has no complete data-slot shape");
  if(!newShape)newShape=sourceRecordShape(oldShape,oldState,newState,*after);
  if(!newShape)throw std::runtime_error("candidate owner module has no complete data-slot shape");
  
  struct Plan {Value *root;std::map<std::string,Field> oldFields,newFields;std::vector<Access> memory;StructType *oldShape;uint64_t origin;Value *native;};
  std::vector<Plan> plans;std::map<std::string,Field> additions;std::map<std::string,APInt> defaults;
  std::string lookup,mapName;uint32_t mapEntries=0;
  std::map<std::string,unsigned> releases;
  for(int i=9;i<argc;++i) {
   StringRef option(argv[i]);
   if(option.consume_front("--lookup=")){lookup=option.str();continue;}
   if(option.consume_front("--map=")){mapName=option.str();continue;}
   if(option.consume_front("--map-entries=")){mapEntries=std::stoul(option.str());continue;}
   if(option.consume_front("--release=")) {
    auto pair=option.rsplit(':');releases[pair.first.str()]=std::stoul(pair.second.str());continue;
   }
   auto pair=option.split('=');APInt number;
   if(pair.second.getAsInteger(0,number))throw std::runtime_error("invalid integer field default");
   defaults.insert_or_assign(pair.first.str(),number);
  }
  if(!mapName.empty()&&lookup.empty())lookup="__side_lookup_"+StringRef(argv[7]).str();
  for(auto &function:*after) {
   std::vector<Value *> current;
   std::map<Value *,uint64_t> origins;
   if(!lookup.empty())current=objectRoots(function,argv[5],argv[6],newState,newShape,origins);
   else for(auto *root:ownerRoots(function,argv[5],argv[6])) {
     auto *record=rootRecord(root,false,newState);
     if(!record||record==newState)current.push_back(root);
    }
   if(current.empty())continue;
   std::set<User *> boundRoots;
   for(auto *root:current)if(auto *user=dyn_cast<User>(root))boundRoots.insert(user);
   auto oldFields=recordFields(oldShape,oldState,before->getDataLayout());
   for(auto *root:current) {
    auto calls=lookup.empty()?FieldCalls{}:fieldCalls(root,newState,*before,true);
    auto bound=boundRoots;bound.insert(calls.calls.begin(),calls.calls.end());
    auto fields=recordFields(newShape,newState,layout);
    for(auto &[name,field]:oldFields) {
     auto found=fields.find(name);
     if(found==fields.end()||!sameFieldType(field,found->second))throw std::runtime_error("retained field representation changed");
    }
    for(auto &[name,field]:fields)if(!oldFields.count(name)) {
     additions[name]=field;
    }
    // Access carries pointers into its field map; rebuild after moving maps.
    plans.push_back({root,std::move(oldFields),std::move(fields),{},oldShape,origins[root],root});
    plans.back().memory=accesses(root,plans.back().newFields,layout,&bound,origins[root]);
    oldFields=recordFields(oldShape,oldState,before->getDataLayout());
   }
  }
  std::set<Value *> allowed;std::set<StructType *> shapes;
  for(auto &plan:plans){allowed.insert(plan.root);shapes.insert(newShape);}
  auto parentPointer=[&](Plan &plan,StructType *view,const std::map<std::string,unsigned> &indexes) {
   if(!plan.origin)return plan.root;
   IRBuilder<> builder(&*recordFunction(plan.root)->getEntryBlock().getFirstInsertionPt());
   std::string name;
   for(auto &[key,field]:plan.newFields)
    if(plan.origin>=field.offset&&plan.origin-field.offset<field.size)name=key;
   auto within=plan.origin-plan.newFields.at(name).offset;
   Value *parent;
   if(auto old=plan.oldFields.find(name);old!=plan.oldFields.end())
    parent=builder.CreateGEP(builder.getInt8Ty(),plan.root,builder.getInt64(-int64_t(old->second.offset+within)),"native.container");
   else {
    auto offset=layout.getStructLayout(view)->getElementOffset(indexes.at(name))+within;
    auto *side=builder.CreateGEP(builder.getInt8Ty(),plan.root,builder.getInt64(-int64_t(offset)));
    parent=builder.CreateLoad(builder.getPtrTy(),side,"native.container");
   }
   debugContainer(plan.root,parent,plan.origin,newState);
   return parent;
  };
  if(additions.empty()) {
   // An opaque owner slot still contains the original allocation. Rebuild
   // addresses only; there is no side view, constructor or first-use change.
   json::Array rewritten;
   for(auto &plan:plans) {
    plan.native=parentPointer(plan,nullptr,{});
    relocateRootFields(*after,plan.native,oldState,newState,plan.oldShape,
     newShape,plan.oldFields,plan.memory,rewritten);
   }
   lowerFieldRelocations(*after);
   
   std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 2;WriteBitcodeToFile(*after,output);output.close();
   raw_fd_ostream report(argv[4],error);if(error)return 2;
   report<<json::Value(json::Object{{"side_bytes",0},{"side_alignment",1},{"storage",json::Array()},
    {"owner",argv[5]},{"data_field",argv[6]},{"state",argv[7]},{"initializer",nullptr},
    {"accesses",std::move(rewritten)},{"mode",Triple(after->getTargetTriple()).isBPF()?"bpf-core":"native-layout"},
    {"scope","opaque owner slot retains its original allocation; offset relocation only; complete source users, lifetime and exclusion remain owner contracts"}})<<'\n';
   return 0;
  }
  std::vector<Type *> cells{PointerType::get(context,0)};std::map<std::string,unsigned> indexes;
  for(auto &[name,field]:additions){indexes[name]=cells.size();cells.push_back(field.type);}
  auto *view=StructType::create(context,cells,"__side_"+StringRef(argv[7]).str());auto *positions=layout.getStructLayout(view);
  DIBuilder debug(*after,true);auto *file=debug.createFile("object-side-fields",".");
  auto *cu=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"LLVM object side-field lowering",false,"",0);
  auto *forward=debug.createReplaceableCompositeType(dwarf::DW_TAG_structure_type,view->getName(),cu,file,0);
  SmallVector<Metadata *,8> members;
  DIType *originalStorage=oldState;
  if(!mapName.empty()) {
   // A callback may retain only a forward declaration of the original
   // record in final BTF. The map stores an opaque pointer, so describe its
   // compiler-known byte extent directly for preallocation sizing.
   auto *byte=debug.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);
   originalStorage=debug.createArrayType(oldState->getSizeInBits(),8,byte,
    debug.getOrCreateArray({debug.getOrCreateSubrange(0,oldState->getSizeInBits()/8)}));
  }
  auto *oldPointer=debug.createPointerType(originalStorage,layout.getPointerSizeInBits());
  members.push_back(debug.createMemberType(forward,"original",file,0,layout.getPointerSizeInBits(),layout.getPointerABIAlignment(0).value()*8,0,DINode::FlagZero,oldPointer));
  for(auto &[name,field]:additions)members.push_back(debug.createMemberType(forward,name,file,0,field.size*8,
   layout.getABITypeAlign(field.type).value()*8,positions->getElementOffsetInBits(indexes.at(name)),DINode::FlagZero,field.debug));
  auto *viewDebug=debug.createStructType(cu,view->getName(),file,0,layout.getTypeAllocSizeInBits(view),
   layout.getABITypeAlign(view).value()*8,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
  debug.replaceTemporary(TempDIType(forward),viewDebug);debug.retainType(viewDebug);
  auto *viewPointer=debug.createPointerType(viewDebug,layout.getPointerSizeInBits());json::Array accessesReport,storage;
  auto *nativePointer=debug.createPointerType(oldState,layout.getPointerSizeInBits());
  FunctionCallee lookupFunction;
  if(!lookup.empty())lookupFunction=after->getOrInsertFunction(lookup,
   FunctionType::get(PointerType::get(context,0),{PointerType::get(context,0)},false));
  std::map<Function *,std::map<unsigned,DIType *>> signatures;
  std::set<Function *> lookupUsers;
  for(auto &plan:plans) {
   // The loaded pointer now denotes the physical side view, not the logical
   // expanded source record. Do not retain its old size/alignment promises.
   if(auto *instruction=dyn_cast<Instruction>(plan.root))
    for(auto kind:{LLVMContext::MD_dereferenceable,LLVMContext::MD_dereferenceable_or_null,
                   LLVMContext::MD_align,LLVMContext::MD_nonnull})instruction->setMetadata(kind,nullptr);
   auto *function=recordFunction(plan.root);
   plan.native=parentPointer(plan,view,indexes);
   debugRoot(*function,plan.native,lookup.empty()?viewPointer:nativePointer,lookup.empty()?nullptr:newState);
   if(auto *argument=dyn_cast<Argument>(plan.root)) {
    for(auto kind:{Attribute::Dereferenceable,Attribute::DereferenceableOrNull,Attribute::Alignment})argument->removeAttr(kind);
    if(!plan.origin)signatures[function][argument->getArgNo()+1]=nativePointer;
   }
   if(!lookup.empty())for(auto *user:plan.root->users())if(auto *call=dyn_cast<CallBase>(user))
    for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==plan.root)
     for(auto kind:{Attribute::Dereferenceable,Attribute::DereferenceableOrNull,Attribute::Alignment})call->removeParamAttr(i,kind);
   if(!lookup.empty()&&!plan.origin)for(auto *user:plan.root->users())
    if(auto *returned=dyn_cast<ReturnInst>(user);returned&&returned->getReturnValue()==plan.root)
     signatures[function][0]=nativePointer;
   for(auto access:plan.memory) {
    IRBuilder<> builder(access.insertion());Value *pointer;Align available(1);bool added=access.field&&indexes.count(access.field->name);
    if(!access.field) {
     pointer=plan.native;available=layout.getABITypeAlign(plan.oldShape);
     if(isa<ReturnInst>(access.instruction))signatures[function][0]=nativePointer;
    }else if(added) {
     Value *side=plan.root;
     if(!lookup.empty()) {
      side=builder.CreateCall(lookupFunction,{plan.native},"side.lookup");
      lookupUsers.insert(function);
     }
     pointer=builder.CreateStructGEP(view,side,indexes.at(access.field->name));available=layout.getABITypeAlign(access.field->type);
    }else {
     Value *original=lookup.empty()?builder.CreateLoad(builder.getPtrTy(),plan.root,"side.original"):plan.native;
     pointer=builder.CreateGEP(builder.getInt8Ty(),original,builder.getInt64(plan.oldFields.at(access.field->name).offset));
     available=commonAlignment(layout.getABITypeAlign(plan.oldShape),plan.oldFields.at(access.field->name).offset);
    }
    pointer=fieldSlicePointer(builder,pointer,access);available=fieldSliceAlignment(available,access);
    bool projected=rebaseFieldAddress(access,pointer,available);
    if(!projected) {
    auto *instruction=access.instruction;
    if(auto *load=dyn_cast<LoadInst>(instruction)) {
     load->setOperand(0,pointer);load->setAlignment(std::min(load->getAlign(),available));
    }else if(auto *store=dyn_cast<StoreInst>(instruction)) {
     store->setOperand(1,pointer);store->setAlignment(std::min(store->getAlign(),available));
    }else {
     if(auto *atomic=dyn_cast<AtomicRMWInst>(instruction))atomic->setAlignment(std::min(atomic->getAlign(),available));
     else {auto *compare=cast<AtomicCmpXchgInst>(instruction);compare->setAlignment(std::min(compare->getAlign(),available));}
     instruction->setOperand(0,pointer);
    }
    clearFieldMemoryAliases(*instruction);
    }
    accessesReport.push_back(json::Object{{"function",access.function()->getName()},{"field",access.field?access.field->name:"$object"},{"side",added},
     {"field_offset",int64_t(access.within)},{"source_origin",int64_t(plan.origin)},{"address_kind",int64_t(access.address)},{"index_terms",int64_t(access.terms.size())}});
   }
  }
  for(auto &[function,replacements]:signatures)pointerSignature(*function,replacements);
  json::Array releaseSites;std::set<CallBase *> released;
  if(!releases.empty()) {
   auto forget=after->getOrInsertFunction(lookup+"_forget",
    FunctionType::get(Type::getInt64Ty(context),{PointerType::get(context,0)},false));
   for(auto &plan:plans)for(auto &instruction:instructions(*recordFunction(plan.root))) {
    auto *call=dyn_cast<CallBase>(&instruction);auto *target=call?call->getCalledFunction():nullptr;
    if(!target||!releases.count(target->getName().str())||released.count(call))continue;
    unsigned index=releases.at(target->getName().str());if(index>=call->arg_size())continue;
    int64_t argumentOffset=0,nativeOffset=0;
    auto *argument=call->getArgOperand(index);
    if(!argument->getType()->isPointerTy())continue;
    auto *base=GetPointerBaseWithConstantOffset(argument,argumentOffset,layout);
    auto *nativeBase=GetPointerBaseWithConstantOffset(plan.native,nativeOffset,layout);
    if(base!=nativeBase||argumentOffset!=nativeOffset)continue;
    IRBuilder<> builder(call);builder.CreateCall(forget,{argument});
    released.insert(call);lookupUsers.insert(call->getFunction());
    releaseSites.push_back(json::Object{{"function",call->getFunction()->getName()},
     {"release",target->getName()},{"argument",int64_t(index)}});
   }
  }
  // First construction can allocate, synchronize and retain the object key.
  // Relax the old field-only promises at every affected function and caller,
  // so later optimization cannot erase or reorder these added-field effects.
  auto relax=[](auto &value) {
   value.setMemoryEffects(MemoryEffects::unknown());
   for(auto kind:{Attribute::NoFree,Attribute::NoSync,Attribute::Speculatable,
                  Attribute::NoUnwind,Attribute::WillReturn,Attribute::MustProgress,
                  Attribute::NoRecurse})value.removeFnAttr(kind);
  };
  bool changed=true;
  while(changed) {
   changed=false;
   bool indirect=llvm::any_of(lookupUsers,[](Function *function){return function->hasAddressTaken();});
   for(auto &function:*after) {
    if(lookupUsers.count(&function)) {
     relax(function);
     for(auto &argument:function.args())argument.removeAttr(Attribute::NoCapture);
    }
    for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
     auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
     if((callee&&lookupUsers.count(callee))||(!callee&&!call->isInlineAsm()&&indirect)) {
      relax(*call);
      for(unsigned i=0;i<call->arg_size();++i)call->removeParamAttr(i,Attribute::NoCapture);
      changed|=lookupUsers.insert(&function).second;
     }
    }
   }
  }
  IRBuilder<> builder(context);auto *pointer=builder.getPtrTy();auto *init=Function::Create(FunctionType::get(builder.getInt32Ty(),{pointer,pointer,pointer},false),GlobalValue::ExternalLinkage,argv[8],*after);
  auto *model=recordFunction(plans.front().root);
  if(model->hasFnAttribute(Attribute::NoRedZone))init->addFnAttr(Attribute::NoRedZone);
  for(auto name:{"target-cpu","target-features","tune-cpu","frame-pointer","function-return"})
   if(model->hasFnAttribute(name))init->addFnAttr(model->getFnAttribute(name));
  auto *voidPointer=debug.createPointerType(nullptr,layout.getPointerSizeInBits());auto *integer=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
  auto *scope=debug.createFunction(cu,init->getName(),init->getName(),file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({integer,voidPointer,voidPointer,voidPointer})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  init->setSubprogram(scope);builder.SetInsertPoint(BasicBlock::Create(context,"entry",init));builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
  for(unsigned index=0;index<3;++index) {
   const char *name=index==0?"object":index==1?"storage":"context";
   init->getArg(index)->setName(name);
   debug.insertDbgValueIntrinsic(init->getArg(index),
    debug.createParameterVariable(scope,name,index+1,file,1,voidPointer,true),
    debug.createExpression(),DILocation::get(context,1,0,scope),builder.GetInsertBlock());
  }
  builder.CreateStore(init->getArg(0),builder.CreateStructGEP(view,init->getArg(1),0));
  for(auto &[name,field]:additions) {
   Constant *value=ConstantInt::get(context,defaults.at(name).zextOrTrunc(layout.getTypeSizeInBits(field.type).getFixedValue()));
   if(field.type->isPointerTy())value=ConstantExpr::getIntToPtr(value,field.type);
   else if(!field.type->isIntegerTy()&&!field.type->isAggregateType())value=ConstantExpr::getBitCast(value,field.type);
   // Aggregate defaults are already specified as target memory bits. Store
   // those bits directly instead of an invalid integer-to-aggregate bitcast.
   builder.CreateAlignedStore(value,builder.CreateStructGEP(view,init->getArg(1),indexes.at(name)),layout.getABITypeAlign(field.type));
   storage.push_back(json::Object{{"field",name},{"offset",int64_t(positions->getElementOffset(indexes.at(name)))},{"bytes",int64_t(field.size)}});
  }
  builder.CreateRet(builder.getInt32(0));
  std::string forget;
  if(!mapName.empty()) {
   init->setLinkage(GlobalValue::LinkOnceODRLinkage);
   auto *map=objectSideMap(*after,debug,file,view,viewDebug,mapName,mapEntries);
   objectSideService(*after,debug,file,view,map,init,lookup,false);
   forget=lookup+"_forget";objectSideService(*after,debug,file,view,map,init,forget,true);
  }
  debug.finalize();
  
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 2;WriteBitcodeToFile(*after,output);output.close();
  raw_fd_ostream report(argv[4],error);if(error)return 2;
  report<<json::Value(json::Object{{"side_bytes",int64_t(layout.getTypeAllocSize(view))},{"side_alignment",int64_t(layout.getABITypeAlign(view).value())},
   {"owner",argv[5]},{"data_field",argv[6]},{"state",argv[7]},{"initializer",init->getName()},{"default_representation","target field bits"},{"storage",std::move(storage)},
   {"accesses",std::move(accessesReport)},{"addressing",lookup.empty()?"cached-owner":"object-keyed"},
   {"lookup",lookup.empty()?json::Value(nullptr):json::Value(lookup)},
   {"map",mapName.empty()?json::Value(nullptr):json::Value(mapName)},{"map_entries",int64_t(mapEntries)},
   {"forget",forget.empty()?json::Value(nullptr):json::Value(forget)},
   {"release_sites",std::move(releaseSites)},
   {"scope",lookup.empty()?"cached owner-slot accesses; other source allocations and interfaces retain their LLVM representation; no population, lifetime or verifier proof":
    !mapName.empty()?"original object pointers with a generated preallocated BPF hash service; first use initializes only a missing entry,compatible maps share pinned storage,and configured release calls delete only the associated original object; complete Source users and global free publication remain unfinished":
    "original object pointers at owner slots and record arguments; only added-field accesses invoke the supplied object-keyed lookup; its allocation, constructor, lifetime and complete source-user integration remain caller contracts"}})<<'\n';
 }catch(const std::runtime_error &error){
  errs()<<error.what()<<'\n';std::error_code io;raw_fd_ostream report(argv[4],io);
  if(!io)report<<json::Value(json::Object{{"status","unsupported"},{"reason",error.what()}})<<'\n';return 1;
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 2;}
 return 0;
}
