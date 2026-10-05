#include "llvm/Analysis/AliasAnalysis.h"
#include "llvm/Analysis/MemorySSA.h"
#include "llvm/Analysis/PostDominators.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DebugLoc.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"

#include <algorithm>
#include <cstdlib>
#include <iterator>
#include <limits>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <tuple>
#include <vector>

using namespace llvm;

namespace {
const char *classes[] = {"pipe_inode_info", "pipe_buffer", "shmem_inode_info",
                         "eventfd_ctx", "timerfd_ctx", "signalfd_ctx",
                         "eventpoll", "epitem", "unix_sock", "sock", "socket",
                         "file", "inode", "folio", "page", "task_struct",
                         "address_space"};

std::string clean(StringRef s) {
  std::string v = s.str();
  for (char &c : v)
    if (c == '\t' || c == '\n' || c == '\r') c = ' ';
  return v;
}

// Keep explicit member paths, including field zero. stripPointerCasts() also
// removes all-zero GEPs, losing that evidence or attributing a nested field to
// an outer pointer. Only casts are transparent for exact field identity.
const Value *fieldPointer(const Value *V) {
  while (const auto *op = dyn_cast<Operator>(V)) {
    if (op->getOpcode() != Instruction::BitCast &&
        op->getOpcode() != Instruction::AddrSpaceCast) break;
    V = op->getOperand(0);
  }
  return V;
}

std::string className(Type *T) {
  auto *S = dyn_cast<StructType>(T);
  if (!S || !S->hasName()) return {};
  StringRef name = S->getName();
  if (name.starts_with("struct.")) name = name.drop_front(7);
  if (name.starts_with("union.")) name = name.drop_front(6);
  if (std::getenv("E2_WHOLE_IR")) return name.str();
  for (const char *c : classes)
    if (name == c || name.starts_with((Twine(c) + ".").str())) return c;
  return {};
}

std::string className(StringRef name) {
  bool structure = name.starts_with("struct.") || name.starts_with("union.");
  if (name.starts_with("struct.")) name = name.drop_front(7);
  if (std::getenv("E2_WHOLE_IR")) {
    if (name.starts_with("union.")) name = name.drop_front(6);
    return structure ? name.str() : std::string();
  }
  for (const char *c : classes)
    if (name == c || name.starts_with((Twine(c) + ".").str())) return c;
  return {};
}

std::pair<std::string, DICompositeType *> pointerObject(DIType *type) {
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    type = derived->getBaseType();
    if (derived->getTag() == dwarf::DW_TAG_pointer_type) {
      std::string alias;
      while (auto *inner = dyn_cast_or_null<DIDerivedType>(type)) {
        if (inner->getTag() == dwarf::DW_TAG_typedef && alias.empty())
          alias = inner->getName().str();
        if (inner->getTag() == dwarf::DW_TAG_pointer_type) return {};
        type = inner->getBaseType();
      }
      auto *object = dyn_cast_or_null<DICompositeType>(type);
      if (!object || object->getTag() != dwarf::DW_TAG_structure_type ||
          !object->getSizeInBits()) return {};
      return {object->getName().empty() ? alias : object->getName().str(), object};
    }
  }
  return {};
}

bool sameMembers(StructType *structure, DICompositeType *object, const DataLayout &DL) {
  if (structure->isOpaque() || DL.getTypeAllocSize(structure).getFixedValue() * 8 !=
                               object->getSizeInBits()) return false;
  const StructLayout *layout = DL.getStructLayout(structure);
  std::set<std::pair<uint64_t, uint64_t>> members;
  for (DINode *node : object->getElements())
    if (auto *member = dyn_cast<DIDerivedType>(node))
      if (member->getTag() == dwarf::DW_TAG_member)
        members.insert({member->getOffsetInBits(), member->getSizeInBits()});
  for (unsigned i = 0; i < structure->getNumElements(); ++i)
    if (!members.count({layout->getElementOffset(i) * 8,
                       DL.getTypeStoreSize(structure->getElementType(i)).getFixedValue() * 8}))
      return false;
  return true;
}

std::string fieldName(const std::map<std::string, DICompositeType *> &types,
                      StringRef cls, uint64_t bits) {
  auto it = types.find(cls.str());
  if (it == types.end()) return (Twine("@bit") + Twine(bits)).str();
  std::set<std::string> names;
  bool anonymous = false;
  for (DINode *n : it->second->getElements()) {
    auto *field = dyn_cast<DIDerivedType>(n);
    if (!field || field->getTag() != dwarf::DW_TAG_member) continue;
    uint64_t start = field->getOffsetInBits(), width = field->getSizeInBits();
    bool arrayBase = false;
    if (!width && bits == start) {
      DIType *base = field->getBaseType();
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(base))
        base = derived->getBaseType();
      auto *array = dyn_cast_or_null<DICompositeType>(base);
      arrayBase = array && array->getTag() == dwarf::DW_TAG_array_type;
    }
    if (!arrayBase && (bits < start || bits - start >= width)) continue;
    if (field->getName().empty()) anonymous = true;
    else names.insert(field->getName().str());
  }
  // A nearest predecessor is insufficient: padding, empty members and
  // overlapping anonymous aggregates cannot identify a named field. A
  // zero-extent array's declared base identifies its name, not its capacity.
  return !anonymous && names.size() == 1 ? *names.begin() :
         (Twine("@bit") + Twine(bits)).str();
}

