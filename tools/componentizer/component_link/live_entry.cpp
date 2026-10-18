// SPDX-License-Identifier: GPL-2.0-only
// Generate a native-entry adapter from an already compiled source member.
// No symbol-specific adapters or source bodies are supplied by this tool.
#include "../btf_image.h"
#include "../btf_object_layout.h"
#include <llvm/IR/InstIterator.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Transforms/IPO/GlobalDCE.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Passes/PassBuilder.h>
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf_storage_types.h"
#include "../native_set/typed_kernel_globals.h"
#include "../plan/koperation_result.h"
static bool debugOnly(const Argument &argument) {
 for(const User *user:argument.users())if(!isa<DbgInfoIntrinsic>(user))return false;
 return true;
}
int main(int argc,char **argv) {
 if(argc!=6){errs()<<"usage: live-entry compiled.bc image-btf symbol output.bc report.json\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 ebpfos::BTF image(argv[2]);
 if(!image.data){errs()<<image.error<<'\n';return 4;}
 StringRef symbol(argv[3]);Function *source=module->getFunction(symbol);
 if(!source)for(auto &function:*module)
  if(!function.isDeclaration()&&function.getSubprogram()&&function.getSubprogram()->getName()==symbol) {
   if(source){errs()<<"ambiguous compiled source name\n";return 5;}
   source=&function;
  }
 json::Object report{{"function",symbol.str()},{"source_modified",false},{"verified",false},{"activated",false}};
 auto finish=[&](StringRef status,int result) {
  report["status"]=status.str();std::error_code error;raw_fd_ostream out(argv[5],error,sys::fs::OF_None);
  if(error){errs()<<error.message()<<'\n';return 6;}
  out<<json::Value(std::move(report))<<'\n';return result;
 };
 if(!source||source->isDeclaration())return finish("missing_compiled_source",7);
 // Already lowered instruction descriptors still contain image-local IDs.
 // Check each emitted use against its compiler binding, not just whatever
 // unrelated function happens to have that number in this execution image.
 for(auto &function:*module)for(auto &instruction:instructions(function)) {
  auto *call=dyn_cast<CallBase>(&instruction);
  if(!call||!call->isInlineAsm())continue;
  auto *assembly=cast<InlineAsm>(call->getCalledOperand());
  if(assembly->getAsmString().empty())continue;
  unsigned id=ebpfos::koperationFunction(instruction);std::string operation;
  if(ebpfos::protectedCallTarget(*call)) {
   auto *binding=ebpfos::existingKoperationMetadata(instruction,"ebpfos.asm.protected-call");
   auto *number=mdconst::dyn_extract<ConstantInt>(binding->getOperand(1));
   id=number->getZExtValue();
  }
  auto *bindings=module->getNamedMetadata("ebpfos.koperation.bindings");
  if(bindings)for(auto *row:bindings->operands()) {
   if(row->getNumOperands()!=2)continue;
   auto *name=dyn_cast<MDString>(row->getOperand(0));
   auto *number=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
   if(name&&number&&number->getZExtValue()==id) {
    if(!operation.empty())return finish("ambiguous_native_instruction",7);
    operation=name->getString().str();
   }
  }
  std::string name="bpf_ebpfos_kop_"+operation;
  auto matches=image.find(BTF_KIND_FUNC,name);
  if(!id||operation.empty()||matches.size()!=1||matches[0]!=id) {
   report["instruction_symbol"]=name;report["compiled_instruction_id"]=int64_t(id);
   report["execution_instruction_id"]=matches.size()==1?int64_t(matches[0]):0;
   return finish("native_instruction_binding",7);
  }
 }
 auto functions=image.find(BTF_KIND_FUNC,symbol);
 if(functions.size()!=1)return finish("missing_or_ambiguous_native_entry",7);
 const auto *prototype=image.type(image.type(functions[0])->type);
 if(!prototype||!btf_is_func_proto(prototype))return finish("invalid_native_prototype",7);
 report["native_btf_id"]=int64_t(functions[0]);report["native_prototype"]=int64_t(image.type(functions[0])->type);
 SmallVector<unsigned,8> registers;
 SmallVector<std::pair<unsigned,unsigned>,8> tail;
 auto packet=source->getFnAttribute("ebpfos.scalar-tail");
 if(packet.isStringAttribute()) {
  StringRef description=packet.getValueAsString();
  if(!description.consume_front("r"))return finish("invalid_scalar_packet",7);
  auto parts=description.split(';');SmallVector<StringRef,8> indices;
  parts.first.split(indices,',',-1,false);
  for(auto item:indices){unsigned index;if(item.getAsInteger(10,index))return finish("invalid_scalar_packet",7);registers.push_back(index);}
  description=parts.second;
  while(!description.empty()) {
   auto field=description.split(';');description=field.second;
   auto item=field.first.split(':');unsigned index,width;StringRef bits=item.second;
   if(item.first.getAsInteger(10,index)||!bits.consume_front("i"))return finish("invalid_scalar_packet",7);
   auto digits=bits.take_while([](char c){return c>='0'&&c<='9';});
   if(digits.getAsInteger(10,width)||!width||width>64)return finish("invalid_scalar_packet",7);
   bits=bits.drop_front(digits.size());
   if(llvm::any_of(bits,[](char c){return c!='s'&&c!='z'&&c!='r';}))return finish("invalid_scalar_packet",7);
   tail.push_back({index,width});
  }
  std::set<unsigned> used(registers.begin(),registers.end());
  if(used.size()!=registers.size()||tail.empty())return finish("invalid_scalar_packet",7);
  for(auto [index,width]:tail) {
   if(!used.insert(index).second||index>=btf_vlen(prototype))return finish("invalid_scalar_packet",7);
   const auto *native=image.type(image.strip(btf_params(prototype)[index].type));
   bool scalar=btf_is_int(native)||btf_is_enum(native)||btf_is_enum64(native);
   bool boolean=btf_is_int(native)&&(btf_int_encoding(native)&BTF_INT_BOOL)&&width==1;
   if(btf_is_ptr(native)?width!=64:!scalar||(!boolean&&native->size*8!=width))return finish("scalar_packet_native_type",7);
  }
  if(used.size()!=btf_vlen(prototype)||source->arg_size()!=registers.size()+1||
     !source->getArg(registers.size())->getType()->isPointerTy())return finish("physical_argument_count",7);
 } else for(unsigned index=0;index<btf_vlen(prototype);++index)registers.push_back(index);
 if(source->isVarArg()||source->arg_size()!=registers.size()+(tail.empty()?0:1))return finish("physical_argument_count",7);
 for(unsigned index:registers)if(index>=btf_vlen(prototype))return finish("invalid_scalar_packet",7);
 if(module->getDataLayout().getPointerSize()!=btf__pointer_size(image.data))return finish("pointer_storage_size",7);
 auto *result=source->getReturnType();unsigned nativeResult=image.strip(prototype->type);
 auto *nativeReturn=nativeResult?image.type(nativeResult):nullptr;
 // This is the current L1 interface's result rule, not verifier evidence.
 // Unsupported result classes are reported for the whole cohort, not cast
 // to scalars to conceal a pointer/aggregate result from the loader.
 if(nativeReturn&&(!(btf_is_int(nativeReturn)||btf_is_enum(nativeReturn)||btf_is_enum64(nativeReturn))||
    !nativeReturn->size||nativeReturn->size>8))return finish("native_result_contract",7);
 if((!nativeReturn&&!result->isVoidTy())||(nativeReturn&&
    (!result->isIntegerTy()||result->getIntegerBitWidth()>64)))return finish("physical_result_type",7);
 if(nativeReturn&&result->getIntegerBitWidth()!=nativeReturn->size*8&&
    !(btf_is_int(nativeReturn)&&(btf_int_encoding(nativeReturn)&BTF_INT_BOOL)&&result->isIntegerTy(1)))
  return finish("physical_result_width",7);
 ImageTypes storageTypes(argv[2],module->getDataLayout());
 DISubroutineType *logical=nullptr;
 if(auto *saved=source->getMetadata("ebpfos.source.value-abi"))
  if(saved->getNumOperands()==1)logical=dyn_cast_or_null<DISubroutineType>(saved->getOperand(0));
 if(!logical&&source->getSubprogram())logical=source->getSubprogram()->getType();
 if(!logical||logical->getTypeArray().size()!=btf_vlen(prototype)+1)
  return finish("source_prototype_missing",7);
 for(unsigned index=0;index<logical->getTypeArray().size();++index) {
  unsigned native=index?btf_params(prototype)[index-1].type:prototype->type;
  auto *description=dyn_cast_or_null<DIType>(logical->getTypeArray()[index]);
  if(!ebpfos::objectParameterLayout(storageTypes,native,description)) {
   report["prototype_index"]=int(index);
   return finish("source_prototype_layout",7);
  }
 }
 SmallVector<bool,8> unusedAddresses;
 json::Array arguments;
 for(auto &argument:source->args()) {
  if(!tail.empty()&&argument.getArgNo()==registers.size()){unusedAddresses.push_back(false);break;}
  unsigned nativeIndex=registers[argument.getArgNo()];
  unsigned native=image.strip(btf_params(prototype)[nativeIndex].type);
  const auto *type=native?image.type(native):nullptr;auto *physical=argument.getType();bool unused=false;
  if(!type)return finish("missing_argument_type",7);
  if(argument.hasByValAttr()||argument.hasStructRetAttr()||argument.hasInAllocaAttr()||argument.hasPreallocatedAttr())
   return finish("aggregate_argument_contract",7);
  if(physical->isPointerTy()) {
   if(physical->getPointerAddressSpace()||!btf_is_ptr(type))return finish("physical_pointer_argument",7);
   auto *signature=source->getSubprogram()?source->getSubprogram()->getType():nullptr;
   if(!signature||signature->getTypeArray().size()!=source->arg_size()+1||
      !ebpfos::objectParameterLayout(storageTypes,btf_params(prototype)[nativeIndex].type,
       dyn_cast_or_null<DIType>(signature->getTypeArray()[argument.getArgNo()+1])))
    return finish("physical_pointer_layout",7);
  } else if(physical->isIntegerTy()&&physical->getIntegerBitWidth()<=64) {
   if(btf_is_ptr(type)) {
    // An unused optimized parameter can receive zero without laundering a
    // native kernel pointer into a scalar. Every actual use must be debug.
    if(!debugOnly(argument))return finish("pointer_argument_became_scalar",7);
    unused=true;
   } else {
    bool integer=btf_is_int(type)||btf_is_enum(type)||btf_is_enum64(type);
    unsigned bits=type->size*8;
    bool boolean=btf_is_int(type)&&(btf_int_encoding(type)&BTF_INT_BOOL)&&physical->isIntegerTy(1);
    if(!integer||(!boolean&&physical->getIntegerBitWidth()!=bits))return finish("physical_integer_width",7);
   }
  } else return finish("physical_argument_type",7);
  unusedAddresses.push_back(unused);
  arguments.push_back(json::Object{{"index",int(argument.getArgNo())},{"native_index",int(nativeIndex)},{"native_type",int64_t(native)},{"unused_address",unused}});
 }
 report["arguments"]=std::move(arguments);
 report["packet_fields"]=int(tail.size());
 // Source globals remain the running kernel's allocations. Reuse the common
 // storage importer; a copied initializer is not live kernel state.
 report["kernel_storage"]=ebpfos::native_set::importTypedKernelGlobals(*module,storageTypes,argv[2],
  [&](Type *value,unsigned id){return matchesStorage(storageTypes,value,id);});
 // Available-external initializers are compiler witnesses, not emitted
 // allocations. Remove them after storage binding so their callback addresses
 // do not become spurious native imports in an otherwise unrelated entry.
 for(auto &global:module->globals())if(global.hasAvailableExternallyLinkage()) {
  global.setInitializer(nullptr);global.setLinkage(GlobalValue::ExternalLinkage);
 }
 // Scope only data emission. Independent global function bodies and their
 // verifier contracts stay global. A native allocation unused by this object
 // need not be emitted merely because its source definition was external.
 for(auto &global:module->globals())if(global.hasInitializer()&&global.getSection()!=".ksyms"&&
     !global.hasAppendingLinkage()&&global.getSection()!=".maps")global.setLinkage(GlobalValue::InternalLinkage);
 ModuleAnalysisManager analyses;PassBuilder passes;passes.registerModuleAnalyses(analyses);GlobalDCEPass().run(*module,analyses);
 json::Array unbound;
 for(auto &global:module->globals()) {
  if(global.use_empty()||global.getSection()==".ksyms"||global.getSection()==".maps"||global.hasAppendingLinkage())continue;
  auto *array=dyn_cast<ArrayType>(global.getValueType());
  bool bytes=global.isConstant()&&global.hasGlobalUnnamedAddr()&&array&&array->getElementType()->isIntegerTy(8)&&
   global.hasInitializer()&&isa<ConstantDataArray>(global.getInitializer());
  if(bytes) {
   SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
   bytes=llvm::all_of(descriptions,[](auto *description) {
    return description->getVariable()->getName().empty()&&!description->getExpression()->getNumElements();
   });
  }
  if(bytes)continue;
  unbound.push_back(json::Object{{"symbol",global.getName().str()},{"status","source storage not bound to the running kernel"}});
 }
 if(!unbound.empty()){report["unbound_storage"]=std::move(unbound);return finish("kernel_storage_contract",7);}
 for(auto &global:make_early_inc_range(module->globals()))if(global.isDeclaration()) {
  global.removeDeadConstantUsers();if(global.use_empty())global.eraseFromParent();
 }
 for(auto &function:make_early_inc_range(*module))if(function.isDeclaration()) {
  function.removeDeadConstantUsers();if(function.use_empty())function.eraseFromParent();
 }
 for(auto &global:make_early_inc_range(module->globals()))if(global.isDeclaration()&&global.getSection()==".ksyms") {
  auto *shape=dyn_cast<StructType>(global.getValueType());
  if(!shape||shape->getNumElements())continue;
  auto variables=image.find(BTF_KIND_VAR,global.getName());
  if(variables.size()!=1)return finish("native_storage_identity",7);
  auto bytes=btf__resolve_size(image.data,image.type(variables[0])->type);
  SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
  report["native_storage_symbol"]=global.getName().str();report["native_storage_bytes"]=bytes;
  report["source_storage_bits"]=descriptions.size()==1?int64_t(descriptions[0]->getVariable()->getType()->getSizeInBits()):-1;
  if(bytes<=0||descriptions.size()!=1||descriptions[0]->getVariable()->getType()->getSizeInBits()!=uint64_t(bytes)*8)
   return finish("native_storage_layout",7);
  auto *replacement=new GlobalVariable(*module,ArrayType::get(Type::getInt8Ty(context),bytes),
   global.isConstant(),GlobalValue::ExternalLinkage,nullptr,"");
  replacement->copyAttributesFrom(&global);
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;global.getAllMetadata(metadata);
  for(auto [kind,node]:metadata)replacement->setMetadata(kind,node);
  replacement->takeName(&global);global.replaceAllUsesWith(replacement);global.eraseFromParent();
 }
 for(auto &function:*module)if(!function.isDeclaration())function.setSection(".text");
 auto *type=FunctionType::get(Type::getInt64Ty(context),{PointerType::get(context,0)},false);
 auto *entry=Function::Create(type,GlobalValue::ExternalLinkage,"ebpfos_live_entry",module.get());
 entry->setSection("fentry/"+symbol.str());entry->addFnAttr(Attribute::NoUnwind);
 DIBuilder debug(*module,true);auto *file=debug.createFile("generated-native-entry",".");
 auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS generic live entry",false,"",0);
 auto *word=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,debug.createPointerType(word,64)}));
 auto *scope=debug.createFunction(file,entry->getName(),entry->getName(),file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 scope->replaceUnit(unit);entry->setSubprogram(scope);
 entry->getArg(0)->setName("ctx");
 debug.createParameterVariable(scope,"ctx",1,file,1,debug.createPointerType(word,64),true);
 IRBuilder<> builder(BasicBlock::Create(context,"entry",entry));
 builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
 SmallVector<Value *,8> values;
 for(auto &argument:source->args()) {
  Type *physical=argument.getType();Value *value;
  if(!tail.empty()&&argument.getArgNo()==registers.size()) {
   auto *storage=ArrayType::get(builder.getInt64Ty(),tail.size());
   auto *frame=builder.CreateAlloca(storage,nullptr,"scalar.packet");frame->setAlignment(Align(8));
   for(unsigned index=0;index<tail.size();++index) {
    auto [nativeIndex,width]=tail[index];
    auto *slot=builder.CreateConstGEP1_64(builder.getInt64Ty(),entry->getArg(0),nativeIndex);
    Value *wordValue=builder.CreateLoad(builder.getInt64Ty(),slot);
    const auto *native=image.type(image.strip(btf_params(prototype)[nativeIndex].type));
    // Keep pointer authority visible to the ordinary verifier. Never turn a
    // typed native pointer into an unconstrained scalar to pass packet checks.
    if(btf_is_ptr(native))wordValue=builder.CreateIntToPtr(wordValue,builder.getPtrTy());
    else if(width<64)wordValue=builder.CreateZExt(builder.CreateTrunc(wordValue,builder.getIntNTy(width)),builder.getInt64Ty());
    builder.CreateStore(wordValue,builder.CreateConstInBoundsGEP2_32(storage,frame,0,index))->setAlignment(Align(8));
   }
   value=frame;
  } else if(unusedAddresses[argument.getArgNo()])value=ConstantInt::get(physical,0);
  else {
   auto *slot=builder.CreateConstGEP1_64(builder.getInt64Ty(),entry->getArg(0),registers[argument.getArgNo()]);
   value=builder.CreateLoad(builder.getInt64Ty(),slot);
   value=physical->isPointerTy()?builder.CreateIntToPtr(value,physical):builder.CreateTruncOrBitCast(value,physical);
  }
  values.push_back(value);
 }
 auto *call=builder.CreateCall(source,values);call->setCallingConv(source->getCallingConv());call->setAttributes(source->getAttributes());
 if(result->isVoidTy())builder.CreateRet(builder.getInt64(0));
 else {
  bool signedResult=btf_is_int(nativeReturn)?(btf_int_encoding(nativeReturn)&BTF_INT_SIGNED):btf_kflag(nativeReturn);
  builder.CreateRet(signedResult?builder.CreateSExtOrBitCast(call,builder.getInt64Ty()):builder.CreateZExtOrBitCast(call,builder.getInt64Ty()));
 }
 bool license=false;for(auto &global:module->globals())if(global.hasSection()&&global.getSection()=="license")license=true;
 if(!license) {
  auto *value=ConstantDataArray::getString(context,"GPL",true);
  auto *global=new GlobalVariable(*module,value->getType(),true,GlobalValue::ExternalLinkage,value,"ebpfos_live_license");global->setSection("license");
 }
 debug.finalize();
 // The entry adapter is an ABI boundary, not a reason to add a second call
 // on every invocation. Inline the bound source body using LLVM's ordinary
 // transformation. Keep the original definition and its independent contract.
 // Transport write ownership onto the copied instructions just as the common
 // aggregate-ABI inliner does; restore the original instructions afterwards.
 SmallVector<Instruction *,16> described;
 if(auto *fields=source->getMetadata("ebpfos.source.write.fields")) {
  SmallVector<Metadata *,5> description={MDString::get(context,source->getName()),fields,
   source->getMetadata("ebpfos.source.write.ranges"),source->getMetadata("ebpfos.source.write.globals")};
  if(auto *bits=source->getMetadata("ebpfos.source.write.bitfields"))description.push_back(bits);
  auto *owner=MDNode::get(context,description);
  for(auto &instruction:instructions(source))
   if((isa<StoreInst>(instruction)||isa<AtomicRMWInst>(instruction)||
       isa<AtomicCmpXchgInst>(instruction)||isa<MemIntrinsic>(instruction))&&
      !instruction.getMetadata("ebpfos.source.write.function")) {
    instruction.setMetadata("ebpfos.source.write.function",owner);described.push_back(&instruction);
   }
 }
 // Native context pointers and compiled global inputs have distinct verifier
 // contracts. Keep that checked boundary if a source formal is forwarded to
 // an external pointer consumer. Inlining must not discard the callee's input
 // contract or ask the entry context to satisfy a stronger lifetime promise.
 bool forwardedPointer=false;
 for(auto &instruction:instructions(source))if(auto *consumer=dyn_cast<CallBase>(&instruction)) {
  auto *callee=consumer->getCalledFunction();
  if(!callee||!callee->isDeclaration()||callee->isIntrinsic())continue;
  for(auto &operand:consumer->args())if(operand->getType()->isPointerTy()) {
   auto *origin=dyn_cast<Argument>(getUnderlyingObject(operand));
   if(origin&&origin->getParent()==source)forwardedPointer=true;
  }
 }
 InlineFunctionInfo information;
 auto inlined=forwardedPointer?InlineResult::failure("native pointer input contract"):InlineFunction(*call,information);
 for(auto *instruction:described)instruction->setMetadata("ebpfos.source.write.function",nullptr);
 report["entry_body_inlined"]=inlined.isSuccess();
 if(!inlined.isSuccess())report["inline_refusal"]=inlined.getFailureReason();
 if(verifyModule(*module,&errs()))return finish("invalid_adapter_ir",8);
 std::error_code error;raw_fd_ostream out(argv[4],error,sys::fs::OF_None);if(error)return finish("output_error",8);
 WriteBitcodeToFile(*module,out);return finish("prepared_for_entry_verification",0);
}
