// SPDX-License-Identifier: GPL-2.0-only
// Restore a selected packet body's checked native register ABI at compile time.
// Inline the original body into the native register entry. Remaining private
// storage is ordinary compiled code, subject to the normal verifier checks.
#include "../btf_object_layout.h"
#include "packet_layout.h"
#include "opaque_address.h"
#include "../idioms/native_used_fields.h"
#include "native_entry_pointees.h"
#include "native_entry_addresses.h"
#include "unused_native_tail.h"
#include "native_entry_registers.h"
#include "native_entry_abi.h"
#include "private_packet_identity.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IR/ValueHandle.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Transforms/Scalar/SROA.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Passes/PassBuilder.h>
#include <fstream>
#include <llvm/Passes/PassPlugin.h>
#include <llvm/TargetParser/Triple.h>
using namespace llvm;
using component_link::compiled_import::PacketImport;
static bool inlineOwned(CallInst &call,StringRef originalName={}) {
 auto *callee=call.getCalledFunction();SmallVector<Instruction *,8> tagged;
 if(auto *fields=callee->getMetadata("ebpfos.source.write.fields")){
  SmallVector<Metadata *,5> parts={MDString::get(call.getContext(),originalName.empty()?callee->getName():originalName),fields,
      callee->getMetadata("ebpfos.source.write.ranges"),callee->getMetadata("ebpfos.source.write.globals")};
  if(auto *bits=callee->getMetadata("ebpfos.source.write.bitfields"))parts.push_back(bits);
  auto *owner=MDNode::get(call.getContext(),parts);
  for(auto &instruction:instructions(callee))if((isa<StoreInst>(instruction)||isa<AtomicRMWInst>(instruction)||
      isa<AtomicCmpXchgInst>(instruction)||isa<MemIntrinsic>(instruction))&&!instruction.getMetadata("ebpfos.source.write.function")){
   instruction.setMetadata("ebpfos.source.write.function",owner);tagged.push_back(&instruction);
  }
 }
 InlineFunctionInfo info;bool success=InlineFunction(call,info).isSuccess();
 for(auto *instruction:tagged)instruction->setMetadata("ebpfos.source.write.function",nullptr);
 return success;
}

