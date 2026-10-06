// SPDX-License-Identifier: GPL-2.0-only
// Plain spin regions only: exact BTF member projections and linear guards.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <string>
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
constexpr const char *Guard = "ebpfos_plain_spin_guard";
constexpr const char *Drop = "bpf_ebpfos_plain_spin_drop";
using Addresses = std::map<std::string, uint64_t>;

static Addresses addresses() {
  const char *path = std::getenv("EBPFOS_NATIVE_ADDRESSES");
  if (!path) report_fatal_error("spin regions: native addresses required");
  std::ifstream input(path);
  Addresses result;
  std::string name, address;
  if (!input) report_fatal_error("spin regions: cannot read native addresses");
  while (input >> name >> address) {
    uint64_t value;
    if (StringRef(address).getAsInteger(16, value) || !result.emplace(name, value).second)
      report_fatal_error("spin regions: invalid native address table");
  }
  if (!input.eof()) report_fatal_error("spin regions: incomplete native addresses");
  return result;
}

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
  // The cut's direct edge still carries its original prototype and name.
  auto *n = call->getMetadata("ebpfos.indirect.targets");
  auto *kind = n && n->getNumOperands() == 2 ?
      dyn_cast_or_null<MDString>(n->getOperand(0)) : nullptr;
  auto *record = kind && kind->getString() == "direct-native" ?
      dyn_cast_or_null<MDNode>(n->getOperand(1)) : nullptr;
  auto *name = record && record->getNumOperands() == 2 ?
      dyn_cast_or_null<MDString>(record->getOperand(0)) : nullptr;
  return name ? name->getString() : StringRef();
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

