// SPDX-License-Identifier: GPL-2.0-only
// Inherit an existing stock release contract only through an exact forwarding
// body and the image's complete logical prototype. A pointee type alone does
// not identify the reference-count domain.
#include "declarations.h"
#include "stock_kfuncs.h"
#include "../btf_image.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/Endian.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
using namespace llvm;
using namespace llvm::object;
namespace {
constexpr unsigned Release = 1u << 1, Sleepable = 1u << 5, RcuProtected = 1u << 11;
Function *forwardedRelease(Function &function)
{
 if (function.isDeclaration() || function.isVarArg() || function.isInterposable() ||
     function.size() != 1 || !function.getReturnType()->isVoidTy() ||
     function.getCallingConv() != CallingConv::C) return nullptr;
 CallInst *call = nullptr;ReturnInst *ret = nullptr;
 for (auto &instruction : function.getEntryBlock()) {
  if (isa<DbgInfoIntrinsic>(instruction)) continue;
  if (auto *c = dyn_cast<CallInst>(&instruction);c && !call && !ret) call = c;
  else if (auto *r = dyn_cast<ReturnInst>(&instruction);r && call && !ret) ret = r;
  else return nullptr;
 }
 auto *callee = call ? call->getCalledFunction() : nullptr;
 if (!ret || ret->getReturnValue() || !callee || callee == &function ||
     callee->isDeclaration() || callee->isInterposable() || call->hasOperandBundles() ||
     call->isMustTailCall() || call->getFunctionType() != function.getFunctionType() ||
     call->getCallingConv() != CallingConv::C || callee->getCallingConv() != CallingConv::C ||
     call->arg_size() != function.arg_size()) return nullptr;
 for (unsigned i = 0; i < call->arg_size(); ++i)
  if (call->getArgOperand(i) != function.getArg(i) ||
      function.getAttributes().getParamAttrs(i) != callee->getAttributes().getParamAttrs(i) ||
      function.getAttributes().getParamAttrs(i) != call->getAttributes().getParamAttrs(i)) return nullptr;
 return callee;
}
std::string quote(StringRef value, bool literal = false)
{
 if (!literal && !value.empty() && value.find_first_not_of(
     "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_| ") == StringRef::npos)
  return value.str();
 return formatv("{0}", json::Value(value)).str();
}
}
int main(int argc,char **argv)
{
 if (argc != 7) {
  errs() << "usage: native-reference-contracts NATIVE_IR IMAGE REGISTRY CONTEXTS OUTPUT_DEF REPORT\n";
  return 2;
 }
 LLVMContext context;SMDiagnostic error;auto module = parseIRFile(argv[1],error,context);
 if (!module) {error.print(argv[0],errs());return 3;}
 ebpfos::BTF image(argv[2]);if (!image.data) return 3;
 auto file = ObjectFile::createObjectFile(argv[2]);
 if (!file) {logAllUnhandledErrors(file.takeError(),errs());return 3;}
 auto &object = *file->getBinary();
 if (!object.isELF() || !object.isLittleEndian() || object.getBytesInAddress() != 8) return 3;
 auto flags = ebpfos::native_set::registeredKfuncFlags(object);auto registry = ebpfos::native_set::read(argv[3],false);
 auto input = MemoryBuffer::getFile(argv[4]);if (!input) return 3;
 auto parsed = json::parse((*input)->getBuffer());auto *report = parsed ? parsed->getAsObject() : nullptr;
 auto *existing = report ? report->getArray("required_contexts") : nullptr;if (!existing) return 3;
 json::Array requirements = *existing, witnesses, refused;std::set<std::string> selected;
 auto require = [&](StringRef name,StringRef key) {
  for (auto &value : requirements) if (auto *o = value.getAsObject();o && o->getString("function") == name) {
   (*o)[key] = true;return;
  }
  json::Object entry{{"function",name.str()}};entry[key] = true;requirements.push_back(std::move(entry));
 };
 // Retained machine objects can predate already checked registry effects.
 // Reapply the complete supported requirement set, including on repetition.
 for (auto &[name,row] : registry.entries) {
  StringRef bits = row.arguments.back();
  if (bits.contains("KF_SLEEPABLE")) require(name,"require_sleepable");
  if (bits.contains("KF_RCU_PROTECTED")) require(name,"require_rcu_protected");
  if (bits.contains("KF_RELEASE")) require(name,"require_release");
 }
 for (auto [id,bits] : flags) {
  if (!(bits & Release)) continue;
  auto *root = image.type(id);if (!root || !btf_is_func(root)) return 3;
  auto name = image.name(id);
  if (bits & ~(Release | Sleepable | RcuProtected)) {
   refused.push_back(json::Object{{"stock_function",name},{"reason","additional stock effects require separate modeling"}});
   continue;
  }
  // Every accepted body has one successor. Follow that relation without a
  // depth bound, retaining the original stock contract as the domain witness.
  std::set<unsigned> visited;unsigned sourceId=id;
  while (visited.insert(sourceId).second) {
   auto *type=image.type(sourceId);auto sourceName=image.name(sourceId);
   auto *source=module->getFunction(sourceName);
   auto *target=source ? forwardedRelease(*source) : nullptr;
   std::string reason;unsigned targetId=0;
   if (!target) {
    // A reached implementation need not itself be a forwarding body. Its
    // inherited contract is already established by the preceding edge.
    if (sourceId != id) break;
    reason="not an exact identity-argument forwarding body";
   } else if (!registry.entries.count(target->getName().str())) reason="target is not registered";
   else {
    auto ids=image.find(BTF_KIND_FUNC,target->getName());std::set<std::pair<unsigned,unsigned>> seen;
    if (ids.size()!=1 || !image.sameGraph(type->type,image.type(ids[0])->type,seen))
     reason="physical or logical prototype differs";
    else if (image.storageDeclTags[sourceId]!=image.storageDeclTags[ids[0]])
     reason="source argument contracts differ";
    else {
     auto *a=image.type(type->type), *b=image.type(image.type(ids[0])->type);
     for (unsigned i=0;i<btf_vlen(a);++i) {
      StringRef x=btf__name_by_offset(image.data,btf_params(a)[i].name_off);
      StringRef y=btf__name_by_offset(image.data,btf_params(b)[i].name_off);
      if ((x.contains("__") || y.contains("__")) && x!=y)
       reason="source argument-name contracts differ";
     }
     targetId=ids[0];
    }
   }
   if (reason.empty()) {
    // Extra stock entry restrictions must already be present on this
    // Native declaration. Never infer them from a release or discard them
    // while following another forwarding edge. The complete requirements
    // above reapply these existing declaration flags to retained images.
    StringRef native=registry.entries.at(target->getName().str()).arguments.back();
    if (((bits & Sleepable) && !native.contains("KF_SLEEPABLE")) ||
        ((bits & RcuProtected) && !native.contains("KF_RCU_PROTECTED")))
     reason="additional stock contexts absent from Native contract";
   }
   if (!reason.empty()) {
    refused.push_back(json::Object{{"stock_function",name},{"forwarder",sourceName},{"reason",reason}});
    break;
   }
   auto targetName=target->getName().str();auto &row=registry.entries.at(targetName);
   bool added=!StringRef(row.arguments.back()).contains("KF_RELEASE");
   if (selected.insert(targetName).second) {
    if (added) row.arguments.back()+=" | KF_RELEASE";
    require(targetName,"require_release");
   }
   witnesses.push_back(json::Object{{"stock_function",name},{"native_function",targetName},
     {"stock_btf_id",id},{"native_btf_id",targetId},{"stock_flags",bits},
     {"forwarder",sourceName},{"forwarder_btf_id",sourceId},{"added_release",added},
     {"source_line",source->getSubprogram() ? source->getSubprogram()->getLine() : 0}});
   sourceId=targetId;
  }
 }
 std::ofstream definition(argv[5]);if (!definition) return 4;
 for (auto row : registry.directives) {
  if (row.macro == "NATIVE_FUNCTION" || row.macro == "NATIVE_INLINE_FUNCTION")
   row.arguments.back() = registry.entries.at(row.arguments[1]).arguments.back();
  definition << row.macro << '(';
  for (unsigned i = 0; i < row.arguments.size(); ++i) {
   if (i) definition << ", ";
   definition << quote(row.arguments[i],i == 2 && (row.macro == "NATIVE_ARG" || row.macro == "NATIVE_POINTEE_TAG"));
  }
  definition << ")\n";
 }
 definition.close();if (!definition) return 4;
 std::error_code ec;raw_fd_ostream out(argv[6],ec);if (ec) return 4;
 out << json::Value(json::Object{{"required_contexts",std::move(requirements)},
   {"release_boundaries",unsigned(selected.size())},{"witnesses",std::move(witnesses)},
   {"unmodeled",std::move(refused)}}) << '\n';
 outs() << "release_boundaries=" << selected.size() << '\n';
}
