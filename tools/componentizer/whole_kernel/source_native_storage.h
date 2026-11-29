// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_sequence_inputs.h"
#include "../component_link/private_subprograms.h"
#include "../native_import_names.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Operator.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <map>
#include <set>
#include <functional>
#include <vector>

namespace ebpfos {
// A declaration carries the logical binding to the machine CALL. Machine
// selection resolves it to the Source target, without exporting another
// program when that target already has its own component entry section.
inline unsigned lowerSourceStaticCalls(llvm::Module &module) {
 using namespace llvm;
 SmallVector<Function *,16> declarations;
 for(Function &function:module)
  if(function.isDeclaration() && nativeImportTarget(function).starts_with("__SCT__"))declarations.push_back(&function);
 unsigned changed=0;
 for(Function *function:declarations) {
  StringRef logical=nativeImportTarget(*function);
  auto *key=module.getGlobalVariable(("__SCK__"+logical.drop_front(7)).str(),true);
  if(!key || !key->hasInitializer() || !key->getMetadata("ebpfos.version.storage"))continue;
  Constant *initial=key->getInitializer()->getAggregateElement(0u);
  auto *target=initial?dyn_cast<Function>(initial->stripPointerCastsAndAliases()):nullptr;
  if(!target || target->isDeclaration())continue;
  // Linux passes the trampoline only as an update token. Direct sites use
  // the key, and the existing native update accepts a NULL trampoline.
  for(Function &owner:module)for(Instruction &instruction:instructions(owner))
   if(auto *call=dyn_cast<CallBase>(&instruction);call && call->arg_size()>=3)
    if(auto *callee=call->getCalledFunction();callee && nativeImportTarget(*callee)=="__static_call_update" &&
       getUnderlyingObject(call->getArgOperand(0))==key && call->getArgOperand(1)->stripPointerCasts()==function)
      call->setArgOperand(1,ConstantPointerNull::get(cast<PointerType>(call->getArgOperand(1)->getType())));
  for(GlobalVariable &global:module.globals()) {
   auto *record=global.hasInitializer()?dyn_cast<ConstantStruct>(global.getInitializer()):nullptr;
   auto *type=record?record->getType():nullptr;
   if(!type || !type->hasName() || !type->getName().starts_with("struct.tracepoint") ||
      record->getNumOperands()<4 || record->getOperand(2)->stripPointerCasts()!=key ||
      record->getOperand(3)->stripPointerCasts()!=function)continue;
   SmallVector<Constant *,8> fields;
   for(unsigned i=0;i<record->getNumOperands();++i)fields.push_back(cast<Constant>(record->getOperand(i)));
   fields[3]=ConstantPointerNull::get(cast<PointerType>(fields[3]->getType()));
   global.setInitializer(ConstantStruct::get(type,fields));
  }
  SmallVector<CallBase *,16> calls;
  for(User *user:function->users())if(auto *call=dyn_cast<CallBase>(user);call && call->getCalledOperand()==function)calls.push_back(call);
  if(calls.empty())continue;
  auto *binding=Function::Create(function->getFunctionType(),GlobalValue::ExternalLinkage,
   function->getName()+".bound",module);
  binding->setCallingConv(function->getCallingConv());
  // This runs immediately before code generation, after IR optimization.
  // Machine selection retains the real target symbol; no additional used
  // global is needed to preserve its already compiled body.
  auto *table=module.getOrInsertNamedMetadata("ebpfos.source.static.calls");
  table->addOperand(MDNode::get(module.getContext(),{
   MDString::get(module.getContext(),binding->getName()),MDString::get(module.getContext(),key->getName()),
   MDString::get(module.getContext(),target->getName())}));
  key->setMetadata("ebpfos.static-call.storage",MDNode::get(module.getContext(),{}));
  for(CallBase *call:calls){call->setCalledOperand(binding);++changed;}
  // Other address uses keep their original declaration and normal linkage
  // handling; an unknown use is never silently replaced by the initial body.
  if(function->use_empty())function->eraseFromParent();
 }
 return changed;
}

// Source allocations named by native statements need an actual native data
// address, shared by every load root. Ordinary BPF map storage cannot supply
// a native ELF relocation or a relative32 static-call key/site pair.
inline unsigned emitSourceNativeStorage(llvm::Module &module) {
 using namespace llvm;
 std::set<GlobalVariable *> selected;
 auto source=[](GlobalVariable *global) {
  return global && global->hasInitializer() && global->getSection()!=".ksyms" &&
    !global->getName().starts_with("llvm.") &&
    (global->getMetadata("ebpfos.version.storage") || permitsConstantPoolCopy(*global));
 };
 SmallVector<GlobalVariable *,16> pending;
  for (GlobalVariable &global:module.globals())
    if (source(&global) && global.getMetadata("ebpfos.version.storage") &&
        !global.isConstant() && selected.insert(&global).second)
      pending.push_back(&global);
 for(GlobalVariable &global:module.globals())
  if(source(&global) && global.getMetadata("ebpfos.static-call.storage") && selected.insert(&global).second)pending.push_back(&global);
 for(Function &function:module)for(Instruction &instruction:instructions(function)) {
  auto *call=dyn_cast<CallBase>(&instruction);
  auto *assembly=call?dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
  if(!assembly || !call->hasFnAttr("bpf.native-asm"))continue;
  for(Value *argument:call->args()) {
   auto *global=dyn_cast<GlobalVariable>(getUnderlyingObject(argument));
   if(source(global) && !global->isConstant() && selected.insert(global).second)pending.push_back(global);
  }
 }
 // Pointer initializers retain their allocation graph, including names and
 // other Source records. Native imports keep their original live allocation.
 for(unsigned i=0;i<pending.size();++i) {
  SmallVector<Constant *,16> values{pending[i]->getInitializer()};
  SmallPtrSet<Constant *,16> seen;
  while(!values.empty()) {
   Constant *value=values.pop_back_val();if(!seen.insert(value).second)continue;
   if(auto *global=dyn_cast<GlobalVariable>(value)) {
    if(source(global) && selected.insert(global).second)pending.push_back(global);
    continue;
   }
   if(isa<Function>(value))continue;
   for(Value *operand:value->operands())if(auto *constant=dyn_cast<Constant>(operand))values.push_back(constant);
  }
 }
 if(selected.empty())return 0;
 // Module order supplies stable, collision-free indices without an identity
 // digest or a private allocation per caller.
 SmallVector<GlobalVariable *,16> globals;
 for(GlobalVariable &global:module.globals())if(selected.count(&global))globals.push_back(&global);
 auto &context=module.getContext();const DataLayout &layout=module.getDataLayout();
 auto quoted=[](StringRef name) {
  std::string out="\"";
  for(char c:name){if(c=='\\' || c=='\"')out+='\\';out+=c;}
  return out+'\"';
 };
 std::string definitions,initializers;
 auto field=[&](StringRef text){initializers+=text.str();initializers+='\0';};
 auto *addressType=ArrayType::get(Type::getInt64Ty(context),globals.size());
 auto *addresses=new GlobalVariable(module,addressType,false,GlobalValue::InternalLinkage,
  ConstantAggregateZero::get(addressType),"__source_native_addresses");
 addresses->setSection(".data.native_addrs");addresses->setAlignment(Align(8));
 auto *signature=FunctionType::get(Type::getInt32Ty(context),{PointerType::getUnqual(context)},false);
 auto *helper=Function::Create(signature,GlobalValue::ExternalLinkage,"__source_native_init",module);
 helper->setSection("syscall");helper->addFnAttr("ebpfos.asm.native-entry");
 IRBuilder<> builder(BasicBlock::Create(context,"entry",helper));
 std::string exports=helper->getName().str()+'\0';
 for(GlobalVariable *global:globals) {
  const std::string name=global->getName().str();
  exports+=name;exports+='\0';
  uint64_t amount=layout.getTypeAllocSize(global->getValueType()).getFixedValue();
  std::vector<uint8_t> bytes(amount,0);
  std::string relocations;
  std::function<void(Constant *,uint64_t,bool)> encode;
  encode=[&](Constant *value,uint64_t offset,bool staticCallFunction) {
   Type *type=value->getType();
   if(isa<UndefValue>(value) || isa<PoisonValue>(value) || value->isNullValue())return;
   if(type->isPointerTy()) {
    APInt displacement(64,0);Value *base=value->stripAndAccumulateConstantOffsets(layout,displacement,true);
    base=base->stripPointerCastsAndAliases();
    if(auto *target=dyn_cast<GlobalValue>(base)) {
     if(selected.count(dyn_cast<GlobalVariable>(target)) ||
        (isa<Function>(target) && !cast<Function>(target)->isDeclaration())) {
      field(name);field(std::to_string(offset));field(target->getName());
      field(std::to_string(displacement.getSExtValue()));field(staticCallFunction?"static_call":"pointer");
     } else {
      relocations+=".reloc "+quoted(name)+"+"+std::to_string(offset)+",R_X86_64_64,"+
       quoted(nativeImportTarget(*target))+"+"+std::to_string(displacement.getSExtValue())+"\n";
     }
     return;
    }
    if(auto *expression=dyn_cast<ConstantExpr>(value);expression && expression->getOpcode()==Instruction::IntToPtr)
     if(auto *integer=dyn_cast<ConstantInt>(expression->getOperand(0))) {
      uint64_t bits=integer->getZExtValue();
      for(unsigned i=0;i<8;++i)bytes[offset+i]=bits>>(8*i);
      return;
     }
    report_fatal_error("Source native storage: cannot emit pointer initializer");
   }
   if(auto *record=dyn_cast<StructType>(type)) {
    const StructLayout *positions=layout.getStructLayout(record);
    for(unsigned i=0;i<record->getNumElements();++i)
     encode(value->getAggregateElement(i),offset+positions->getElementOffset(i),
      record->hasName() && (record->getName()=="struct.static_call_key" ||
       record->getName().starts_with("struct.static_call_key.")) && i==0);
    return;
   }
   if(auto *array=dyn_cast<ArrayType>(type)) {
    uint64_t stride=layout.getTypeAllocSize(array->getElementType()).getFixedValue();
    for(unsigned i=0;i<array->getNumElements();++i)encode(value->getAggregateElement(i),offset+i*stride,false);
    return;
   }
   if(auto *floating=dyn_cast<ConstantFP>(value)) {
    APInt bits=floating->getValueAPF().bitcastToAPInt();
    for(unsigned i=0;i<bits.getBitWidth()/8;++i)bytes[offset+i]=bits.extractBitsAsZExtValue(8,8*i);
    return;
   }
   uint64_t size=layout.getTypeStoreSize(type).getFixedValue();
   for(uint64_t i=0;i<size;++i) {
    uint8_t byte;
    if(!constantIntegerByte(value,i,layout,byte))report_fatal_error("Source native storage: cannot emit scalar initializer");
    bytes[offset+i]=byte;
   }
  };
  encode(global->getInitializer(),0,false);
  std::string section=global->hasSection()?global->getSection().str():
   (global->isConstant()?".rodata.source_native":".data.source_native");
  definitions+=".pushsection "+quoted(section)+",\""+(global->isConstant()?"a":"aw")+"\",@progbits\n.balign "+
   std::to_string(global->getAlign().valueOrOne().value())+"\n.global "+quoted(name)+"\n.type "+quoted(name)+
   ",@object\n"+quoted(name)+":\n";
  for(uint64_t i=0;i<bytes.size();++i) {
   definitions+=(i%16?",":".byte ")+std::to_string(bytes[i]);
   if(i%16==15 || i+1==bytes.size())definitions+='\n';
  }
  definitions+=".size "+quoted(name)+","+std::to_string(amount)+"\n"+relocations+".popsection\n";
 }
 for(unsigned i=0;i<globals.size();++i) {
  std::string body=(i?"":definitions)+"leaq "+quoted(globals[i]->getName())+"(%rip),$0";
  auto *operation=InlineAsm::get(FunctionType::get(PointerType::getUnqual(context),false),body,"=r,~{memory}",true);
  auto *address=builder.CreateCall(operation);address->addFnAttr(Attribute::get(context,"bpf.native-asm"));
  builder.CreateStore(builder.CreatePtrToInt(address,builder.getInt64Ty()),
   builder.CreateConstInBoundsGEP2_32(addressType,addresses,0,i));
 }
 builder.CreateRet(builder.getInt32(0));
 component_link::describePrivateSubprogram(*helper);
 helper->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{helper->getSubprogram()->getType()}));
 auto metadata=[&](StringRef section,StringRef contents) {
  auto *data=ConstantDataArray::getString(context,contents,false);
  auto *global=new GlobalVariable(module,data->getType(),true,GlobalValue::InternalLinkage,data,"__source_native_metadata");
  global->setSection(section);appendToCompilerUsed(module,{global});
 };
 metadata(".BPF.native_exports",exports);
 if(!initializers.empty())metadata(".BPF.native_initializers",initializers);
 // Expose ordinary address uses through the same native symbol, while
 // preserving symbolic immediates in original native assembly. Data fields
 // retain their ordinary ELF relocation and are filled by the cold loader.
 auto symbolic=[](CallBase *call,unsigned operand) {
  auto *assembly=call?dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
  if(!assembly || operand>=call->arg_size())return false;
  unsigned argument=0;
  for(auto &constraint:assembly->ParseConstraints())if(constraint.hasArg()) {
   if(argument++!=operand)continue;
   return !constraint.isIndirect && llvm::any_of(constraint.Codes,[](StringRef code) {
    return code=="i" || code=="n" || code=="s";
   });
  }
  return false;
 };
 std::function<Value *(Value *,Instruction *)> address;
 address=[&](Value *value,Instruction *where)->Value * {
  if(auto *global=dyn_cast<GlobalVariable>(value);selected.count(global)) {
   IRBuilder<> at(where);
   auto *operation=InlineAsm::get(FunctionType::get(global->getType(),false),
    "leaq "+quoted(global->getName())+"(%rip),$0","=r",false);
   auto *result=at.CreateCall(operation);result->addFnAttr(Attribute::get(context,"bpf.native-asm"));
   return result;
  }
  auto *expression=dyn_cast<ConstantExpr>(value);if(!expression)return value;
  SmallVector<Constant *,8> values{expression};SmallPtrSet<Constant *,8> seen;bool needed=false;
  while(!values.empty()) {
   Constant *next=values.pop_back_val();if(!seen.insert(next).second)continue;
   if(auto *global=dyn_cast<GlobalVariable>(next)) {needed|=selected.count(global);continue;}
   for(Value *operand:next->operands())if(auto *constant=dyn_cast<Constant>(operand))values.push_back(constant);
  }
  if(!needed)return value;
  Instruction *result=expression->getAsInstruction();result->insertBefore(where);
  result->setDebugLoc(where->getDebugLoc());
  for(Use &use:result->operands())use.set(address(use.get(),result));
  return result;
 };
 for(Function &function:module)for(Instruction &instruction:make_early_inc_range(instructions(function))) {
  if(&function==helper)continue;
  auto *call=dyn_cast<CallBase>(&instruction);
  for(Use &use:instruction.operands()) {
   if(symbolic(call,use.getOperandNo()))continue;
   Instruction *where=&instruction;
   if(auto *phi=dyn_cast<PHINode>(&instruction))where=phi->getIncomingBlock(use.getOperandNo())->getTerminator();
   use.set(address(use.get(),where));
  }
 }
 for(GlobalVariable *global:globals) {
  global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);
  // The native allocation exports this symbol. A retained hidden visibility
  // would require dso_local on the now-external declaration in BPF IR.
  global->setVisibility(GlobalValue::DefaultVisibility);
  global->setSection("");global->setDSOLocal(false);global->setMetadata(LLVMContext::MD_dbg,nullptr);
 }
 return globals.size();
}
} // namespace ebpfos
