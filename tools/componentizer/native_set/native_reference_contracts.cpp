// SPDX-License-Identifier: GPL-2.0-only
// Inherit an existing stock release contract only through an exact forwarding
// body and the image's complete logical prototype. A pointee type alone does
// not identify the reference-count domain.
#include "declarations.h"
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
constexpr unsigned Release = 1u << 1;
std::map<unsigned,unsigned> stockFlags(ObjectFile &object)
{
 std::map<unsigned,unsigned> result;
 for (auto symbol : object.symbols()) {
  auto name = symbol.getName();
  if (!name) {consumeError(name.takeError());continue;}
  if (!name->starts_with("__BTF_ID__set8__")) continue;
  auto address = symbol.getAddress();auto section = symbol.getSection();
  if (!address || !section || *section == object.section_end())
   report_fatal_error("invalid kfunc set symbol");
  auto bytes = (**section).getContents();auto sectionName = (**section).getName();
  if (!bytes || !sectionName || *sectionName != ".BTF_ids" ||
      *address < (**section).getAddress()) report_fatal_error("invalid kfunc set storage");
  uint64_t offset = *address - (**section).getAddress();
  uint64_t size = ELFSymbolRef(symbol).getSize();
  if (offset > bytes->size() || size < 8 || size > bytes->size() - offset)
   report_fatal_error("truncated kfunc set");
  const auto *p = reinterpret_cast<const uint8_t *>(bytes->data() + offset);
  unsigned count = support::endian::read32le(p);
  // BTF_SET8_KFUNCS distinguishes actual kfunc contracts from other sets.
  if (support::endian::read32le(p + 4) != 1) continue;
  if (count > (size - 8) / 8) report_fatal_error("truncated kfunc pairs");
  for (unsigned i = 0; i < count; ++i)
   result[support::endian::read32le(p + 8 + i * 8)] |=
    support::endian::read32le(p + 12 + i * 8);
 }
 return result;
}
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
 auto flags = stockFlags(object);auto registry = ebpfos::native_set::read(argv[3],false);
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
  auto *type = image.type(id);if (!type || !btf_is_func(type)) return 3;
  auto name = image.name(id);auto *source = module->getFunction(name);
  auto *target = source ? forwardedRelease(*source) : nullptr;
  std::string reason;
  if (bits != Release) reason = "additional stock effects require separate modeling";
  else if (!target) reason = "not an exact identity-argument forwarding body";
  else if (!registry.entries.count(target->getName().str())) reason = "target is not registered";
  else {
   auto ids = image.find(BTF_KIND_FUNC,target->getName());std::set<std::pair<unsigned,unsigned>> seen;
   if (ids.size() != 1 || !image.sameGraph(type->type,image.type(ids[0])->type,seen))
    reason = "physical or logical prototype differs";
   else if (image.storageDeclTags[id] != image.storageDeclTags[ids[0]])
    reason = "source argument contracts differ";
   else {
    auto *a = image.type(type->type), *b = image.type(image.type(ids[0])->type);
    for (unsigned i = 0; i < btf_vlen(a); ++i) {
     StringRef x = btf__name_by_offset(image.data,btf_params(a)[i].name_off);
     StringRef y = btf__name_by_offset(image.data,btf_params(b)[i].name_off);
     if ((x.contains("__") || y.contains("__")) && x != y)
      reason = "source argument-name contracts differ";
    }
    if (!reason.empty()) {
     refused.push_back(json::Object{{"stock_function",name},{"reason",reason}});
     continue;
    }
    auto targetName = target->getName().str();auto &row = registry.entries.at(targetName);
    bool added = !StringRef(row.arguments.back()).contains("KF_RELEASE");
    if (selected.insert(targetName).second) {
     if (added) row.arguments.back() += " | KF_RELEASE";
     require(targetName,"require_release");
    }
    witnesses.push_back(json::Object{{"stock_function",name},{"native_function",targetName},
      {"stock_btf_id",id},{"native_btf_id",ids[0]},{"added_release",added},
      {"source_line",source->getSubprogram() ? source->getSubprogram()->getLine() : 0}});
   }
  }
  if (!reason.empty()) refused.push_back(json::Object{{"stock_function",name},{"reason",reason}});
 }
 std::ofstream definition(argv[5]);if (!definition) return 4;
 for (auto row : registry.directives) {
  if (row.macro == "NATIVE_FUNCTION" || row.macro == "NATIVE_INLINE_FUNCTION" || row.macro == "NATIVE_STATIC_CALL")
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