std::string calleeName(const CallBase &C) {
  if (const Function *F = C.getCalledFunction()) return F->getName().str();
  if (const auto *F = dyn_cast<Function>(C.getCalledOperand()->stripPointerCasts()))
    return F->getName().str();
  return "<indirect>";
}

std::string location(const Instruction &I) {
  if (const DebugLoc &D = I.getDebugLoc())
    return (Twine(D->getFilename()) + ":" + Twine(D.getLine())).str();
  return "<no-debug>";
}

std::string scope(const std::vector<std::string> &active) {
  if (active.empty()) return "-";
  std::string out;
  for (const auto &v : active) {
    if (!out.empty()) out += ",";
    out += v;
  }
  return out;
}

std::pair<std::string, bool> syncKind(StringRef name) {
  if (name.contains("rcu_read_lock")) return {"rcu", true};
  if (name.contains("rcu_read_unlock")) return {"rcu", false};
  if (name.contains("mutex_lock") || name == "pipe_lock") return {"mutex", true};
  if (name.contains("mutex_unlock") || name == "pipe_unlock") return {"mutex", false};
  if (name.contains("spin_lock")) return {"spin", true};
  if (name.contains("spin_unlock")) return {"spin", false};
  if (name.contains("prepare_to_wait")) return {"wait", true};
  if (name.contains("finish_wait")) return {"wait", false};
  return {};
}

std::string lockPath(const Value *V, const std::map<std::string, DICompositeType *> &types,
                     const DataLayout &DL) {
  V = V->stripPointerCasts();
  if (const auto *G = dyn_cast<GetElementPtrInst>(V)) {
    std::string cls = className(G->getSourceElementType());
    APInt offset(DL.getIndexTypeSizeInBits(G->getType()), 0);
    if (!cls.empty() && G->accumulateConstantOffset(DL, offset))
      return cls + "." + fieldName(types, cls, offset.getZExtValue() * 8);
    return lockPath(G->getPointerOperand(), types, DL);
  }
  if (const auto *A = dyn_cast<Argument>(V))
    return "arg" + std::to_string(A->getArgNo());
  return "unknown";
}

std::string lockKey(const CallBase &C,
                    const std::map<std::string, DICompositeType *> &types,
                    const DataLayout &DL) {
  auto [kind, acquire] = syncKind(calleeName(C));
  if (kind.empty()) return {};
  if (kind == "rcu") return "rcu:read";
  if (C.arg_empty() || !C.getArgOperand(0)->getType()->isPointerTy())
    return kind + ":unknown";
  return kind + ":" + lockPath(C.getArgOperand(0), types, DL);
}

std::set<std::string> intersect(const std::set<std::string> &A,
                                const std::set<std::string> &B) {
  std::set<std::string> result;
  std::set_intersection(A.begin(), A.end(), B.begin(), B.end(),
                        std::inserter(result, result.begin()));
  return result;
}

void applyLock(std::set<std::string> &held, const CallBase &C,
               const std::map<std::string, DICompositeType *> &types,
               const DataLayout &DL) {
  auto [kind, acquire] = syncKind(calleeName(C));
  if (kind.empty()) return;
  std::string key = lockKey(C, types, DL);
  if (acquire) held.insert(key);
  else held.erase(key);
}

std::string lockset(const std::set<std::string> &held) {
  if (held.empty()) return "-";
  std::string result;
  for (const auto &key : held) {
    if (!result.empty()) result += ',';
    result += key;
  }
  return result;
}

void transition(std::vector<std::string> &active, StringRef name) {
  const char *pairs[][2] = {{"mutex_lock", "mutex_unlock"},
                             {"spin_lock", "spin_unlock"},
                             {"_raw_spin_lock", "_raw_spin_unlock"},
                             {"rcu_read_lock", "rcu_read_unlock"},
                             {"prepare_to_wait", "finish_wait"}};
  for (const auto &pair : pairs) {
    if (name.contains(pair[0])) active.push_back(pair[0]);
    if (name.contains(pair[1])) {
      for (auto it = active.rbegin(); it != active.rend(); ++it)
        if (*it == pair[0]) {
          active.erase(std::next(it).base());
          break;
        }
    }
  }
}

struct Field {
  const Value *pointer;
  std::string cls, name;
  uint64_t offset;
  LocationSize size;
  bool ambiguousType = false;
};

