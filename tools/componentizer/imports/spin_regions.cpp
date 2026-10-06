// SPDX-License-Identifier: GPL-2.0-only
// Plain-spin candidate analysis. No native wrappers or semantic replacement.
// A future lowering must implement the primitive and its full eBPF closure.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <string>
#include <tuple>
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

using namespace llvm;
namespace {
struct Image {
  btf *types;
  explicit Image(const char *path) : types(btf__parse_elf(path, nullptr)) {
    if (libbpf_get_error(types)) report_fatal_error("spin regions: cannot read BTF");
  }
  ~Image() { btf__free(types); }
  const btf_type *resolve(unsigned id) const {
    const btf_type *t = btf__type_by_id(types, id);
    while (t && (btf_is_mod(t) || btf_is_typedef(t) || btf_is_type_tag(t)))
      t = btf__type_by_id(types, t->type);
    return t;
  }
  unsigned structure(StringRef name) const {
    unsigned found = 0;
    for (unsigned id = 1; id < btf__type_cnt(types); ++id) {
      const auto *t = btf__type_by_id(types, id);
      if (btf_is_struct(t) && name == btf__name_by_offset(types, t->name_off)) {
        // The pin retains qualifier-tagged copies of some BTF structs.
        // All copies must agree on size and on the selected lock projection.
        if (found && btf__type_by_id(types, found)->size != t->size) return 0;
        found = id;
      }
    }
    return found;
  }
  bool lockMember(unsigned id, uint64_t offset, unsigned depth = 0) const {
    const auto *t = resolve(id);
    if (!t || depth > 16) return false;
    if (btf_is_struct(t) &&
        StringRef(btf__name_by_offset(types, t->name_off)) == "raw_spinlock")
      return offset == 0;
    if (!btf_is_struct(t) && !btf_is_union(t)) return false;
    for (unsigned i = 0; i < btf_vlen(t); ++i) {
      uint32_t bit = btf_member_bit_offset(t, i);
      const auto &m = btf_members(t)[i];
      int size = btf__resolve_size(types, m.type);
      if (bit % 8 || btf_member_bitfield_size(t, i) || size <= 0) continue;
      uint64_t start = bit / 8;
      if (offset >= start && offset - start < static_cast<unsigned>(size) &&
          lockMember(m.type, offset - start, depth + 1)) return true;
    }
    return false;
  }
  unsigned lockSize() const {
    unsigned id = structure("raw_spinlock");
    if (!id) report_fatal_error("spin regions: ambiguous raw_spinlock");
    return btf__type_by_id(types, id)->size;
  }
  bool projection(StringRef name, uint64_t offset) const {
    bool found = false;
    for (unsigned id = 1; id < btf__type_cnt(types); ++id) {
      const auto *t = btf__type_by_id(types, id);
      if (!btf_is_struct(t) || name != btf__name_by_offset(types, t->name_off)) continue;
      if (!lockMember(id, offset)) return false;
      found = true;
    }
    return found;
  }
};

static const DICompositeType *objectType(DIType *type) {
  for (unsigned depth = 0; depth < 16; ++depth) {
    auto *d = dyn_cast_or_null<DIDerivedType>(type);
    if (!d) break;
    type = d->getBaseType();
  }
  auto *s = dyn_cast_or_null<DICompositeType>(type);
  return s && s->getTag() == dwarf::DW_TAG_structure_type ? s : nullptr;
}

static StringRef callName(CallInst *call) {
  if (auto *f = call->getCalledFunction()) return f->getName();
  return {};

}

struct Projection {
  Argument *owner;
  uint64_t offset;
  DIType *pointerType;
  std::string type;
  bool operator==(const Projection &b) const {
    return owner == b.owner && offset == b.offset && type == b.type;
  }
};

static bool project(CallInst *call, const Image &image,
                    Projection &p) {
  if (call->arg_size() != 1 || !call->getType()->isVoidTy() ||
      call->isMustTailCall()) return false;
  StringRef name = callName(call);
  int64_t offset = 0;
  Value *base = GetPointerBaseWithConstantOffset(call->getArgOperand(0), offset,
                                               call->getModule()->getDataLayout());
  auto *owner = dyn_cast<Argument>(base);
  auto *sp = call->getFunction()->getSubprogram();
  if (!owner || !sp || offset < 0 ||
      owner->getArgNo() + 1 >= sp->getType()->getTypeArray().size()) return false;
  DIType *pointer = sp->getType()->getTypeArray()[owner->getArgNo() + 1];
  auto *type = objectType(pointer);
  if (!type) return false;
  unsigned id = image.structure(type->getName());
  if (!id || type->getSizeInBits() != btf__type_by_id(image.types, id)->size * 8ULL ||
      !image.projection(type->getName(), offset)) return false;
  p = {owner, static_cast<uint64_t>(offset), pointer, type->getName().str()};
  return true;
}

struct SpinRegions : PassInfoMixin<SpinRegions> {
  PreservedAnalyses run(Module &m, ModuleAnalysisManager &) {
    const char *path = std::getenv("U_SPIN_BTF");
    const char *dir = std::getenv("U_SPIN_OUTPUT");
    if (!path || !dir) report_fatal_error("spin regions: BTF/output required");
    Image image(path);
    std::filesystem::create_directories(dir);
    std::set<std::pair<std::string, uint64_t>> projections;
    std::set<std::tuple<std::string, unsigned, std::string>> arguments;
    for (Function &f : m) {
      if (f.isDeclaration() || !f.getSubprogram()) continue;
      SmallVector<CallInst *, 4> takes, drops;
      for (Instruction &i : instructions(f)) if (auto *c = dyn_cast<CallInst>(&i)) {
        if (callName(c) == "_raw_spin_lock") takes.push_back(c);
        if (callName(c) == "_raw_spin_unlock") drops.push_back(c);
      }
      DominatorTree dominance(f);
      std::map<CallInst *, SmallVector<CallInst *, 4>> pairs;
      std::map<CallInst *, Projection> owners;
      for (CallInst *take : takes) {
        Projection p;
        if (project(take, image, p)) owners.emplace(take, p);
      }
      for (CallInst *drop : drops) {
        Projection p;
        if (!project(drop, image, p)) continue;
        CallInst *match = nullptr;
        bool ambiguous = false;
        for (const auto &[take, owner] : owners)
          if (p == owner && dominance.dominates(take, drop)) {
            ambiguous |= match != nullptr;
            match = take;
          }
        if (match && !ambiguous) pairs[match].push_back(drop);
      }
      if (pairs.empty()) continue;
      for (const auto &[take, releases] : pairs) {
        const auto &owner = owners.at(take);
        projections.emplace(owner.type, owner.offset);
        arguments.emplace(f.getName().str(), owner.owner->getArgNo(), owner.type);
      }
    }
    // Each cut unit writes its own fragment; the C++ emitter merges fragments.
    std::filesystem::path file = std::filesystem::path(dir) /
        (std::filesystem::path(m.getModuleIdentifier()).filename().string() + ".tsv");
    std::ofstream out(file);
    out << "owner\toffset\n";
    for (const auto &[owner, offset] : projections) out << owner << '\t' << offset << '\n';
    if (!out) report_fatal_error("spin regions: cannot write projection fragment");
    std::ofstream args(file.string() + ".args");
    args << "function\targument\towner\n";
    for (const auto &[function, argument, owner] : arguments)
      args << function << '\t' << argument << '\t' << owner << '\n';
    if (!args) report_fatal_error("spin regions: cannot write lock-owner arguments");
    return PreservedAnalyses::all();
  }
};

} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-spin-regions", LLVM_VERSION_STRING,
    [](PassBuilder &b) {
      b.registerPipelineParsingCallback([](StringRef name, ModulePassManager &p,
                                           ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "u-spin-regions") return false;
        p.addPass(SpinRegions());
        return true;
      });
    }};
}
