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
  auto *oldState=description(*before,argv[7]),*newState=description(*after,argv[7]);
  auto *oldOwner=description(*before,argv[5]),*newOwner=description(*after,argv[5]);
  std::set<std::pair<DIType *,DIType *>> seen;
  // The original representation belongs to the described record, not to
  // every function that starts using it in the candidate. Reuse one complete
  // original owner-slot shape across all candidate readers, including new
  // functions and old functions whose original body did not read the slot.
  StructType *oldShape=nullptr;
  for(auto &function:*before) {
   for(auto *root:roots(function,argv[5],argv[6]))
    if(rootRecord(root,false,oldState)==oldState)
     if(auto *shape=rootShape(root,oldState,before->getDataLayout(),false)){oldShape=shape;break;}
   // Captured frontend IR can retain out-of-line accessors and argument
   // allocas. Their Source return type and the caller's complete GEP shape
   // describe the same record without first optimizing the reference module.
   if(!oldShape)for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
    auto *callee=call->getCalledFunction();auto *scope=callee?callee->getSubprogram():nullptr;
    if(!scope||!scope->getType())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()&&pointerRecord(signature[0])==oldState)
     if(auto *shape=rootShape(call,oldState,before->getDataLayout(),false)){oldShape=shape;break;}
   }
   if(oldShape)break;
  }
  if(!oldShape)throw std::runtime_error("original owner module has no complete data-slot shape");
  
  struct Plan {LoadInst *root;std::map<std::string,Field> oldFields,newFields;std::vector<Access> memory;StructType *oldShape;};
  std::vector<Plan> plans;std::map<std::string,Field> additions;std::map<std::string,APInt> defaults;
  for(int i=9;i<argc;++i) {
   auto pair=StringRef(argv[i]).split('=');APInt number;
   if(pair.second.getAsInteger(0,number))throw std::runtime_error("invalid integer field default");
   defaults.insert_or_assign(pair.first.str(),number);
  }
  for(auto &function:*after) {
   auto candidates=roots(function,argv[5],argv[6]);std::vector<LoadInst *> current;
   for(auto *root:candidates)if(rootRecord(root,true,newState)==newState)current.push_back(root);
   if(current.empty())continue;
   auto oldFields=recordFields(oldShape,oldState,before->getDataLayout());
   for(auto *root:current) {
    auto *newShape=rootShape(root,newState,layout);auto fields=recordFields(newShape,newState,layout);
    for(auto &[name,field]:oldFields) {
     auto found=fields.find(name);
     if(found==fields.end()||!sameFieldType(field,found->second))throw std::runtime_error("retained field representation changed");
    }
    for(auto &[name,field]:fields)if(!oldFields.count(name)) {
     additions[name]=field;
    }
    // Access carries pointers into its field map; rebuild after moving maps.
    plans.push_back({root,std::move(oldFields),std::move(fields),{},oldShape});
    plans.back().memory=accesses(root,plans.back().newFields,layout);
    oldFields=recordFields(oldShape,oldState,before->getDataLayout());
   }
  }
  std::set<Value *> allowed;std::set<StructType *> shapes;
  for(auto &plan:plans){allowed.insert(plan.root);shapes.insert(rootShape(plan.root,newState,layout));}
  if(additions.empty()) {
   // An opaque owner slot still contains the original allocation. Rebuild
   // addresses only; there is no side view, constructor or first-use change.
   json::Array rewritten;
   for(auto &plan:plans)
    relocateRootFields(*after,plan.root,oldState,newState,plan.oldShape,
     rootShape(plan.root,newState,layout),plan.oldFields,plan.memory,rewritten);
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
  auto *oldPointer=debug.createPointerType(oldState,layout.getPointerSizeInBits());
  members.push_back(debug.createMemberType(forward,"original",file,0,layout.getPointerSizeInBits(),layout.getPointerABIAlignment(0).value()*8,0,DINode::FlagZero,oldPointer));
  for(auto &[name,field]:additions)members.push_back(debug.createMemberType(forward,name,file,0,field.size*8,
   layout.getABITypeAlign(field.type).value()*8,positions->getElementOffsetInBits(indexes.at(name)),DINode::FlagZero,field.debug));
  auto *viewDebug=debug.createStructType(cu,view->getName(),file,0,layout.getTypeAllocSizeInBits(view),
   layout.getABITypeAlign(view).value()*8,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
  debug.replaceTemporary(TempDIType(forward),viewDebug);debug.retainType(viewDebug);
  auto *viewPointer=debug.createPointerType(viewDebug,layout.getPointerSizeInBits());json::Array accessesReport,storage;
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
    accessesReport.push_back(json::Object{{"function",access.function()->getName()},{"field",access.field->name},{"side",added},
     {"field_offset",int64_t(access.within)},{"address_kind",int64_t(access.address)},{"index_terms",int64_t(access.terms.size())}});
   }
  }
  IRBuilder<> builder(context);auto *pointer=builder.getPtrTy();auto *init=Function::Create(FunctionType::get(builder.getInt32Ty(),{pointer,pointer,pointer},false),GlobalValue::ExternalLinkage,argv[8],*after);
  auto *model=plans.front().root->getFunction();
  if(model->hasFnAttribute(Attribute::NoRedZone))init->addFnAttr(Attribute::NoRedZone);
  for(auto name:{"target-cpu","target-features","tune-cpu","frame-pointer","function-return"})
   if(model->hasFnAttribute(name))init->addFnAttr(model->getFnAttribute(name));
  auto *voidPointer=debug.createPointerType(nullptr,layout.getPointerSizeInBits());auto *integer=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
  auto *scope=debug.createFunction(cu,init->getName(),init->getName(),file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({integer,voidPointer,voidPointer,voidPointer})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  init->setSubprogram(scope);builder.SetInsertPoint(BasicBlock::Create(context,"entry",init));builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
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
  builder.CreateRet(builder.getInt32(0));debug.finalize();
  
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 2;WriteBitcodeToFile(*after,output);output.close();
  raw_fd_ostream report(argv[4],error);if(error)return 2;
  report<<json::Value(json::Object{{"side_bytes",int64_t(layout.getTypeAllocSize(view))},{"side_alignment",int64_t(layout.getABITypeAlign(view).value())},
   {"owner",argv[5]},{"data_field",argv[6]},{"state",argv[7]},{"initializer",init->getName()},{"default_representation","target field bits"},{"storage",std::move(storage)},
   {"accesses",std::move(accessesReport)},{"scope","cached owner-slot accesses; other source allocations and interfaces retain their LLVM representation; no population, lifetime or verifier proof"}})<<'\n';
 }catch(const std::runtime_error &error){
  errs()<<error.what()<<'\n';std::error_code io;raw_fd_ostream report(argv[4],io);
  if(!io)report<<json::Value(json::Object{{"status","unsupported"},{"reason",error.what()}})<<'\n';return 1;
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 2;}
 return 0;
}