// Match constant ranges against LLVM struct member spans. A GEP establishes
// the object layout; a struct-array element address is not itself field zero.
// Pointer bases must match exactly. AA may-alias is insufficient.
void bulkFields(const MemIntrinsic &I, const Value *pointer, StringRef mode,
                const std::vector<Field> &fields,
                const std::map<std::string, DICompositeType *> &types,
                const DataLayout &DL, StringRef module, StringRef function,
                raw_ostream &out) {
  const auto *length = dyn_cast<ConstantInt>(I.getLength());
  if (!length || length->isZero() || length->getValue().getActiveBits() > 63)
    return;
  const int64_t limit = std::numeric_limits<int64_t>::max();
  uint64_t bytes = length->getZExtValue();
  int64_t begin;
  const Value *base = GetPointerBaseWithConstantOffset(pointer, begin, DL);
  if (begin < 0 || bytes > uint64_t(limit - begin)) return;
  std::set<std::tuple<const Value *, int64_t, std::string>> visited;
  std::set<std::pair<std::string, std::string>> emitted;
  for (const Field &field : fields) {
    const auto *gep = cast<GetElementPtrInst>(field.pointer);
    auto *structure = dyn_cast<StructType>(gep->getSourceElementType());
    if (!structure) continue; // Derived byte paths use the original struct GEP.
    const auto *index = gep->getNumIndices() ? dyn_cast<ConstantInt>(gep->getOperand(1)) : nullptr;
    if (!index || index->getBitWidth() > 64 || index->isNegative()) continue;
    int64_t object;
    const Value *fieldBase = GetPointerBaseWithConstantOffset(gep->getPointerOperand(), object, DL);
    uint64_t stride = DL.getTypeAllocSize(structure).getFixedValue();
    if (base != fieldBase || object < 0 || !stride ||
        index->getZExtValue() > uint64_t(limit - object) / stride) continue;
    object += index->getZExtValue() * stride;
    if (!visited.insert({fieldBase, object, field.cls}).second) continue;
    const StructLayout *layout = DL.getStructLayout(structure);
    for (unsigned member = 0; member < structure->getNumElements(); ++member) {
      uint64_t relative = layout->getElementOffset(member);
      uint64_t width = DL.getTypeStoreSize(structure->getElementType(member)).getFixedValue();
      if (!width || relative > uint64_t(limit - object) ||
          width > uint64_t(limit - object) - relative) continue;
      int64_t offset = object + relative;
      std::string name = fieldName(types, field.cls, relative * 8);
      if (begin >= offset + int64_t(width) || offset >= begin + int64_t(bytes) ||
          !emitted.insert({field.cls, name}).second) continue;
      if (field.ambiguousType && mode.contains('W'))
        out << "E2IR\tidentity_ambiguous\t" << clean(module) << '\t' << clean(function)
            << '\t' << field.cls << '\t' << name << '\n';
      out << "E2IR\tbulk_access\t" << clean(module) << '\t' << clean(function)
          << '\t' << field.cls << '\t' << name << '\t' << mode
          << "\texact\t" << location(I) << '\t'
          << (isa<MemSetInst>(I) ? "memset" : isa<MemMoveInst>(I) ? "memmove" : "memcpy")
          << '\t' << begin << '\t' << bytes << '\t' << offset << '\t' << width << '\n';
    }
  }
}

std::pair<std::string, uint64_t> tbaaField(const Instruction &I) {
  MDNode *tag = I.getMetadata(LLVMContext::MD_tbaa);
  if (!tag || tag->getNumOperands() < 3) return {};
  auto *base = dyn_cast<MDNode>(tag->getOperand(0));
  auto *offset = dyn_cast<ConstantAsMetadata>(tag->getOperand(2));
  if (!base || !offset || base->getNumOperands() == 0) return {};
  auto *name = dyn_cast<MDString>(base->getOperand(0));
  auto *number = dyn_cast<ConstantInt>(offset->getValue());
  if (!name || !number) return {};
  return {className(name->getString()), number->getZExtValue() * 8};
}

bool dynamicCrossing(StringRef module, StringRef cls, const Instruction &I) {
  const DebugLoc &D = I.getDebugLoc();
  if (!D) return false;
  StringRef file = D->getFilename();
  if (module.ends_with("/fs/pipe.c") && file.ends_with("/fs/pipe.c"))
    return cls == "file" || cls == "inode" || cls == "task_struct" ||
           cls == "folio" || cls == "page" || cls == "address_space";
  if (module.ends_with("/mm/shmem.c") && file.ends_with("/mm/shmem.c"))
    return cls == "file" || cls == "inode" || cls == "task_struct" ||
           cls == "folio" || cls == "page" || cls == "address_space" ||
           cls == "pipe_inode_info" || cls == "pipe_buffer";
  if ((module.ends_with("/fs/splice.c") && file.ends_with("/fs/splice.c")) ||
      (module.ends_with("/mm/filemap.c") && file.ends_with("/mm/filemap.c")))
    return cls == "pipe_inode_info" || cls == "pipe_buffer";
  if ((module.ends_with("/fs/eventfd.c") || module.ends_with("/fs/timerfd.c") ||
       module.ends_with("/fs/eventpoll.c") || module.ends_with("/net/unix/af_unix.c")) &&
      file.ends_with(sys::path::filename(module)))
    return cls == "file" || cls == "inode" || cls == "task_struct" ||
           cls == "sock" || cls == "socket";
  return false;
}