static Type *registerType(ebpfos::ImageTypes &types,unsigned id,LLVMContext &c) {
 if(!id)return Type::getVoidTy(c);
 auto *t=types.image.type(types.image.strip(id));if(!t)return nullptr;
 if(btf_is_ptr(t))return PointerType::get(c,0);
 if(btf_is_int(t)||btf_is_enum(t)||btf_is_enum64(t)){
  if(!t->size||t->size>8)return nullptr;
  return IntegerType::get(c,btf_is_int(t)&&(btf_int_encoding(t)&BTF_INT_BOOL)?1:t->size*8);
 }
 // A padding-free one-field INTEGER record already uses this scalar
 // register in the native x86 ABI, for both arguments and results.
 unsigned bits=ebpfos::component_link::singleScalarRecordBits(types.image.data,id);
 return bits ? IntegerType::get(c,bits) : nullptr;
}
#include "native_packet_import.h"
#include "native_result_registers.h"
static std::string restore(Function &source,ebpfos::ImageTypes &types,json::Object &row) {
 if(component_link::restoreNativeResult2(source,types)) {row["native_result_words"]=2;return "registers_restored";}
 auto *m=source.getParent();auto &c=m->getContext();auto packet=source.getFnAttribute("ebpfos.scalar-tail");
 bool packed=packet.isStringAttribute();
 // An ordinary register entry can have an entirely unobserved suffix too.
 // Its source signature stays retained; dropping the physical words grants
 // no object access and uses the same defined-body proof as packet entries.
 if(!packed && (source.arg_empty() ||
     !llvm::all_of(source.args(),component_link::unusedNativeArgument)))return "already_registers";
 if(m->getDataLayout().getPointerSizeInBits()!=64)return "pointer_storage_size";
 auto ids=types.image.find(BTF_KIND_FUNC,source.getName());
 if(ids.size()!=1)return "native_entry_identity";
 auto *prototype=types.image.type(types.image.type(ids[0])->type);
 if(!prototype||!btf_is_func_proto(prototype))return "native_prototype";
 unsigned count=btf_vlen(prototype);row["native_arguments"]=int(count);
 if((!packed || count>5) && llvm::all_of(source.args(),component_link::unusedNativeArgument)) {
  auto *scope=source.getSubprogram();auto *saved=source.getMetadata("ebpfos.source.value-abi");
  auto *logical=saved && saved->getNumOperands()==1?dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)):nullptr;
  if(scope && logical && logical->getTypeArray().size()==count+1 &&
     registerType(types,prototype->type,c)==source.getReturnType() &&
     ebpfos::objectParameterLayout(types,prototype->type,dyn_cast_or_null<DIType>(logical->getTypeArray()[0])) &&
     ebpfos::component_link::entryNativeRegisterInputs(types.image.data,prototype)) {
   if(component_link::eraseUnusedNativeTail(source)) {
    row["erased_native_arguments"]=int(count);return "registers_restored";
   }
  }
 }
 if(!packed)return "already_registers";
 bool definedSource=component_link::definedNativeBody(source);
 PacketImport plan;if(!component_link::compiled_import::packetLayout(source,count,plan))return "packet_descriptor";
 if(!source.getArg(plan.registers.size())->hasAttribute(Attribute::ReadOnly)||
    !source.getArg(plan.registers.size())->hasAttribute(Attribute::NoCapture))return "mutable_or_captured_packet";
 // Existing compiled callers need their own checked packet-to-register join.
 // Do not silently leave a second old implementation on their call path.
 if(!source.use_empty())return "existing_packed_callers";
 if(source.getCallingConv()!=CallingConv::C&&source.getCallingConv()!=CallingConv::Fast)return "calling_convention";
 if(source.hasFnAttribute(Attribute::AllocSize))return "indexed_function_attribute";
 auto *scope=source.getSubprogram();DISubroutineType *logical=nullptr;
 if(auto *record=source.getMetadata("ebpfos.source.value-abi"))
  if(record->getNumOperands()==1)logical=dyn_cast_or_null<DISubroutineType>(record->getOperand(0));
 if(!scope||!logical||logical->getTypeArray().size()!=count+1)return "source_prototype";
 SmallVector<bool,5> addressWords(count,false);
 if(auto *record=source.getMetadata("ebpfos.scalar-tail.addresses"))
  for(const MDOperand &operand:record->operands()) {
   auto *index=mdconst::dyn_extract_or_null<ConstantInt>(operand.get());
   if(!index || index->getValue().getActiveBits()>32)return "packet_address_descriptor";
   unsigned n=index->getZExtValue();
   auto position=llvm::find(plan.indices,n);
   if(n>=count || addressWords[n] || position==plan.indices.end())return "packet_address_descriptor";
   unsigned slot=position-plan.indices.begin();
   auto *native=types.image.type(types.image.strip(btf_params(prototype)[n].type));
   if(!native || !btf_is_ptr(native) || plan.widths[slot]!=64 || !plan.flags[slot].empty())return "packet_address_descriptor";
   addressWords[n]=true;
  }
 SmallVector<bool,5> opaque(count,false),fieldWords(count,false),transportPrefix(count,false);
 for(unsigned i=0;i<=count;++i)
  if(!ebpfos::objectParameterLayout(types,i?btf_params(prototype)[i-1].type:prototype->type,
      dyn_cast_or_null<DIType>(logical->getTypeArray()[i]))) {
   auto position=i?llvm::find(plan.registers,i-1):plan.registers.end();
   bool unusedAddress=position!=plan.registers.end() &&
       source.getArg(position-plan.registers.begin())->getType()->isIntegerTy(64) &&
       component_link::unusedNativeArgument(*source.getArg(position-plan.registers.begin())) &&
       (ebpfos::component_link::opaqueAddressLayout(types,btf_params(prototype)[i-1].type,
           dyn_cast_or_null<DIType>(logical->getTypeArray()[i])) ||
        ebpfos::component_link::unusedObjectAddressLayout(types,btf_params(prototype)[i-1].type,
           dyn_cast_or_null<DIType>(logical->getTypeArray()[i])));
   // An erased, unobserved register carries no object capability. Use the
   // same nominal address rule as entry-abi; the register-type and argument
   // contract checks below still reject used words and additional tags.
   if(unusedAddress)continue;
   // A retained register can forward an incomplete nominal pointer while
   // other arguments use a private packet. Apply the same closed address
   // transport audit as an ordinary entry, then recheck after inlining.
   if(position!=plan.registers.end() &&
       ebpfos::component_link::nativePointerTransportLayout(types,
         btf_params(prototype)[i-1].type,dyn_cast_or_null<DIType>(logical->getTypeArray()[i]),
         *source.getArg(position-plan.registers.begin()))) {
    transportPrefix[i-1]=true;continue;
   }
   // An existing typed register can keep its pointer representation when
   // only unused storage differs. Require both original pointer descriptions
   // to match nominally; generated byte views and erased words do not qualify.
   // Every actual field use is checked again after packet inlining below.
   if(position!=plan.registers.end() && scope->getType()) {
    unsigned physical=position-plan.registers.begin();
    auto signature=scope->getType()->getTypeArray();
    if(source.getArg(physical)->getType()->isPointerTy() &&
        physical+1<signature.size() &&
        ebpfos::objectParameterLayout(types,btf_params(prototype)[i-1].type,
          dyn_cast_or_null<DIType>(signature[physical+1]),true) &&
        ebpfos::objectParameterLayout(types,btf_params(prototype)[i-1].type,
          dyn_cast_or_null<DIType>(logical->getTypeArray()[i]),true)) {
     fieldWords[i-1]=true;continue;
    }
   }
   // A packed native pointer may retain only scalar field reads. Rebuild it
   // as address bits, then audit every use after packet inlining below. The
   // ordinary verifier still sees an integer, never a new object capability.
   if(i && llvm::is_contained(plan.indices,i-1)) {
    auto id=btf_params(prototype)[i-1].type;
    auto *native=types.image.type(types.image.strip(id));
    if(native && btf_is_ptr(native) && ebpfos::objectParameterLayout(types,id,
        dyn_cast_or_null<DIType>(logical->getTypeArray()[i]),true)) {
     addressWords[i-1]=true;fieldWords[i-1]=true;continue;
    }
   }
   if(i && llvm::is_contained(plan.indices,i-1) &&
      ebpfos::component_link::opaqueAddressLayout(types,btf_params(prototype)[i-1].type,
          dyn_cast_or_null<DIType>(logical->getTypeArray()[i])))opaque[i-1]=true;
   else {row["prototype_layout_index"]=int(i);return "source_prototype_layout";}
  }
 Type *result=registerType(types,prototype->type,c);
 if(result!=source.getReturnType())return "result_register_type";
 SmallVector<Type *,5> arguments;SmallVector<AttributeSet,5> attributes(count);SmallVector<bool,5> erased(plan.registers.size(),false);
 for(unsigned i=0;i<count;++i){auto *t=opaque[i]||addressWords[i]?Type::getInt64Ty(c):registerType(types,btf_params(prototype)[i].type,c);if(!t||t->isVoidTy())return "argument_register_type";arguments.push_back(t);}
 for(unsigned i=0;i<plan.registers.size();++i){
  unsigned index=plan.registers[i];auto &arg=*source.getArg(i);
  if(arg.getType()!=arguments[index]){
   bool unused=llvm::all_of(arg.users(),[](const User *u){return isa<DbgInfoIntrinsic>(u);});
   if(!arguments[index]->isPointerTy()||!arg.getType()->isIntegerTy(64)||!unused)return "register_type";
   // The admitted body erased this unobserved address to a scalar. Keep that
   // physical ABI: reconstructing a pointer invents a pointee capability (and
   // an opaque void input cannot be checked by the live global-call loader).
   // Its register position and saved logical source signature stay intact.
   arguments[index]=arg.getType();
   erased[i]=true;
  }
  auto attrs=source.getAttributes().getParamAttrs(i);
  for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,Attribute::Preallocated,
      Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
   if(attrs.hasAttribute(kind))return "special_argument_abi";
  attributes[index]=attrs;
 }
 for(unsigned i=0;i<plan.indices.size();++i){
  auto *type=arguments[plan.indices[i]];
  if(opaque[plan.indices[i]] && (plan.widths[i]!=64 || !plan.flags[i].empty()))return "packet_native_type";
  if(type->isPointerTy()?(plan.widths[i]!=64||!plan.flags[i].empty()):!type->isIntegerTy(plan.widths[i]))return "packet_native_type";
  AttrBuilder abi(c);
  if(addressWords[plan.indices[i]])abi.addAttribute("ebpfos.address.word");
  for(auto pair:{std::make_pair('s',Attribute::SExt),std::make_pair('z',Attribute::ZExt),std::make_pair('r',Attribute::InReg)})
   if(plan.flags[i].find(pair.first)!=std::string::npos)abi.addAttribute(pair.second);
  attributes[plan.indices[i]]=AttributeSet::get(c,abi);
 }
 // Preserve checked declaration contracts when the physical register order
 // changes. A native logical prototype does not replace the compiled caller
 // obligations already checked against this body.
 auto physicalTypes=scope->getType()->getTypeArray();
 if(physicalTypes.size()!=source.arg_size()+1)return "physical_source_prototype";
 SmallVector<DILocalVariable *,5> parametersBefore(source.arg_size(),nullptr);
 bool consistent=true;
 auto observe=[&](DILocalVariable *variable) {
  if(variable->getScope()!=scope || !variable->getArg() || variable->getArg()>source.arg_size())return;
  unsigned index=variable->getArg()-1;
  auto *&old=parametersBefore[index];
  consistent &= variable->getType()==physicalTypes[index+1];
  if(old)consistent &= old->getAnnotations().get()==variable->getAnnotations().get();
  else old=variable;
 };
 for(auto *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))observe(variable);
 for(auto &instruction:instructions(source)) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))observe(value->getVariable());
  for(DPValue &value:instruction.getDbgValueRange())observe(value.getVariable());
 }
 if(!consistent)return "ambiguous_argument_contract";
 SmallVector<SmallVector<Metadata *,4>,5> parameterTags(count);
 for(unsigned physical=0;physical<plan.registers.size();++physical) {
  unsigned logicalIndex=plan.registers[physical];
  auto *variable=parametersBefore[physical];
  if(!variable)continue;
  if(erased[physical] && !variable->getAnnotations().empty())return "erased_argument_contract";
  if(!variable->getAnnotations().empty())for(Metadata *annotation:variable->getAnnotations()->operands()) {
   auto *pair=dyn_cast<MDTuple>(annotation);
   auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
   auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
   StringRef text=value?value->getString():StringRef();
   if(kind && kind->getString()=="btf_decl_tag" && text.consume_front("arg:sz:")) {
    unsigned oldIndex;
    if(text.getAsInteger(10,oldIndex) || oldIndex>=plan.registers.size())return "packet_size_contract";
    annotation=MDTuple::get(c,{kind,MDString::get(c,"arg:sz:"+std::to_string(plan.registers[oldIndex]))});
   }
   parameterTags[logicalIndex].push_back(annotation);
  }
 }
 std::string name=source.getName().str();source.setName(name+".packed");source.setLinkage(GlobalValue::InternalLinkage);source.setVisibility(GlobalValue::DefaultVisibility);
 auto *entry=Function::Create(FunctionType::get(result,arguments,false),GlobalValue::ExternalLinkage,name,m);
 entry->setCallingConv(CallingConv::C);entry->setSection(source.getSection());
 entry->setAttributes(AttributeList::get(c,source.getAttributes().getFnAttrs().removeAttribute(c,"ebpfos.scalar-tail"),source.getAttributes().getRetAttrs(),attributes));
 SmallVector<std::pair<unsigned,MDNode *>,8> metadata;source.getAllMetadata(metadata);
 for(auto [kind,node]:metadata)if(kind!=LLVMContext::MD_dbg)entry->setMetadata(kind,node);
 DIBuilder debug(*m,true);
 SmallVector<Metadata *,6> publicTypes;
 for(auto *type:logical->getTypeArray())publicTypes.push_back(type);
 // Keep a record result's already scalarized description; the saved logical
 // ABI separately retains its native record layout for the entry audit.
 if(ebpfos::component_link::singleScalarRecordBits(types.image.data,prototype->type))
  publicTypes[0]=physicalTypes[0];
 for(unsigned physical=0;physical<plan.registers.size();++physical)
  publicTypes[plan.registers[physical]+1]=physicalTypes[physical+1];
 for(unsigned i=0;i<count;++i) {
  unsigned bits=ebpfos::component_link::singleScalarRecordBits(types.image.data,btf_params(prototype)[i].type);
  if(opaque[i] || addressWords[i] || bits)
   publicTypes[i+1]=debug.createBasicType(addressWords[i]?"__ebpfos_address_bits":opaque[i]?"unsigned long":"unsigned register",opaque[i]||addressWords[i]?64:bits,dwarf::DW_ATE_unsigned);
 }
 // The physical word has no pointee capability. Keep the original pointer
 // signature separately in source.value-abi for the native logical audit.
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray(publicTypes),logical->getFlags(),0);
 auto *publicScope=debug.createFunction(scope->getScope(),name,name,scope->getFile(),scope->getLine(),signature,
    scope->getScopeLine(),scope->getFlags(),scope->getSPFlags()&~DISubprogram::SPFlagLocalToUnit,
    scope->getTemplateParams(),scope->getDeclaration(),scope->getThrownTypes(),scope->getAnnotations());
 publicScope->replaceUnit(scope->getUnit());entry->setSubprogram(publicScope);
 entry->setMetadata("ebpfos.source.transport-abi",MDNode::get(c,signature));
 IRBuilder<> ir(BasicBlock::Create(c,"entry",entry));ir.SetCurrentDebugLocation(DILocation::get(c,scope->getLine(),0,publicScope));
 SmallVector<Metadata *,5> parameters;
 for(auto &arg:entry->args()){
  unsigned i=arg.getArgNo();arg.setName("native"+std::to_string(i));
  StringRef parameterName=btf__name_by_offset(types.image.data,btf_params(prototype)[i].name_off);
  if(parameterName.empty())parameterName=arg.getName();
  auto *variable=debug.createParameterVariable(publicScope,parameterName,i+1,scope->getFile(),scope->getLine(),
      cast<DIType>(publicTypes[i+1]),true,DINode::FlagZero,debug.getOrCreateArray(parameterTags[i]));
  parameters.push_back(variable);debug.insertDbgValueIntrinsic(&arg,variable,debug.createExpression(),ir.getCurrentDebugLocation(),ir.GetInsertBlock());
 }
 publicScope->replaceRetainedNodes(debug.getOrCreateArray(parameters));
 auto *storage=ArrayType::get(ir.getInt64Ty(),plan.indices.size());auto *frame=ir.CreateAlloca(storage,nullptr,"compiler.packet");frame->setAlignment(Align(8));
 for(unsigned i=0;i<plan.indices.size();++i){
  Value *value=entry->getArg(plan.indices[i]);
  if(value->getType()->isIntegerTy()&&!value->getType()->isIntegerTy(64))
   value=plan.flags[i].find('s')!=std::string::npos?ir.CreateSExt(value,ir.getInt64Ty()):ir.CreateZExt(value,ir.getInt64Ty());
  // Pointers are stored as pointers. SROA and ordinary SSA folding eliminate
  // this compiler-private transport before verification/code generation.
  ir.CreateStore(value,ir.CreateConstInBoundsGEP2_32(storage,frame,0,i))->setAlignment(Align(8));
 }
 SmallVector<Value *,5> values;for(unsigned i=0;i<plan.registers.size();++i)values.push_back(entry->getArg(plan.registers[i]));values.push_back(frame);
 auto *call=ir.CreateCall(&source,values);call->setCallingConv(source.getCallingConv());call->setAttributes(source.getAttributes());
 if(result->isVoidTy())ir.CreateRetVoid();else ir.CreateRet(call);
 debug.finalize();
 if(!inlineOwned(*call,name))return "entry_inline_failed";
 if(!source.use_empty())return "entry_inline_retained_callers";source.eraseFromParent();
 // Inline only defined callees that consume this compiler-private packet.
 // Their original checks/effects are copied by LLVM, not replaced by a name
 // heuristic. Calls on actual kernel objects retain their checked boundary.
 SmallPtrSet<Function *,16> expanded;
 unsigned packetIdentities=0;
 while(true){
  packetIdentities+=component_link::foldPrivatePacketIdentities(*entry,*frame);
  SmallVector<CallInst *,8> calls;SmallPtrSet<Function *,8> round;
  for(auto &instruction:instructions(entry))if(auto *site=dyn_cast<CallInst>(&instruction)){
   auto *callee=site->getCalledFunction();if(!callee||callee->isDeclaration()||callee==entry||expanded.contains(callee))continue;
   if(llvm::any_of(site->args(),[&](const Use &arg){return arg->getType()->isPointerTy()&&getUnderlyingObject(arg.get())==frame;})){calls.push_back(site);round.insert(callee);}
  }
  if(calls.empty())break;
  for(auto *callee:round)definedSource&=component_link::definedNativeBody(*callee);
  for(auto *site:calls)if(!inlineOwned(*site))return "packet_reader_inline_failed";
  for(auto *callee:round)expanded.insert(callee);
 }
 row["private_packet_readers_inlined"]=int(expanded.size());
 row["private_packet_identities_folded"]=int(packetIdentities);
 LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager cgs;ModuleAnalysisManager modules;
 PassBuilder passes;passes.registerModuleAnalyses(modules);passes.registerCGSCCAnalyses(cgs);passes.registerFunctionAnalyses(functions);passes.registerLoopAnalyses(loops);passes.crossRegisterProxies(loops,functions,cgs,modules);
 WeakVH retainedFrame(frame);std::string frameName=frame->getName().str();
 FunctionPassManager optimize;
 optimize.addPass(InstCombinePass());optimize.addPass(SimplifyCFGPass());
 optimize.addPass(SROAPass(SROAOptions::ModifyCFG));optimize.addPass(InstCombinePass());
 optimize.addPass(SimplifyCFGPass());optimize.run(*entry,functions);
 unsigned opaqueCount=0;
 for(unsigned i=0;i<count;++i)if(opaque[i]) {
  if(!ebpfos::component_link::addressIdentityOnly(*entry->getArg(i)))return "opaque_address_access";
  ++opaqueCount;
 }
 row["opaque_identity_formals"]=int(opaqueCount);
 unsigned fieldCount=0;
 for(unsigned i=0;i<count;++i)if(fieldWords[i]) {
  // Packet inlining can leave a nominally checked address wholly unused.
  // Such a word needs no pointee extent or field layout; it still carries
  // no pointer capability. Every observed word keeps its complete use audit.
  if(!component_link::unusedNativeArgument(*entry->getArg(i)) &&
      !ebpfos::nativeUsedFieldLayout(types,btf_params(prototype)[i].type,
      dyn_cast_or_null<DIType>(logical->getTypeArray()[i+1]),*entry->getArg(i),true,true))
   return "address_field_layout";
  ++fieldCount;
 }
 row["address_field_layout_formals"]=int(fieldCount);
 unsigned transports=0;
 for(unsigned i=0;i<count;++i)if(transportPrefix[i]) {
  if(!ebpfos::component_link::nativePointerTransportLayout(types,btf_params(prototype)[i].type,
      dyn_cast_or_null<DIType>(logical->getTypeArray()[i+1]),*entry->getArg(i)))
   return "pointer_transport_access";
  ++transports;
 }
 if(transports)row["pointer_transport_formals"]=int(transports);
 unsigned slots=0;
 for(auto &instruction:instructions(entry))if(isa<AllocaInst>(instruction)&&instruction.getName().starts_with(frameName))++slots;
 // Synchronous callbacks or opaque readonly consumers can keep the private
 // packet live after inlining. That does not change the public register ABI.
 // Keep its typed stores and original consumers intact; stock admission must
 // still establish their bounds, pointer representation and lifetime.
 row["packet_fields"]=int(plan.indices.size());row["packet_eliminated"]=!retainedFrame&&!slots;
 row["packet_allocas_remaining"]=int(slots);
 if(count>5) {
  // Cleanup can remove unreachable poison introduced by inlining the checked
  // reader. It cannot justify dropping inputs from an undefined source body.
  if(!definedSource)return "native_register_limit";
  auto *trimmed=component_link::eraseUnusedNativeTail(*entry);
  if(!trimmed && component_link::captureNativeSixthScalar(*entry,types,prototype)) {
   trimmed=component_link::eraseUnusedNativeTail(*entry);
   if(trimmed)row["captured_native_scalar_arguments"]=1;
  }
  if(!trimmed)return "native_register_limit";
  row["erased_native_arguments"]=int(count-trimmed->arg_size());
 }
 return "registers_restored";
}
int main(int argc,char **argv){
 if(argc!=6){errs()<<"usage: register-entry INPUT.bc IMAGE MEMBERS OUTPUT.bc REPORT.json\n";return 2;}
 LLVMContext c;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,c);if(!module){diagnostic.print(argv[0],errs());return 3;}
 const DataLayout layout=module->getDataLayout();
 ebpfos::ImageTypes types(argv[2],layout);if(!types.image.data)return 4;
 std::ifstream input(argv[3]);std::string name;json::Array rows;bool failed=false;
 while(std::getline(input,name)){
  if(name.empty())continue;json::Object row{{"function",name}};
  auto trial=CloneModule(*module);auto *function=trial->getFunction(name);
  std::string status=function&&!function->isDeclaration()?restore(*function,types,row):"missing_source";
  // Refusals can follow inlining and ordinary SSA cleanup. Publish only a
  // successful draft; a refused function keeps its original body and ABI.
  function=trial->getFunction(name);
  unsigned pointees=function && (status=="registers_restored" || status=="already_registers") ?
      component_link::restoreNativePointees(*function,types):0;
  row["native_pointees_restored"]=int(pointees);
  unsigned addresses=function && (status=="registers_restored" || status=="already_registers") ?
      component_link::lowerNativeProbeAddresses(*function,types):0;
  row["native_probe_address_words"]=int(addresses);
  if(status=="registers_restored" || pointees || addresses)module=std::move(trial);
  failed|=status=="entry_inline_failed"||status=="entry_inline_retained_callers"||status=="packet_reader_inline_failed";
  row["status"]=status;rows.push_back(std::move(row));
 }
 if(!input.eof()||rows.empty())return 5;
 restoreNativePacketImports(*module,types,rows);
 if(verifyModule(*module,&errs()))return 5;
 std::error_code error;{raw_fd_ostream report(argv[5],error,sys::fs::OF_None);if(error)return 6;report<<json::Value(std::move(rows))<<'\n';}
 if(failed)return 7;raw_fd_ostream output(argv[4],error,sys::fs::OF_None);if(error)return 6;WriteBitcodeToFile(*module,output);return 0;
}

