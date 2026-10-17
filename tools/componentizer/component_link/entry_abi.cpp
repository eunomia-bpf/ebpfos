// SPDX-License-Identifier: GPL-2.0-only
// Audit the native register ABI of a linked library without changing it.
// An erased scalar formal can receive a pointer-sized word without a cast,
// memory capability or executable adapter. Packet arguments remain distinct.
#include "../btf_object_layout.h"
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
bool unusedOpaqueAddress(ebpfos::ImageTypes &types,unsigned id,DIType *source,
                         const Argument &argument) {
 // An unused address was already erased to a machine word. Its original C
 // forward declaration has no object layout to compare and supplies no memory
 // capability. Keep nominal identity and qualifiers; any executable use still
 // requires the ordinary complete incoming-object check.
 if (!argument.getType()->isIntegerTy(64) || !unused(argument)) return false;
 auto strip = [](DIType *type) {
  std::set<DIType *> seen;
  while (auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
   auto tag=alias->getTag();
   if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
       tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type) break;
   if (!seen.insert(type).second) return static_cast<DIType *>(nullptr);
   type=alias->getBaseType();
  }
  return type;
 };
 auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
 if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
     pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty()) return false;
 auto *record=dyn_cast_or_null<DICompositeType>(strip(pointer->getBaseType()));
 return record && record->isForwardDecl() && !record->getName().empty() &&
     !record->getSizeInBits() && record->getElements().empty() &&
     ebpfos::objectParameterLayout(types,id,source,true);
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
   else if(source.isVarArg() || source.hasFnAttribute("ebpfos.scalar-tail") || count>5 || count>source.arg_size())
    reason="needs_register_abi_lowering";
   else {
    auto descriptions=logical->getTypeArray();
    if(!ebpfos::objectParameterLayout(types,prototype->type,dyn_cast_or_null<DIType>(descriptions[0])))
     reason="logical_result_layout";
    auto *nativeResult=prototype->type?types.image.type(types.image.strip(prototype->type)):nullptr;
    auto *physicalResult=source.getReturnType();
    if(!nativeResult ? !physicalResult->isVoidTy() : btf_is_ptr(nativeResult) ? !physicalResult->isPointerTy() :
       !physicalResult->isIntegerTy() || (physicalResult->getIntegerBitWidth()!=nativeResult->size*8 &&
       !(btf_is_int(nativeResult) && (btf_int_encoding(nativeResult)&BTF_INT_BOOL) && physicalResult->isIntegerTy(1))))
     reason="physical_result_register";
    unsigned changed=0,dropped=0,opaque=0;
    for(Argument &argument:source.args()) {
     unsigned index=argument.getArgNo();
     if(index>=count){if(!unused(argument))reason="native_omits_used_formal";else ++dropped;continue;}
     auto nativeId=btf_params(prototype)[index].type;
     auto *native=types.image.type(types.image.strip(nativeId));auto *original=dyn_cast_or_null<DIType>(descriptions[index+1]);
     if(!native){reason="logical_argument_layout";break;}
     if(!ebpfos::objectParameterLayout(types,nativeId,original)){
      if(!btf_is_ptr(native) || !unusedOpaqueAddress(types,nativeId,original,argument)){
       reason="logical_argument_layout";break;
      }
      ++opaque;
     }
     Type *physical=argument.getType();
     if(btf_is_ptr(native)) {
      // Preserve the checked physical formal and all original debug contracts.
      if(!physical->isPointerTy() && physical->isIntegerTy(64) && unused(argument)) ++changed;
      if(!physical->isPointerTy() && (!physical->isIntegerTy(64) || !unused(argument)))reason="used_pointer_became_scalar";
      if(physical->isPointerTy() && physical->getPointerAddressSpace())reason="pointer_address_space";
     } else if(btf_is_int(native) || btf_is_enum(native) || btf_is_enum64(native)) {
      bool boolean=btf_is_int(native)&&(btf_int_encoding(native)&BTF_INT_BOOL)&&physical->isIntegerTy(1);
      if(!physical->isIntegerTy() || (!boolean && physical->getIntegerBitWidth()!=native->size*8))reason="scalar_register_width";
     } else reason="nonregister_argument";
     if(argument.hasByValAttr()||argument.hasStructRetAttr()||argument.hasInAllocaAttr()||argument.hasPreallocatedAttr())reason="aggregate_argument";
    }
    row["erased_address_formals"]=int(changed);row["erased_trailing_formals"]=int(dropped);
    row["opaque_unused_address_formals"]=int(opaque);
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