class OwnershipPass : public PassInfoMixin<OwnershipPass> {
public:
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &MAM) {
    bool instrument = std::getenv("E2_INSTRUMENT") != nullptr;
    bool whole = std::getenv("E2_WHOLE_IR") != nullptr;
    std::unique_ptr<raw_fd_ostream> file;
    raw_ostream *output = &errs();
    if (const char *dir = std::getenv("E2_OWNERSHIP_DIR")) {
      SmallString<256> path(dir);
      StringRef source = M.getSourceFileName();
      std::string outputName = (Twine(sys::path::filename(sys::path::parent_path(source))) +
                                "_" + sys::path::filename(source) + ".tsv").str();
      sys::path::append(path, outputName);
      std::error_code error;
      file = std::make_unique<raw_fd_ostream>(path, error, sys::fs::OF_None);
      if (!error) output = file.get();
      else errs() << "E2IR\terror\t" << path << '\t' << error.message() << '\n';
    }
    raw_ostream &out = *output;
    auto &FAM = MAM.getResult<FunctionAnalysisManagerModuleProxy>(M).getManager();
    std::map<std::string, DICompositeType *> types;
    DebugInfoFinder finder;
    finder.processModule(M);
    for (DIType *T : finder.types()) {
      auto *C = dyn_cast<DICompositeType>(T);
      if (C && C->getTag() == dwarf::DW_TAG_structure_type && !C->getName().empty() &&
          C->getElements().size() != 0)
        types[C->getName().str()] = C;
    }
    for (GlobalVariable &G : M.globals()) {
      if (!G.hasInitializer() || !G.getValueType()->isStructTy()) continue;
      auto *S = cast<StructType>(G.getValueType());
      StringRef type = S->hasName() ? S->getName() : StringRef();
      if (!type.contains("file_operations") && !type.contains("pipe_buf_operations") &&
          !type.contains("inode_operations") && !type.contains("proto_ops") &&
          !type.contains("address_space_operations") &&
          !type.contains("vm_operations_struct") &&
          !type.contains("dentry_operations"))
        continue;
      const auto *init = dyn_cast<ConstantStruct>(G.getInitializer());
      if (!init) continue;
      for (unsigned i = 0; i < init->getNumOperands(); ++i) {
        const Value *v = init->getOperand(i)->stripPointerCasts();
        if (const auto *fn = dyn_cast<Function>(v))
          out << "E2IR\ttable\t" << clean(M.getSourceFileName()) << '\t'
                 << clean(G.getName()) << '\t' << i << '\t' << clean(fn->getName()) << '\n';
        else if (!isa<ConstantPointerNull>(v) && !isa<UndefValue>(v) &&
                 !isa<PoisonValue>(v) && v->getType()->isPointerTy())
          out << "E2IR\ttable_unresolved\t" << clean(M.getSourceFileName()) << '\t'
                 << clean(G.getName()) << '\t' << i << "\t<non-function-constant>\n";
      }
    }
    const DataLayout &DL = M.getDataLayout();
    for (Function &F : M) {
      if (F.isDeclaration()) continue;
      out << "E2IR\tfunction\t" << clean(M.getSourceFileName()) << '\t'
          << clean(F.getName()) << '\t' << (F.hasLocalLinkage() ? "local" : "external")
          << '\t' << (F.hasAddressTaken() ? "address-taken" : "direct-only") << '\n';
      auto &AA = FAM.getResult<AAManager>(F);
      auto &MSSA = FAM.getResult<MemorySSAAnalysis>(F).getMSSA();
      auto &DT = FAM.getResult<DominatorTreeAnalysis>(F);
      auto &PDT = FAM.getResult<PostDominatorTreeAnalysis>(F);
      std::vector<std::pair<CallBase *, std::string>> acquires, releases;
      for (BasicBlock &B : F)
        for (Instruction &I : B)
          if (auto *C = dyn_cast<CallBase>(&I)) {
            auto [kind, acquire] = syncKind(calleeName(*C));
            if (!kind.empty()) (acquire ? acquires : releases).push_back({C, kind});
          }
      std::vector<Field> fields;
      std::map<const Value *, std::map<std::string, DICompositeType *>> sourceTypes;
      if (whole)
        for (BasicBlock &B : F)
          for (Instruction &I : B)
            if (auto *debug = dyn_cast<DbgValueInst>(&I)) {
              if (debug->getNumVariableLocationOps() != 1 ||
                  debug->getExpression()->getNumElements()) continue;
              const Value *value = debug->getVariableLocationOp(0);
              if (!value || !value->getType()->isPointerTy()) continue;
              auto [name, object] = pointerObject(debug->getVariable()->getType());
              if (!name.empty()) {
                sourceTypes[fieldPointer(value)][name] = object;
                types[name] = object;
              }
            }
      auto sourceClass = [&](const GEPOperator *gep, bool &ambiguous) {
        std::string nominal = className(gep->getSourceElementType());
        auto *structure = dyn_cast<StructType>(gep->getSourceElementType());
        const Value *base = fieldPointer(gep->getPointerOperand());
        while (!sourceTypes.count(base)) {
          auto *parent = dyn_cast<GEPOperator>(base);
          if (!parent || parent->getNumIndices() != 1 ||
              parent->getSourceElementType() != structure) break;
          base = fieldPointer(parent->getPointerOperand());
        }
        auto found = sourceTypes.find(base);
        if (!structure || found == sourceTypes.end()) return nominal;
        std::set<std::string> compatible;
        // Debug bitfields can share LLVM storage. An agreeing source name
        // and allocation size retain that native identity without renaming it.
        for (auto [name, object] : found->second)
          if (sameMembers(structure, object, DL) ||
              (name == nominal && !structure->isOpaque() &&
               object->getSizeInBits() == DL.getTypeAllocSize(structure).getFixedValue() * 8))
            compatible.insert(name);
        ambiguous = compatible.size() != 1;
        return ambiguous ? nominal : *compatible.begin();
      };
      for (BasicBlock &B : F)
        for (Instruction &I : B)
          if (auto *G = dyn_cast<GetElementPtrInst>(&I)) {
            bool ambiguousType = false;
            std::string cls = sourceClass(cast<GEPOperator>(G), ambiguousType);
            APInt offset(DL.getIndexTypeSizeInBits(G->getType()), 0);
            if (cls.empty()) {
              // As in P's ops-table stores: a typed struct-array address and
              // constant byte displacement can identify an exact member.
              // The object selector does not change its layout; require a
              // real member boundary, never infer a type from an opaque base.
              if (!G->getSourceElementType()->isIntegerTy(8) ||
                  G->getNumIndices() != 1) continue;
              auto *byte = dyn_cast<ConstantInt>(G->getOperand(1));
              auto *base = dyn_cast<GEPOperator>(fieldPointer(G->getPointerOperand()));
              if (!byte || byte->isNegative() ||
                  byte->getValue().getActiveBits() > 63 || !base ||
                  base->getNumIndices() != 1) continue;
              auto *structure = dyn_cast<StructType>(base->getSourceElementType());
              if (!structure || structure->isOpaque()) continue;
              cls = sourceClass(base, ambiguousType);
              if (cls.empty()) continue;
              uint64_t displacement = byte->getZExtValue();
              if (!G->accumulateConstantOffset(DL, offset) ||
                  offset.getLimitedValue() != displacement) continue;
              const StructLayout *layout = DL.getStructLayout(structure);
              bool member = false;
              for (unsigned i = 0; i < structure->getNumElements(); ++i)
                if (layout->getElementOffset(i) == displacement &&
                    DL.getTypeStoreSize(structure->getElementType(i)).getFixedValue())
                  member = true;
              if (!member || displacement >= layout->getSizeInBytes()) continue;
            } else if (G->getNumIndices() > 1) {
              // The first index selects an object, not a field within it.
              // Compute only the member displacement. Inner dynamic indices
              // still fail; this does not establish object bounds or lifetime.
              SmallVector<const Value *, 8> indices;
              for (const Use &index : G->indices()) indices.push_back(index.get());
              indices[0] = ConstantInt::get(indices[0]->getType(), 0);
              if (!GEPOperator::accumulateConstantOffset(
                      G->getSourceElementType(), indices, DL, offset)) continue;
            } else if (!G->accumulateConstantOffset(DL, offset)) continue;
            uint64_t bits = offset.getZExtValue() * 8;
            fields.push_back({G, cls, fieldName(types, cls, bits), bits,
                              LocationSize::precise(DL.getTypeStoreSize(G->getResultElementType())),
                              ambiguousType});
          }
      // A stored field pointer can identify a reload only from the same slot;
      // may-alias slots cannot establish an exact field access.
      std::map<const Value *, std::vector<const Field *>> forwarded;
      for (BasicBlock &B : F)
        for (Instruction &I : B)
          if (auto *L = dyn_cast<LoadInst>(&I)) {
            if (!L->getType()->isPointerTy()) continue;
            auto *clobber = MSSA.getWalker()->getClobberingMemoryAccess(L);
            auto *def = dyn_cast_or_null<MemoryDef>(clobber);
            if (!def)
              if (auto *use = dyn_cast_or_null<MemoryUse>(MSSA.getMemoryAccess(L)))
                def = dyn_cast<MemoryDef>(use->getDefiningAccess());
            auto *store = def ? dyn_cast_or_null<StoreInst>(def->getMemoryInst()) : nullptr;
            if (!store) continue;
            if (AA.alias(L->getPointerOperand(), LocationSize::precise(DL.getPointerSize()),
                         store->getPointerOperand(), LocationSize::precise(DL.getPointerSize())) !=
                AliasResult::MustAlias) continue;
            for (const Field &field : fields)
              if (fieldPointer(store->getValueOperand()) == field.pointer)
                forwarded[L].push_back(&field);
          }
      // MemorySSA can stop at a phi or a non-store clobber. Resolve straight-line
      // pointer store/reload chains locally, stopping at any possible write,
      // including atomic operations and memory intrinsics.
      for (unsigned round = 0; round < 4; ++round)
        for (BasicBlock &B : F)
          for (Instruction &I : B)
            if (auto *L = dyn_cast<LoadInst>(&I)) {
              if (!L->getType()->isPointerTy()) continue;
              MemoryLocation slot(L->getPointerOperand(),
                                  LocationSize::precise(DL.getPointerSize()));
              for (Instruction *prev = L->getPrevNode(); prev; prev = prev->getPrevNode()) {
                if (auto *S = dyn_cast<StoreInst>(prev)) {
                  if (AA.alias(slot.Ptr, slot.Size, S->getPointerOperand(),
                               LocationSize::precise(DL.getPointerSize())) == AliasResult::NoAlias)
                    continue;
                  if (AA.alias(slot.Ptr, slot.Size, S->getPointerOperand(),
                               LocationSize::precise(DL.getPointerSize())) == AliasResult::MustAlias) {
                    const Value *value = fieldPointer(S->getValueOperand());
                    for (const Field &field : fields)
                      if (value == field.pointer) forwarded[L].push_back(&field);
                    for (const Field *field : forwarded[value])
                      forwarded[L].push_back(field);
                  }
                  break;
                }
                if (isModSet(AA.getModRefInfo(prev, slot))) break;
              }
            }
      // Forward must analysis. Entry starts empty; a merge intersects all
      // predecessors, so a path that skips an acquire cannot create a lock.
      std::map<const BasicBlock *, std::set<std::string>> blockIn, blockOut;
      bool changed = true;
      while (changed) {
        changed = false;
        for (BasicBlock &B : F) {
          std::set<std::string> incoming;
          bool first = true;
          for (BasicBlock *P : predecessors(&B)) {
            if (first) { incoming = blockOut[P]; first = false; }
            else incoming = intersect(incoming, blockOut[P]);
          }
          if (&B == &F.getEntryBlock()) incoming.clear();
          std::set<std::string> ending = incoming;
          for (Instruction &I : B)
            if (auto *C = dyn_cast<CallBase>(&I)) applyLock(ending, *C, types, DL);
          if (blockIn[&B] != incoming || blockOut[&B] != ending) {
            blockIn[&B] = std::move(incoming);
            blockOut[&B] = std::move(ending);
            changed = true;
          }
        }
      }
      for (BasicBlock &B : F) {
        std::vector<std::string> active;
        std::set<std::string> mustHeld = blockIn[&B];
        for (Instruction &I : B) {
          const Value *ptr = nullptr;
          StringRef direction;
          LocationSize size = LocationSize::beforeOrAfterPointer();
          if (auto *L = dyn_cast<LoadInst>(&I)) {
            ptr = L->getPointerOperand(); direction = "R";
            size = LocationSize::precise(DL.getTypeStoreSize(L->getType()));
          } else if (auto *S = dyn_cast<StoreInst>(&I)) {
            ptr = S->getPointerOperand(); direction = "W";
            size = LocationSize::precise(DL.getTypeStoreSize(S->getValueOperand()->getType()));
          } else if (auto *A = dyn_cast<AtomicRMWInst>(&I)) {
            ptr = A->getPointerOperand(); direction = "RW";
            size = LocationSize::precise(DL.getTypeStoreSize(A->getValOperand()->getType()));
          } else if (auto *C = dyn_cast<AtomicCmpXchgInst>(&I)) {
            ptr = C->getPointerOperand(); direction = "RW";
            size = LocationSize::precise(DL.getTypeStoreSize(C->getCompareOperand()->getType()));
          }
          std::string mssa = "-";
          if (auto *MA = MSSA.getMemoryAccess(&I))
            mssa = isa<MemoryDef>(MA) ? "def" : isa<MemoryUse>(MA) ? "use" : "phi";
          if (ptr) {
            std::string guarded = scope(active);
            if (!whole) for (const auto &[acquire, kind] : acquires) {
              if (!DT.dominates(acquire, &I)) continue;
              for (const auto &[release, releaseKind] : releases) {
                if (releaseKind != kind ||
                    !PDT.dominates(release->getParent(), I.getParent())) continue;
                // As in KSplit's critical-section analysis, pair only calls
                // whose lock operands must alias; a matching name is not enough.
                if (kind != "rcu" &&
                    (acquire->arg_empty() || release->arg_empty() ||
                     !acquire->getArgOperand(0)->getType()->isPointerTy() ||
                     !release->getArgOperand(0)->getType()->isPointerTy() ||
                     AA.alias(acquire->getArgOperand(0),
                              LocationSize::beforeOrAfterPointer(),
                              release->getArgOperand(0),
                              LocationSize::beforeOrAfterPointer()) != AliasResult::MustAlias))
                  continue;
                if (release->getParent() == I.getParent() && !DT.dominates(&I, release))
                  continue;
                if (guarded != "-") guarded += ',';
                else guarded.clear();
                guarded += "candidate:" + kind;
                break;
              }
            }
            std::map<std::pair<std::string, std::string>, bool> matches;
            auto [tbaaClass, tbaaBits] = tbaaField(I);
            if (!tbaaClass.empty()) {
              matches[{tbaaClass, fieldName(types, tbaaClass, tbaaBits)}] = true;
            } else {
              for (const Field &field : fields) {
                bool exact = fieldPointer(ptr) == field.pointer;
                for (const Field *flow : forwarded[fieldPointer(ptr)])
                  if (flow == &field) exact = true;
                if (whole && !exact) continue;
                AliasResult alias = AA.alias(ptr, size, field.pointer, field.size);
                if (!exact && alias == AliasResult::NoAlias) continue;
                auto key = std::make_pair(field.cls, field.name);
                matches[key] = matches[key] || exact;
              }
            }
            for (const auto &[key, exact] : matches) {
              if (exact && tbaaClass.empty() && direction.contains('W'))
                for (const Field &field : fields)
                  if (field.ambiguousType && field.cls == key.first && field.name == key.second &&
                      (fieldPointer(ptr) == field.pointer ||
                       std::find(forwarded[fieldPointer(ptr)].begin(),
                                 forwarded[fieldPointer(ptr)].end(), &field) !=
                           forwarded[fieldPointer(ptr)].end())) {
                    out << "E2IR\tidentity_ambiguous\t" << clean(M.getSourceFileName()) << '\t'
                        << clean(F.getName()) << '\t' << key.first << '\t' << key.second << '\n';
                    break;
                  }
              // AA matches remain candidates, never asserted as exact fields.
              out << "E2IR\taccess\t" << clean(M.getSourceFileName()) << '\t'
                     << clean(F.getName()) << '\t' << key.first << '\t' << key.second
                     << '\t' << direction << '\t' << (exact ? "exact" : "may-alias")
                     << '\t' << location(I) << '\t' << guarded << '\t' << mssa << '\n';
              if (exact)
                out << "E2IR\tmustlock\t" << clean(M.getSourceFileName()) << '\t'
                    << clean(F.getName()) << '\t' << key.first << '\t' << key.second
                    << '\t' << direction << '\t' << location(I) << '\t'
                    << lockset(mustHeld) << '\n';
              if (instrument && exact &&
                  (std::getenv("E2_INSTRUMENT_ALL") ||
                   dynamicCrossing(M.getSourceFileName(), key.first, I) ||
                   (std::getenv("E2_SYNC_INSTRUMENT") &&
                    ((StringRef(M.getSourceFileName()).ends_with("/fs/pipe.c") &&
                      (key.first == "pipe_inode_info" || key.first == "pipe_buffer")) ||
                     (StringRef(M.getSourceFileName()).ends_with("/fs/eventfd.c") &&
                      key.first == "eventfd_ctx"))))) {
                std::string id = (Twine("E2SITE:") + sys::path::filename(M.getSourceFileName()) +
                                  ":" + F.getName() + ":" + key.first + ":" +
                                  key.second + ":" + direction + ":" +
                                  Twine(I.getDebugLoc().getLine())).str();
                IRBuilder<> builder(I.getNextNode());
                auto *ptrTy = builder.getPtrTy();
                bool syncTrace = std::getenv("E2_SYNC_INSTRUMENT") != nullptr;
                if (syncTrace) {
                  uint64_t bits = tbaaClass == key.first ? tbaaBits : 0;
                  if (tbaaClass != key.first)
                    for (const Field &field : fields)
                      if (field.cls == key.first && field.name == key.second &&
                          (fieldPointer(ptr) == field.pointer ||
                           std::find(forwarded[fieldPointer(ptr)].begin(),
                                     forwarded[fieldPointer(ptr)].end(), &field) !=
                               forwarded[fieldPointer(ptr)].end())) {
                        bits = field.offset;
                        break;
                      }
                  auto type = types.find(key.first);
                  uint64_t bytes = type == types.end() ? 0 : type->second->getSizeInBits() / 8;
                  id += (Twine(":") + Twine(bits / 8) + ":" + Twine(bytes) + ":%px\n").str();
                } else id += "\n";
                Value *format = builder.CreateGlobalStringPtr(id, "e2site");
                auto *registered = new GlobalVariable(M, ptrTy, true,
                    GlobalValue::PrivateLinkage, cast<Constant>(format), "e2site_format");
                registered->setSection("__trace_printk_fmt");
                registered->setAlignment(Align(8));
                appendToUsed(M, {registered});
                FunctionType *FT = FunctionType::get(builder.getInt32Ty(),
                                                      {builder.getInt64Ty(), ptrTy}, syncTrace);
                FunctionCallee trace = M.getOrInsertFunction(
                    syncTrace ? "__trace_printk" : "__trace_bputs", FT);
                if (syncTrace) builder.CreateCall(trace, {builder.getInt64(0), format,
                                                          const_cast<Value *>(ptr)});
                else builder.CreateCall(trace, {builder.getInt64(0), format});
              }
            }
          }
          if (whole)
            if (auto *memory = dyn_cast<MemIntrinsic>(&I)) {
              bulkFields(*memory, memory->getRawDest(), "W", fields, types, DL,
                         M.getSourceFileName(), F.getName(), out);
              if (auto *transfer = dyn_cast<MemTransferInst>(memory))
                bulkFields(*memory, transfer->getRawSource(), "R", fields, types, DL,
                           M.getSourceFileName(), F.getName(), out);
            }
          if (auto *S = dyn_cast<StoreInst>(&I))
            for (const Field &field : fields)
              if (fieldPointer(S->getValueOperand()) == field.pointer)
                out << "E2IR\tescape\t" << clean(M.getSourceFileName()) << '\t'
                    << clean(F.getName()) << '\t' << field.cls << '\t' << field.name
                    << "\t<stored-pointer>\t" << location(I) << '\t' << scope(active) << '\n';
          if (auto *C = dyn_cast<CallBase>(&I)) {
            std::string name = calleeName(*C);
            out << "E2IR\tcallmust\t" << clean(M.getSourceFileName()) << '\t'
                << clean(F.getName()) << '\t' << clean(name) << '\t'
                << location(I) << '\t' << lockset(mustHeld) << '\n';
            out << "E2IR\tcall\t" << clean(M.getSourceFileName()) << '\t'
                << clean(F.getName()) << '\t' << clean(name) << '\n';
            if (!whole) for (const Field &field : fields) {
              bool related = false;
              for (const Use &arg : C->args()) {
                if (arg.get()->getType()->isPointerTy() &&
                    AA.alias(arg.get(), LocationSize::beforeOrAfterPointer(),
                             field.pointer, field.size) != AliasResult::NoAlias)
                  related = true;
                if (fieldPointer(arg.get()) == field.pointer) {
                  out << "E2IR\tescape\t" << clean(M.getSourceFileName()) << '\t'
                         << clean(F.getName()) << '\t' << field.cls << '\t' << field.name
                         << '\t' << clean(name) << '\t' << location(I) << '\t'
                         << scope(active) << '\n';
                  break;
                }
              }
              if (related) {
                ModRefInfo effect = AA.getModRefInfo(C, MemoryLocation(field.pointer, field.size));
                if (isModOrRefSet(effect)) {
                  StringRef direction = isModSet(effect) ?
                      (isRefSet(effect) ? "RW" : "W") : "R";
                  out << "E2IR\thelper\t" << clean(M.getSourceFileName()) << '\t'
                      << clean(F.getName()) << '\t' << field.cls << '\t' << field.name
                      << '\t' << direction << "\tmay-modref\t" << clean(name)
                      << '\t' << location(I) << '\t' << scope(active) << '\n';
                }
              }
            }
            if (StringRef(name).contains("lock") || StringRef(name).contains("wait") ||
                StringRef(name).contains("rcu"))
              out << "E2IR\tsync\t" << clean(M.getSourceFileName()) << '\t'
                     << clean(F.getName()) << '\t' << clean(name) << '\t'
                     << location(I) << '\t' << scope(active) << '\n';
            transition(active, name);
            applyLock(mustHeld, *C, types, DL);
          }
        }
      }
    }
    return PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "e2-ownership", LLVM_VERSION_STRING,
          [](PassBuilder &PB) {
            PB.registerPipelineStartEPCallback(
                [](ModulePassManager &MPM, OptimizationLevel) {
                  MPM.addPass(OwnershipPass());
                });
          }};
}