namespace {
struct NativeRegisterArguments : PassInfoMixin<NativeRegisterArguments> {
 PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
  if(!Triple(module.getTargetTriple()).isBPF())return PreservedAnalyses::all();
  const char *image=std::getenv("EBPFOS_TYPE_BTF");
  if(!image)report_fatal_error("native register arguments require matching-image BTF");
  ebpfos::ImageTypes types(image,module.getDataLayout());
  SmallVector<std::string,16> names;
  for(Function &function:module)if(!function.isDeclaration() && function.use_empty() &&
      (function.hasFnAttribute("ebpfos.scalar-tail") ||
       function.hasFnAttribute("ebpfos.integer.result"))) {
   auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
   if(ids.size()==1) {
    auto *prototype=types.image.type(types.image.type(ids[0])->type);
    if(prototype && btf_is_func_proto(prototype))
     names.push_back(function.getName().str());
   }
  }
  json::Array report;unsigned restored=0;
  for(auto &name:names) {
   json::Object row{{"function",name}};
   // The CLI's atomic refusal also applies in the pass: probe a private
   // module before touching the published IR. The deterministic successful
   // rewrite then runs on the original, retaining its module-level metadata.
   auto trial=CloneModule(module);json::Object probe;
   auto status=restore(*trial->getFunction(name),types,probe);
   if(status=="registers_restored") {
    status=restore(*module.getFunction(name),types,row);
    if(status!="registers_restored")report_fatal_error("native register restoration diverged from its checked draft");
    auto *entry=module.getFunction(name);
    row["native_pointees_restored"]=int(component_link::restoreNativePointees(*entry,types));
    row["native_probe_address_words"]=int(component_link::lowerNativeProbeAddresses(*entry,types));
    ++restored;
   }
   row["status"]=status;report.push_back(std::move(row));
  }
  if(verifyModule(module,&errs()))report_fatal_error("invalid native register arguments");
  outs()<<json::Value(json::Object{{"native_register_arguments",restored},{"functions",std::move(report)}})<<'\n';
  return restored?PreservedAnalyses::none():PreservedAnalyses::all();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
 return {LLVM_PLUGIN_API_VERSION,"native-register-arguments",LLVM_VERSION_STRING,
  [](PassBuilder &builder) {
   builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
    if(name!="ebpfos-native-register-arguments")return false;
    passes.addPass(NativeRegisterArguments());return true;
   });
  }};
}