static bool project(CallInst *call, const Image &image, const Addresses &native,
                    Projection &p) {
  if (call->arg_size() != 1 || !call->getType()->isVoidTy() ||
      call->isMustTailCall()) return false;
  StringRef name = callName(call);
  auto address = native.find(name.str());
  Function *original = call->getModule()->getFunction(name);
  if (address == native.end() || !original || !original->isDeclaration() ||
      original->getFunctionType() != call->getFunctionType()) return false;
  if (call->getCalledFunction() != original) {
    auto *expr = dyn_cast<ConstantExpr>(call->getCalledOperand());
    auto *value = expr && expr->getOpcode() == Instruction::IntToPtr ?
        dyn_cast<ConstantInt>(expr->getOperand(0)) : nullptr;
    if (!value || value->getBitWidth() > 64 || value->getZExtValue() != address->second)
      return false;
  }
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

static std::string takeName(const Projection &p) {
  return "bpf_ebpfos_plain_spin_take_" + p.type + "_" + std::to_string(p.offset);
}

static Function *declare(Module &m, DIBuilder &di, DISubprogram *scope,
                         StringRef name, DIType *result, DIType *arg) {
  auto *ptr = PointerType::getUnqual(m.getContext());
  FunctionType *type = FunctionType::get(result ? ptr : Type::getVoidTy(m.getContext()),
                                        {ptr}, false);
  auto *f = cast<Function>(m.getOrInsertFunction(name, type).getCallee());
  auto *prototype = di.createSubroutineType(di.getOrCreateTypeArray({result, arg}));
  f->setSubprogram(DISubprogram::get(m.getContext(), scope->getScope(), name, name,
      scope->getFile(), scope->getLine(), prototype, scope->getScopeLine(), nullptr,
      0, 0, DINode::FlagPrototyped, DISubprogram::SPFlagZero, nullptr));
  f->setSection(".ksyms");
  return f;
}

static CallInst *invoke(IRBuilder<> &builder, Function *fn, Value *arg,
                        const Addresses &native, bool planning) {
  auto *call = builder.CreateCall(fn, {arg});
  auto found = native.find(fn->getName().str());
  if (planning) return call; // Bootstrap inventory, never runnable evidence.
  if (found == native.end()) report_fatal_error("spin regions: guard absent from image");
  LLVMContext &ctx = fn->getContext();
  call->setMetadata("ebpfos.indirect.targets", MDNode::get(ctx, {
      MDString::get(ctx, "direct-native"), MDNode::get(ctx, {
          MDString::get(ctx, fn->getName()), fn->getSubprogram()->getType()})}));
  call->setCalledOperand(ConstantExpr::getIntToPtr(
      builder.getInt64(found->second), fn->getType()));
  return call; // Lane I's dispatch accounts for the native transition.
}

struct SpinRegions : PassInfoMixin<SpinRegions> {
  PreservedAnalyses run(Module &m, ModuleAnalysisManager &) {
    const char *path = std::getenv("U_SPIN_BTF");
    const char *dir = std::getenv("U_SPIN_OUTPUT");
    if (!path || !dir) report_fatal_error("spin regions: BTF/output required");
    Image image(path);
    auto native = addresses();
    bool planning = std::getenv("U_SPIN_PLAN_ONLY") != nullptr;
    std::filesystem::create_directories(dir);
    std::set<std::pair<std::string, uint64_t>> projections;
    bool changed = false;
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
        if (project(take, image, native, p)) owners.emplace(take, p);
      }
      for (CallInst *drop : drops) {
        Projection p;
        if (!project(drop, image, native, p)) continue;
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
      DIBuilder di(m, true);
      auto *byte = di.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
      auto *array = di.createArrayType(image.lockSize() * 8, 8, byte,
          di.getOrCreateArray({di.getOrCreateSubrange(0, image.lockSize())}));
      auto *member = di.createMemberType(f.getSubprogram()->getScope(), "opaque",
          f.getSubprogram()->getFile(), 0, image.lockSize() * 8, 8, 0, DINode::FlagZero, array);
      auto *guard = di.createStructType(f.getSubprogram()->getScope(), Guard,
          f.getSubprogram()->getFile(), 0, image.lockSize() * 8, 0, DINode::FlagZero,
          nullptr, di.getOrCreateArray({member}));
      auto *guardPtr = di.createPointerType(guard, 64);
      for (auto &[take, releases] : pairs) {
        const auto &owner = owners.at(take);
        Function *getter = declare(m, di, f.getSubprogram(), takeName(owner), guardPtr,
                                   owner.pointerType);
        Function *putter = declare(m, di, f.getSubprogram(), Drop, nullptr, guardPtr);
        IRBuilder<> b(take);
        b.SetCurrentDebugLocation(take->getDebugLoc());
        Value *token = invoke(b, getter, owner.owner, native, planning);
        token->setName("u.spin.guard");
        for (CallInst *release : releases) {
          IRBuilder<> at(release);
          at.SetCurrentDebugLocation(release->getDebugLoc());
          invoke(at, putter, token, native, planning);
          release->eraseFromParent();
        }
        take->eraseFromParent();
        projections.emplace(owner.type, owner.offset);
        changed = true;
      }
      di.finalize();
    }
    // Each cut unit writes its own fragment; the C++ emitter merges fragments.
    std::filesystem::path file = std::filesystem::path(dir) /
        (std::filesystem::path(m.getModuleIdentifier()).filename().string() + ".tsv");
    std::ofstream out(file);
    out << "owner\toffset\n";
    for (const auto &[owner, offset] : projections) out << owner << '\t' << offset << '\n';
    if (!out) report_fatal_error("spin regions: cannot write projection fragment");
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

#ifndef U_SPIN_EMITTER
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-spin-regions", LLVM_VERSION_STRING,
    [](PassBuilder &b) {
      b.registerPipelineParsingCallback([](StringRef name, ModulePassManager &p,
                                           ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "u-spin-regions") return false;
        p.addPass(SpinRegions()); return true;
      });
    }};
}
#else
int main(int argc, char **argv) {
  if (argc != 5) return 2; // vmlinux, fragments directory, definitions, IDs
  Image image(argv[1]);
  std::set<std::pair<std::string, uint64_t>> projections;
  for (const auto &file : std::filesystem::directory_iterator(argv[2])) {
    if (file.path().extension() != ".tsv") continue;
    std::ifstream input(file.path());
    std::string header, owner;
    uint64_t offset;
    if (!std::getline(input, header) || header != "owner\toffset") return 1;
    while (input >> owner >> offset) {
      unsigned id = image.structure(owner);
      if (!id || !image.projection(owner, offset)) return 1;
      projections.emplace(owner, offset);
    }
    if (!input.eof()) return 1;
  }
  std::ofstream defs(argv[3]), ids(argv[4]);
  defs << "/* Generated exact BTF plain-spin member projections. */\n"
       << "#include <linux/spinlock.h>\n"
       << "static_assert(sizeof(raw_spinlock_t) == " << image.lockSize() << ");\n"
       << "struct " << Guard << " { unsigned char opaque[sizeof(raw_spinlock_t)]; } "
       << "__aligned(__alignof__(raw_spinlock_t));\n";
  for (const auto &[owner, offset] : projections) {
    Projection p{nullptr, offset, nullptr, owner};
    defs << "struct " << owner << ";\n"
         << "__bpf_kfunc struct " << Guard << " *" << takeName(p)
         << "(struct " << owner << " *owner)\n{\n"
         << " raw_spinlock_t *lock = (raw_spinlock_t *)((char *)owner + " << offset << ");\n"
         << " _raw_spin_lock(lock);\n return (struct " << Guard << " *)lock;\n}\n";
    ids << "BTF_ID_FLAGS(func, " << takeName(p) << ", KF_ACQUIRE)\n";
  }
  if (!projections.empty()) {
    defs << "__bpf_kfunc void " << Drop << "(struct " << Guard << " *guard)\n{\n"
         << " _raw_spin_unlock((raw_spinlock_t *)guard);\n}\n";
    ids << "BTF_ID_FLAGS(func, " << Drop << ", KF_RELEASE)\n";
  }
  return defs && ids ? 0 : 1;
}
#endif
