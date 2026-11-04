// SPDX-License-Identifier: GPL-2.0-only
// Audit the native register ABI of a linked library without changing it.
// An erased scalar formal can receive a pointer-sized word without a cast,
// memory capability or executable adapter. Packet arguments remain distinct.
#include "../../../../tools/componentizer/btf/btf_object_layout.h"
#include "../../../../tools/componentizer/native_set/native_value_abi.h"
#include "../../../../tools/componentizer/idioms/percpu_symbol_types.h"
#include "../../../../tools/componentizer/component_link/opaque_address.h"
#include "../../../../tools/componentizer/component_link/native_pointer_transport.h"
#include "../../../../tools/componentizer/idioms/native_used_fields.h"
#include "../../../../tools/componentizer/component_link/native_scalar_record_registers.h"
#include "../../../../tools/componentizer/component_link/native_register_prefix.h"
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <fstream>
using namespace llvm;
namespace {
bool unused(const Argument &argument) {
 for (const User *user:argument.users()) if (!isa<DbgInfoIntrinsic>(user)) return false;
 return true;
}
struct Plan {Function *before;unsigned native=0;};
}
int main(int argc,char **argv) {
 if(argc!=5){errs()<<"usage: entry-abi LIBRARY.bc IMAGE_BTF MEMBERS REPORT.json\n";return 2;}
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 ebpfos::ImageTypes types(argv[2],module->getDataLayout());if(!types.image.data)return 4;
 std::ifstream entries(argv[3]);std::vector<Plan> plans;json::Array rows;std::set<std::string> names;bool refused=false;
 std::string name;
 while(std::getline(entries,name)) {
  if(name.empty())continue;
  json::Object row{{"function",name},{"status","compatible"}};std::string reason;
  Plan plan;plan.before=module->getFunction(name);auto candidates=types.image.find(BTF_KIND_FUNC,name);
  if(!names.insert(name).second)reason="duplicate_member";
  if(!plan.before || plan.before->isDeclaration() || candidates.size()!=1)reason="missing_source_or_native_entry";
  if(reason.empty()) {
   auto &source=*plan.before;
   bool pure=source.doesNotAccessMemory();
   for(auto &instruction:instructions(source)){
    if(isa<DbgInfoIntrinsic>(instruction))continue;
    if(instruction.mayHaveSideEffects())pure=false;
    if(auto *call=dyn_cast<CallBase>(&instruction)){
    if(call->isInlineAsm() || !call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic() || call->mayHaveSideEffects())pure=false;
    }
   }
   row["pure"]=pure;
   plan.native=candidates[0];auto *prototype=types.image.type(types.image.type(plan.native)->type);
   auto *debug=source.getSubprogram();DISubroutineType *logical=nullptr;
   if(auto *saved=source.getMetadata("ebpfos.source.value-abi"))
    if(saved->getNumOperands()==1)logical=dyn_cast<DISubroutineType>(saved->getOperand(0));
   if(!logical && debug)logical=debug->getType();
   unsigned count=prototype && btf_is_func_proto(prototype)?btf_vlen(prototype):0;
   row["native_arguments"]=int(count);row["compiled_arguments"]=int(source.arg_size());row["native_btf_id"]=int(plan.native);
   if(!prototype || !btf_is_func_proto(prototype) || !debug || !logical || logical->getTypeArray().size()<count+1)
    reason="missing_source_prototype";
   else if(component_link::nativeScalarRecordRegisters(source,types,plan.native)) {
    row["scalar_record_registers"]=int(source.arg_size());
   }
   else if([&] {
    if(!ebpfos::native_set::nativeValueABI(source,types.image.data,prototype,
        [&](Type *type,unsigned id){return x86_effects::matches(types,type,id);},
        [&](Type *type,unsigned id){return x86_effects::matchesStorage(types,type,id);}))return false;
    auto descriptions=logical->getTypeArray();
    for(unsigned i=0;i<=count;++i)
     if(!ebpfos::objectParameterLayout(types,i?btf_params(prototype)[i-1].type:prototype->type,
         dyn_cast_or_null<DIType>(descriptions[i])))return false;
    return true;
   }()) {
    row["native_value_abi"]=true;
   }
   else if(source.isVarArg() || source.arg_size()>5 ||
       (count>source.arg_size() && !ebpfos::component_link::entryNativeRegisterInputs(types.image.data,prototype)))
    reason="needs_register_abi_lowering";
   else {
    auto descriptions=logical->getTypeArray();
    if(!ebpfos::objectParameterLayout(types,prototype->type,dyn_cast_or_null<DIType>(descriptions[0])))
     reason="logical_result_layout";
    auto *nativeResult=prototype->type?types.image.type(types.image.strip(prototype->type)):nullptr;
    auto *physicalResult=source.getReturnType();
    bool result2=source.hasFnAttribute("ebpfos.native-result2") &&
       ebpfos::component_link::nativeResult2Type(types.image.data,prototype->type) && physicalResult->isIntegerTy(64);
    if(!result2 && (!nativeResult ? !physicalResult->isVoidTy() : btf_is_ptr(nativeResult) ? !physicalResult->isPointerTy() :
       !physicalResult->isIntegerTy() || (physicalResult->getIntegerBitWidth()!=nativeResult->size*8 &&
       !(btf_is_int(nativeResult) && (btf_int_encoding(nativeResult)&BTF_INT_BOOL) && physicalResult->isIntegerTy(1)))))
     reason="physical_result_register";
    unsigned changed=0,dropped=0,opaque=0,identity=0,unread=0,fields=0;
    for(Argument &argument:source.args()) {
     unsigned index=argument.getArgNo();
     if(index>=count){if(!unused(argument))reason="native_omits_used_formal";else ++dropped;continue;}
     auto nativeId=btf_params(prototype)[index].type;
     auto *native=types.image.type(types.image.strip(nativeId));auto *original=dyn_cast_or_null<DIType>(descriptions[index+1]);
     if(!native){reason="logical_argument_layout";break;}
     if(!ebpfos::objectParameterLayout(types,nativeId,original)){
      bool identityAddress=argument.getType()->isIntegerTy(64) &&
          ebpfos::component_link::opaqueAddressLayout(types,nativeId,original) &&
          ebpfos::component_link::addressIdentityOnly(argument);
      bool unusedObject=argument.getType()->isIntegerTy(64)&&unused(argument)&&
          ebpfos::component_link::unusedObjectAddressLayout(types,nativeId,original);
      bool pointerTransport=ebpfos::component_link::nativePointerTransportLayout(
          types,nativeId,original,argument);
      bool usedFields=!pointerTransport && ebpfos::nativeUsedFieldLayout(
          types,nativeId,original,argument,true,true);
      if(!btf_is_ptr(native) || !(identityAddress||unusedObject||pointerTransport||usedFields)){
       reason="logical_argument_layout";break;
      }
      if(usedFields && !pointerTransport)++fields;
      else if(unusedObject)++unread;
      else {++opaque;if(!unused(argument))++identity;}
     }
     Type *physical=argument.getType();
     if(btf_is_ptr(native)) {
      auto *word=dyn_cast_or_null<DIBasicType>(debug->getType()->getTypeArray()[index+1]);
      bool addressWord=source.getAttributes().hasParamAttr(index,"ebpfos.address.word") && physical->isIntegerTy(64) &&
          word && word->getName()=="__ebpfos_address_bits" && word->getSizeInBits()==64 &&
          word->getEncoding()==dwarf::DW_ATE_unsigned;
      // Preserve the checked physical formal and all original debug contracts.
      if(!physical->isPointerTy() && physical->isIntegerTy(64) && unused(argument)) ++changed;
      if(!physical->isPointerTy() && (!physical->isIntegerTy(64) ||
         !(addressWord || unused(argument) || (ebpfos::component_link::opaqueAddressLayout(types,nativeId,original) &&
            ebpfos::component_link::addressIdentityOnly(argument)))))reason="used_pointer_became_scalar";
      if(physical->isPointerTy() && physical->getPointerAddressSpace())reason="pointer_address_space";
     } else if(btf_is_int(native) || btf_is_enum(native) || btf_is_enum64(native)) {
      bool boolean=btf_is_int(native)&&(btf_int_encoding(native)&BTF_INT_BOOL)&&physical->isIntegerTy(1);
      if(!physical->isIntegerTy() || (!boolean && physical->getIntegerBitWidth()!=native->size*8))reason="scalar_register_width";
     } else {
      unsigned bits=ebpfos::component_link::singleScalarRecordBits(types.image.data,nativeId);
      // The full original logical layout was checked above. A single field
      // consumes exactly this argument register; no fragment is reordered.
      if(!bits || !physical->isIntegerTy(bits))reason="nonregister_argument";
     }
     if(argument.hasByValAttr()||argument.hasStructRetAttr()||argument.hasInAllocaAttr()||argument.hasPreallocatedAttr())reason="aggregate_argument";
    }
    row["unused_object_address_formals"]=int(unread);
    row["used_field_layout_formals"]=int(fields);
    row["erased_address_formals"]=int(changed);row["erased_trailing_formals"]=int(dropped);
    row["opaque_unused_address_formals"]=int(opaque-identity);
    row["opaque_identity_address_formals"]=int(identity);
   }
  }
  if(!reason.empty()){row["status"]=reason;refused=true;}else plans.push_back(std::move(plan));
  rows.push_back(std::move(row));
 }
 if(!entries.eof()||names.empty())return 5;
 auto report=[&](bool written){std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return false;
  output<<json::Value(json::Object{{"members",int(names.size())},{"compatible",int(plans.size())},{"written",written},{"functions",std::move(rows)}})<<'\n';return true;};
 if(refused){report(false);return 6;}
 return report(false)?0:9;
}
