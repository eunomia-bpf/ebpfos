// SPDX-License-Identifier: GPL-2.0-only
// Lower a source record reached through an owner's cached opaque data slot.
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "object_roots.h"


int main(int argc,char **argv) {
 if(argc<9){errs()<<"object-fields OLD.bc NEW.bc OUT.bc REPORT.json OWNER DATA_FIELD STATE INITIALIZER [FIELD=INTEGER ...]\n";return 2;}
 try {
  LLVMContext context;SMDiagnostic diagnostic;auto before=parseIRFile(argv[1],diagnostic,context),after=parseIRFile(argv[2],diagnostic,context);
  if(!before||!after){diagnostic.print(argv[0],errs());return 2;}
  const auto &layout=after->getDataLayout();
  if(layout.getStringRepresentation()!=before->getDataLayout().getStringRepresentation()||
     !layout.isLittleEndian()||layout.getPointerSizeInBits()!=64)
   throw std::runtime_error("object side fields require matching little-endian 64-bit pointer ABIs");
  auto *oldState=description(*before,argv[7]),*newState=description(*after,argv[7]);
  auto *oldOwner=description(*before,argv[5]),*newOwner=description(*after,argv[5]);
  std::set<std::pair<DIType *,DIType *>> seen;
  if(!component_link::sameSourceType(oldOwner,newOwner,seen))throw std::runtime_error("owner layout/contract changed");
  struct Plan {LoadInst *root;std::map<std::string,Field> oldFields,newFields;std::vector<Access> memory;StructType *oldShape;};
  std::vector<Plan> plans;std::map<std::string,Field> additions;std::map<std::string,APInt> defaults;
  for(int i=9;i<argc;++i) {
   auto pair=StringRef(argv[i]).split('=');APInt number;
   if(pair.first.empty()||pair.second.empty()||pair.second.getAsInteger(0,number)||!defaults.emplace(pair.first.str(),number).second)
    throw std::runtime_error("invalid or repeated field default");
  }
  for(auto &function:*after) {
   auto candidates=roots(function,argv[5],argv[6]);std::vector<LoadInst *> current;
   for(auto *root:candidates)if(rootRecord(root)==newState)current.push_back(root);
   if(current.empty())continue;
   auto *original=before->getFunction(function.getName());
   if(!original||original->isDeclaration()||original->getFunctionType()!=function.getFunctionType()||
      original->getCallingConv()!=function.getCallingConv())throw std::runtime_error("owner function ABI changed");
   for(unsigned i=0;i<function.arg_size();++i)
    if(function.getAttributes().getParamAttrs(i)!=original->getAttributes().getParamAttrs(i))throw std::runtime_error("owner argument contract changed");
   auto previous=roots(*original,argv[5],argv[6]);
   llvm::erase_if(previous,[&](auto *root){return rootRecord(root)!=oldState;});
   if(previous.empty())throw std::runtime_error("original owner function has no data-slot load");
   auto *oldShape=rootShape(previous.front(),oldState,before->getDataLayout());
   auto oldFields=recordFields(oldShape,oldState,before->getDataLayout());
   for(auto *root:current) {
    auto *newShape=rootShape(root,newState,layout);auto fields=recordFields(newShape,newState,layout);
    for(auto &[name,field]:oldFields) {
     auto found=fields.find(name);
     if(found==fields.end()||!sameFieldType(field,found->second))throw std::runtime_error("retained field representation changed");
    }
    for(auto &[name,field]:fields)if(!oldFields.count(name)) {
     if(!scalarInteger(field))throw std::runtime_error("added object field needs a full-width integer");
     if(auto found=additions.find(name);found!=additions.end()&&!sameFieldType(found->second,field))throw std::runtime_error("conflicting side fields");
     additions[name]=field;
    }
    // Access carries pointers into its field map; rebuild after moving maps.
    plans.push_back({root,std::move(oldFields),std::move(fields),{},oldShape});
    plans.back().memory=accesses(root,plans.back().newFields,layout);
    oldFields=recordFields(oldShape,oldState,before->getDataLayout());
   }
  }
  if(plans.empty())throw std::runtime_error("no cached object field accesses");
  std::set<Value *> allowed;std::set<StructType *> shapes;
  for(auto &plan:plans){allowed.insert(plan.root);shapes.insert(rootShape(plan.root,newState,layout));}
  // Do not publish a partially lowered supplied module. Direct state
  // interfaces, other allocations and unaccounted local pointers need the
  // earlier static policy or an owned epoch. Complete source intake and
  // opaque assembly/lifetime users remain the publication planner's contract.
  for(auto &global:after->globals()) {
   SmallVector<DIGlobalVariableExpression *,2> variables;global.getDebugInfo(variables);
   for(auto *variable:variables) {std::set<DIType *> visited;
    if(containsState(variable->getVariable()->getType(),newState,visited))
     throw std::runtime_error("state global needs another side-storage policy");
   }
  }
  for(auto &function:*after)if(!function.isDeclaration()) {
   auto *scope=function.getSubprogram();
   if(scope&&scope->getType())for(auto *type:scope->getType()->getTypeArray()) {
    std::set<DIType *> visited;
    if(containsState(type,newState,visited))throw std::runtime_error("direct state interface needs another side-storage policy");
   }
   auto checkVariable=[&](auto &value) {
    std::set<DIType *> visited;
    if(!containsState(value.getVariable()->getType(),newState,visited))return;
    for(auto *location:value.location_ops())
     if(!isa<UndefValue>(location)&&!isa<PoisonValue>(location)&&
        !isa<ConstantPointerNull>(location)&&!allowed.count(location))
      throw std::runtime_error("unaccounted state variable needs another side-storage policy");
   };
   for(auto &instruction:instructions(function)) {
    if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction))if(shapes.count(dyn_cast<StructType>(gep->getSourceElementType()))) {
     int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),offset,layout);
     if(!allowed.count(base))throw std::runtime_error("state access outside cached owner slot");
    }
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))checkVariable(*value);
    for(auto &value:instruction.getDbgValueRange())checkVariable(value);
   }
  }
  if(defaults.size()!=additions.size())throw std::runtime_error("every added field needs an explicit default");
  for(auto &[name,field]:additions) {
   auto found=defaults.find(name);
   if(found==defaults.end()||found->second.getActiveBits()>field.size*8)throw std::runtime_error("field default is missing or out of range");
  }
  if(additions.empty()) {
   // An opaque owner slot still contains the original allocation. Rebuild
   // addresses only; there is no side view, constructor or first-use change.
   json::Array rewritten;
   for(auto &plan:plans)
    relocateRootFields(*after,plan.root,oldState,newState,plan.oldShape,
     rootShape(plan.root,newState,layout),plan.oldFields,plan.memory,rewritten);
   lowerFieldRelocations(*after);
   if(verifyModule(*after,&errs()))return 2;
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
  auto *oldPointer=debug.createPointerType(oldState,64);
  members.push_back(debug.createMemberType(forward,"original",file,0,64,64,0,DINode::FlagZero,oldPointer));
  for(auto &[name,field]:additions)members.push_back(debug.createMemberType(forward,name,file,0,field.size*8,
   layout.getABITypeAlign(field.type).value()*8,positions->getElementOffsetInBits(indexes.at(name)),DINode::FlagZero,field.debug));
  auto *viewDebug=debug.createStructType(cu,view->getName(),file,0,layout.getTypeAllocSizeInBits(view),
   layout.getABITypeAlign(view).value()*8,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
  debug.replaceTemporary(TempDIType(forward),viewDebug);debug.retainType(viewDebug);
  auto *viewPointer=debug.createPointerType(viewDebug,64);json::Array accessesReport,storage;
  for(auto &plan:plans) {
   // The loaded pointer now denotes the physical side view, not the logical
   // expanded source record. Do not retain its old size/alignment promises.
   for(auto kind:{LLVMContext::MD_dereferenceable,LLVMContext::MD_dereferenceable_or_null,
                  LLVMContext::MD_align,LLVMContext::MD_nonnull})plan.root->setMetadata(kind,nullptr);
   debugRoot(*plan.root->getFunction(),plan.root,viewPointer);
   for(auto access:plan.memory) {
    IRBuilder<> builder(access.instruction);Value *pointer;Align available(1);bool added=indexes.count(access.field->name);
    if(added) {
     pointer=builder.CreateStructGEP(view,plan.root,indexes.at(access.field->name));available=layout.getABITypeAlign(access.field->type);
    }else {
     auto *original=builder.CreateLoad(builder.getPtrTy(),plan.root,"side.original");
     pointer=builder.CreateGEP(builder.getInt8Ty(),original,builder.getInt64(plan.oldFields.at(access.field->name).offset));
     available=commonAlignment(layout.getABITypeAlign(plan.oldShape),plan.oldFields.at(access.field->name).offset);
    }
    auto *instruction=access.instruction;
    if(auto *load=dyn_cast<LoadInst>(instruction)) {
     if(load->isAtomic()&&load->getAlign()>available)throw std::runtime_error("retained atomic field alignment is insufficient");
     load->setOperand(0,pointer);load->setAlignment(std::min(load->getAlign(),available));
    }else if(auto *store=dyn_cast<StoreInst>(instruction)) {
     if(store->isAtomic()&&store->getAlign()>available)throw std::runtime_error("retained atomic field alignment is insufficient");
     store->setOperand(1,pointer);store->setAlignment(std::min(store->getAlign(),available));
    }else {
     auto alignment=isa<AtomicRMWInst>(instruction)?cast<AtomicRMWInst>(instruction)->getAlign():cast<AtomicCmpXchgInst>(instruction)->getAlign();
     if(alignment>available)throw std::runtime_error("atomic side-field alignment is insufficient");
     instruction->setOperand(0,pointer);
    }
    for(auto kind:{LLVMContext::MD_tbaa,LLVMContext::MD_tbaa_struct,LLVMContext::MD_alias_scope,LLVMContext::MD_noalias})instruction->setMetadata(kind,nullptr);
    accessesReport.push_back(json::Object{{"function",instruction->getFunction()->getName()},{"field",access.field->name},{"side",added}});
   }
  }
  if(after->getNamedValue(argv[8]))throw std::runtime_error("initializer symbol already exists");
  IRBuilder<> builder(context);auto *pointer=builder.getPtrTy();auto *init=Function::Create(FunctionType::get(builder.getInt32Ty(),{pointer,pointer,pointer},false),GlobalValue::ExternalLinkage,argv[8],*after);
  auto *model=plans.front().root->getFunction();
  if(model->hasFnAttribute(Attribute::NoRedZone))init->addFnAttr(Attribute::NoRedZone);
  for(auto name:{"target-cpu","target-features","tune-cpu","frame-pointer","function-return"})
   if(model->hasFnAttribute(name))init->addFnAttr(model->getFnAttribute(name));
  auto *voidPointer=debug.createPointerType(nullptr,64);auto *integer=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
  auto *scope=debug.createFunction(cu,argv[8],argv[8],file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({integer,voidPointer,voidPointer,voidPointer})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  init->setSubprogram(scope);builder.SetInsertPoint(BasicBlock::Create(context,"entry",init));builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
  builder.CreateStore(init->getArg(0),builder.CreateStructGEP(view,init->getArg(1),0));
  for(auto &[name,field]:additions) {
   builder.CreateStore(ConstantInt::get(context,defaults.at(name).zextOrTrunc(field.size*8)),builder.CreateStructGEP(view,init->getArg(1),indexes.at(name)));
   storage.push_back(json::Object{{"field",name},{"offset",int64_t(positions->getElementOffset(indexes.at(name)))},{"bytes",int64_t(field.size)}});
  }
  builder.CreateRet(builder.getInt32(0));debug.finalize();
  if(verifyModule(*after,&errs()))return 2;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 2;WriteBitcodeToFile(*after,output);output.close();
  raw_fd_ostream report(argv[4],error);if(error)return 2;
  report<<json::Value(json::Object{{"side_bytes",int64_t(layout.getTypeAllocSize(view))},{"side_alignment",int64_t(layout.getABITypeAlign(view).value())},
   {"owner",argv[5]},{"data_field",argv[6]},{"state",argv[7]},{"initializer",argv[8]},{"storage",std::move(storage)},
   {"accesses",std::move(accessesReport)},{"scope","cached opaque owner slot; Native lifetime/quietness/complete-user contracts; no pointer trust or verifier admission"}})<<'\n';
 }catch(const std::runtime_error &error){
  errs()<<error.what()<<'\n';std::error_code io;raw_fd_ostream report(argv[4],io);
  if(!io)report<<json::Value(json::Object{{"status","unsupported"},{"reason",error.what()}})<<'\n';return 1;
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 2;}
 return 0;
}
