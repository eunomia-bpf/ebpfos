// SPDX-License-Identifier: GPL-2.0-only
// Focused source identity diagnostic. No IR change or verifier facts.
#include "btf_image.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
#include <map>
#include <set>
#include <sstream>
using namespace llvm;

static DIType *strip(DIType *t) {
  SmallPtrSet<DIType *, 16> seen;
  while (t && seen.insert(t).second) {
    auto *d = dyn_cast<DIDerivedType>(t);
    if (!d || (d->getTag() != dwarf::DW_TAG_typedef &&
               d->getTag() != dwarf::DW_TAG_const_type &&
               d->getTag() != dwarf::DW_TAG_volatile_type &&
               d->getTag() != dwarf::DW_TAG_restrict_type)) return t;
    t = d->getBaseType();
  }
  return nullptr;
}
static bool target(StringRef n) {
  return n == "list_head" || n == "hlist_node" || n == "hlist_head" || n == "rb_node";
}
static std::string key(DIType *t, unsigned depth = 0) {
  t = strip(t); if (!t || depth > 8) return "unknown";
  if (auto *d = dyn_cast<DIDerivedType>(t))
    if (d->getTag() == dwarf::DW_TAG_pointer_type && d->getSizeInBits() == 64)
      return "*" + key(d->getBaseType(), depth + 1);
  if (auto *c = dyn_cast<DICompositeType>(t))
    if (c->getTag() == dwarf::DW_TAG_structure_type) return "struct:" + c->getName().str();
  if (auto *b = dyn_cast<DIBasicType>(t))
    return "int:" + std::to_string(b->getSizeInBits()) + ":" + std::to_string(b->getEncoding());
  return "unknown";
}
static std::string key(const ebpfos::BTF &b, unsigned id, unsigned depth = 0) {
  auto *t = b.type(b.strip(id)); if (!t || depth > 8) return "unknown";
  if (btf_is_ptr(t)) return "*" + key(b, t->type, depth + 1);
  if (btf_is_struct(t)) return "struct:" + b.name(b.strip(id));
  if (btf_is_int(t)) {
    unsigned encoding = btf_int_encoding(t) & BTF_INT_BOOL ? dwarf::DW_ATE_boolean :
                        btf_int_encoding(t) & BTF_INT_SIGNED ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned;
    return "int:" + std::to_string(t->size * 8) + ":" + std::to_string(encoding);
  }
  return "unknown";
}
static bool checkedRecord(DICompositeType *c, const ebpfos::BTF &b) {
  if (!c || c->getName().empty() || c->isForwardDecl()) return false;
  std::vector<DIDerivedType *> members;
  for (auto *n : c->getElements()) {
    auto *d = dyn_cast<DIDerivedType>(n);
    if (!d || d->getTag() != dwarf::DW_TAG_member || d->isBitField()) return false;
    members.push_back(d);
  }
  auto ids = b.find(BTF_KIND_STRUCT, c->getName());
  if (ids.empty()) return false;
  // All source BTF records with this name must agree; no name-only fallback.
  for (auto id : ids) {
    auto *t = b.type(id);
    if (t->size * 8 != c->getSizeInBits() || btf_vlen(t) != members.size()) return false;
    for (unsigned i = 0; i < members.size(); ++i) {
      auto *d = members[i]; const auto &m = btf_members(t)[i];
      if (btf_member_bitfield_size(t, i) || btf_member_bit_offset(t, i) != d->getOffsetInBits() ||
          btf__resolve_size(b.data, m.type) * 8 != int64_t(d->getSizeInBits()) ||
          StringRef(btf__name_by_offset(b.data, m.name_off)) != d->getName() ||
          key(d->getBaseType()) == "unknown" || key(d->getBaseType()) != key(b, m.type)) return false;
    }
  }
  return true;
}
struct Field { std::string record, member, memberType; };
static Field fieldAt(DIType *type, uint64_t offset, uint64_t bytes,
                     const ebpfos::BTF &b, unsigned depth = 0) {
  auto *c = dyn_cast_or_null<DICompositeType>(strip(type));
  if (!c || depth > 12 || c->getTag() != dwarf::DW_TAG_structure_type || c->isForwardDecl() ||
      offset * 8 >= c->getSizeInBits() || bytes * 8 > c->getSizeInBits() - offset * 8) return {};
  for (auto *n : c->getElements()) {
    auto *m = dyn_cast<DIDerivedType>(n);
    if (!m || m->getTag() != dwarf::DW_TAG_member || m->isBitField() ||
        m->getOffsetInBits() % 8 || m->getSizeInBits() % 8) continue;
    uint64_t start = m->getOffsetInBits() / 8, width = m->getSizeInBits() / 8;
    if (offset < start || offset - start >= width || bytes > width - (offset - start)) continue;
    if (target(c->getName())) {
      if (offset != start || bytes != width || !checkedRecord(c, b)) return {};
      return {c->getName().str(), m->getName().str(), key(m->getBaseType())};
    }
    auto nested = fieldAt(m->getBaseType(), offset - start, bytes, b, depth + 1);
    if (!nested.record.empty()) return nested;
    if (offset == start && bytes == width && checkedRecord(c, b))
      return {c->getName().str(), m->getName().str(), key(m->getBaseType())};
    return {};
  }
  return {};
}
struct Claim { DbgValueInst *instruction; DILocalVariable *variable; };
static bool inFrame(const Claim &c, Instruction &store) {
  auto *decl = c.variable->getScope()->getSubprogram();
  auto *dl = c.instruction->getDebugLoc().get();
  if (!decl || !dl) return false;
  for (auto *loc = store.getDebugLoc().get(); loc; loc = loc->getInlinedAt())
    if (loc->getScope()->getSubprogram() == decl && loc->getInlinedAt() == dl->getInlinedAt()) return true;
  return false;
}
static std::string valueText(Value *v, ModuleSlotTracker &slots) {
  std::string s; raw_string_ostream o(s); v->printAsOperand(o, false, slots); return o.str();
}
static std::vector<std::string> split(const std::string &s, char delim) {
  std::vector<std::string> out; std::stringstream f(s); std::string part;
  while (std::getline(f, part, delim)) out.push_back(part); return out;
}
int main(int argc, char **argv) {
  if (argc != 6) { errs() << "IR BTF selected-sites.csv output.tsv claims.tsv\n"; return 2; }
  ebpfos::BTF b(argv[2]); if (!b.data) { errs() << b.error; return 3; }
  LLVMContext context; SMDiagnostic error;
  // Read the linked module in place once; analyze only selected functions.
  // Eager decoding avoids repeated lazy debug metadata work in this image.
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 4; }
  // Printing every claim with a fresh tracker repeatedly visits module metadata.
  // IR stays unchanged, so reuse LLVM's tracker across all diagnostic operands.
  ModuleSlotTracker slots(module.get());
  std::ifstream input(argv[3]); std::string line; std::getline(input, line);
  std::map<std::string, std::map<unsigned, std::vector<std::string>>> sites;
  while (std::getline(input, line)) {
    auto cols = split(line, ','); if (cols.size() != 10) return 5;
    if (!sites[cols[0]].emplace(std::stoul(cols[1]), cols).second) return 6;
  }
  std::ofstream output(argv[4]), detail(argv[5]);
  output << "function\tinstruction\told_type\told_field\told_binding\tverdict\trecovered_type\trecovered_field\tmember_type\tidentities\tevidence\tfile\tline\n";
  detail << "function\tinstruction\tbase\tvariable\tscope\tsource_type\toffset\tstatus\trecord\tfield\n";
  uint64_t total = 0, recovered = 0, outside = 0, conflicts = 0, unsupported = 0;
  for (auto &[name, selected] : sites) {
    auto *f = module->getFunction(name); if (!f || f->isDeclaration()) return 7;
    if (auto e = f->materialize()) { logAllUnhandledErrors(std::move(e), errs()); return 8; }
    slots.incorporateFunction(*f);
    DominatorTree dominance(*f); std::map<Value *, std::vector<Claim>> claims;
    std::map<Value *, std::vector<Claim>> expressions;
    for (auto &i : instructions(f)) if (auto *d = dyn_cast<DbgValueInst>(&i)) {
      if (d->getNumVariableLocationOps() != 1) { ++unsupported; continue; }
      auto *v = d->getValue(); if (!v || !v->getType()->isPointerTy() || isa<UndefValue>(v) || isa<PoisonValue>(v)) continue;
      Claim c{d, d->getVariable()};
      if (d->getExpression()->getElements().empty()) claims[v].push_back(c);
      else { expressions[v].push_back(c); ++unsupported; }
    }
    unsigned ordinal = 0, seen = 0;
    for (auto &i : instructions(f)) {
      auto it = selected.find(ordinal++); if (it == selected.end()) continue;
      ++seen; ++total; auto &old = it->second;
      auto *s = dyn_cast<StoreInst>(&i); if (!s) return 9;
      Value *v = s->getPointerOperand(); int64_t offset = 0;
      auto width = module->getDataLayout().getTypeStoreSize(s->getValueOperand()->getType());
      if (width.isScalable()) return 10;
      std::map<std::string, Field> identities; std::set<std::string> evidence;
      unsigned expr = 0, outOfFrame = 0, notDominating = 0, missing = 0;
      SmallPtrSet<Value *, 16> path;
      while (v && path.insert(v).second) {
        for (auto &c : expressions[v]) if (inFrame(c, i) && dominance.dominates(c.instruction, &i)) {
          ++expr; detail << name << '\t' << old[1] << '\t' << valueText(v, slots) << '\t'
               << c.variable->getName().str() << '\t' << c.variable->getScope()->getSubprogram()->getName().str()
               << '\t' << key(c.variable->getType()) << '\t' << offset << "\tunsupported_expression\t\t\n";
        }
        for (auto &c : claims[v]) {
          if (!inFrame(c, i)) { ++outOfFrame; continue; }
          if (!dominance.dominates(c.instruction, &i)) { ++notDominating; continue; }
          auto *p = dyn_cast_or_null<DIDerivedType>(strip(c.variable->getType()));
          Field field;
          if (p && p->getTag() == dwarf::DW_TAG_pointer_type && p->getSizeInBits() == 64 && offset >= 0)
            field = fieldAt(p->getBaseType(), offset, width.getFixedValue(), b);
          detail << name << '\t' << old[1] << '\t' << valueText(v, slots) << '\t' << c.variable->getName().str()
                 << '\t' << c.variable->getScope()->getSubprogram()->getName().str() << '\t' << key(c.variable->getType())
                 << '\t' << offset << '\t' << (field.record.empty() ? "no_exact_target_field" : "matched")
                 << '\t' << field.record << '\t' << field.member << '\n';
          if (field.record.empty()) { ++missing; continue; }
          std::string identity = field.record + "." + field.member;
          identities.emplace(identity, field);
          evidence.insert(c.variable->getName().str() + "@" + c.variable->getScope()->getSubprogram()->getName().str());
        }
        // Keep every intermediate value: flattening GEPs could lose a dbg.value.
        if (auto *g = dyn_cast<GEPOperator>(v)) {
          APInt delta(64, 0);
          if (!g->accumulateConstantOffset(module->getDataLayout(), delta)) break;
          int64_t result;
          if (__builtin_add_overflow(offset, delta.getSExtValue(), &result)) break;
          offset = result; v = g->getPointerOperand();
        } else if (auto *c = dyn_cast<BitCastOperator>(v)) v = c->getOperand(0);
        else break; // No invented PHI, integer-address, load or allocation root.
      }
      std::string verdict = identities.empty() ? "unavailable" : identities.size() > 1 ? "conflict" : "recovered_candidate";
      Field field = identities.size() == 1 ? identities.begin()->second : Field{};
      if (!field.record.empty() && !target(field.record)) verdict = "outside_target_candidate";
      recovered += verdict == "recovered_candidate"; outside += verdict == "outside_target_candidate";
      conflicts += identities.size() > 1;
      std::string keys, why;
      for (auto &[k, unused] : identities) { if (!keys.empty()) keys += ';'; keys += k; }
      for (auto &e : evidence) { if (!why.empty()) why += ';'; why += e; }
      why += "|expressions=" + std::to_string(expr) + ";other_frames=" + std::to_string(outOfFrame) +
             ";not_dominating=" + std::to_string(notDominating) + ";no_field=" + std::to_string(missing);
      output << name << '\t' << old[1] << '\t' << old[2] << '\t' << old[3] << '\t' << old[6]
             << '\t' << verdict << '\t' << field.record << '\t' << field.member << '\t' << field.memberType
             << '\t' << keys << '\t' << why << '\t' << old[8] << '\t' << old[9] << '\n';
    }
    if (seen != selected.size()) return 11;
  }
  outs() << "HOST_DIAGNOSTIC functions=" << sites.size() << " stores=" << total << " recovered_candidates="
         << recovered << " outside_target_candidates=" << outside << " conflicts=" << conflicts
         << " unsupported_debug_expressions=" << unsupported << '\n';
  return 0;
}
