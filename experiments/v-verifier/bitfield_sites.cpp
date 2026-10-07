// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only: source integer accesses overlapping BTF bitfields.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <map>
#include <optional>
#include <set>
using namespace llvm;
struct View { unsigned type; int64_t offset; };
class Types {
  btf *types;
  const DataLayout &layout;
  std::map<std::string, std::vector<unsigned>> functions;
  std::map<std::string, std::vector<unsigned>> records;
public:
  Types(btf *types, const DataLayout &layout) : types(types), layout(layout) {
    for (unsigned id=1; id<btf__type_cnt(types); ++id) {
      auto *t=btf__type_by_id(types,id);
      if (btf_is_func(t)) functions[btf__name_by_offset(types,t->name_off)].push_back(id);
      if (btf_is_struct(t)) records[btf__name_by_offset(types,t->name_off)].push_back(id);
    }
  }
  unsigned strip(unsigned id) const {
    while (auto *t=btf__type_by_id(types,id)) {
      if (!btf_is_mod(t) && !btf_is_typedef(t) && !btf_is_type_tag(t)) break;
      id=t->type;
    }
    return id;
  }
  const btf_type *type(unsigned id) const { return btf__type_by_id(types,strip(id)); }
  const btf_type *signature(const Function *f) const {
    auto found=functions.find(f->getName().str());
    if (found==functions.end() || found->second.size()!=1) return nullptr;
    auto *p=type(type(found->second[0])->type);
    return p && btf_is_func_proto(p) && btf_vlen(p)==f->arg_size() ? p : nullptr;
  }
  std::optional<View> pointee(unsigned id) const {
    auto *t=type(id);
    if (!t || !btf_is_ptr(t)) return {};
    return View{strip(t->type),0};
  }
  unsigned member(unsigned id, int64_t offset, unsigned depth=0) const {
    auto *t=type(id);
    if (depth>16 || offset<0 || !t || !btf_is_struct(t)) return 0;
    for (unsigned i=0; i<btf_vlen(t); ++i) {
      if (btf_member_bitfield_size(t,i) || btf_member_bit_offset(t,i)%8) continue;
      auto m=btf_members(t)[i];
      int64_t start=btf_member_bit_offset(t,i)/8, size=btf__resolve_size(types,m.type);
      if (size<=0 || offset<start || offset-start>=size) continue;
      if (offset==start && pointee(m.type)) return m.type;
      if (auto nested=member(m.type,offset-start,depth+1)) return nested;
    }
    return 0;
  }
  std::optional<View> view(const Value *v, unsigned depth=0) const {
    if (depth>24) return {};
    // A source GEP retains the C record even after a void* field load. This
    // is a candidate annotation only, never allocation/lifetime authority.
    if (auto *gep=dyn_cast<GEPOperator>(v)) {
      auto *record=dyn_cast<StructType>(gep->getSourceElementType());
      if (record && record->hasName() && record->isSized()) {
        StringRef name=record->getName();
        if (name.consume_front("struct.")) {
          auto found=records.find(name.str());
          unsigned id=found!=records.end() && found->second.size()==1 ? found->second[0] : 0;
          auto size=layout.getTypeAllocSize(record);
          APInt offset(layout.getIndexTypeSizeInBits(gep->getType()),0);
          if (id>0 && !size.isScalable() &&
              btf__resolve_size(types,id)==int64_t(size.getFixedValue()) &&
              gep->accumulateConstantOffset(layout,offset))
            return View{unsigned(id),offset.getSExtValue()};
        }
      }
    }
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(v,offset,layout);
    if (offset || base!=v) {
      auto found=view(base,depth+1);
      if (found) found->offset+=offset;
      return found;
    }
    if (auto *a=dyn_cast<Argument>(v)) {
      auto *p=signature(a->getParent());
      return p ? pointee(btf_params(p)[a->getArgNo()].type) : std::nullopt;
    }
    if (auto *l=dyn_cast<LoadInst>(v); l && l->getType()->isPointerTy()) {
      auto found=view(l->getPointerOperand(),depth+1);
      return found ? pointee(member(found->type,found->offset)) : std::nullopt;
    }
    return {};
  }
  void overlaps(unsigned id, uint64_t bit, uint64_t width, std::string path,
                std::vector<std::string> &out, unsigned depth=0) const {
    auto *t=type(id);
    if (depth>16 || !t || !btf_is_struct(t)) return;
    uint64_t extent=uint64_t(t->size)*8;
    if (bit>=extent || width>extent-bit) return;
    if (path.empty()) path=btf__name_by_offset(types,t->name_off);
    for (unsigned i=0; i<btf_vlen(t); ++i) {
      auto m=btf_members(t)[i];
      uint64_t start=btf_member_bit_offset(t,i), bits=btf_member_bitfield_size(t,i);
      std::string name=path+"."+btf__name_by_offset(types,m.name_off);
      if (bits && bit<=start && start+bits<=bit+width)
        out.push_back(name+":"+std::to_string(start)+":"+std::to_string(bits));
      if (!bits && bit>=start) overlaps(m.type,bit-start,width,name,out,depth+1);
    }
  }
};
int main(int argc,char **argv) {
  bool writes=argc==5 && StringRef(argv[4])=="--include-stores";
  if (argc!=4 && !writes) {
    errs()<<"usage: bitfield-sites ORIGINAL.bc SOURCE-BTF COHORT.tsv [--include-stores]\n";
    return 1;
  }
  std::set<std::string> cohort;
  std::ifstream input(argv[3]); std::string row;
  if (!input) { errs()<<"cannot read cohort\n"; return 1; }
  while (std::getline(input,row)) cohort.insert(row.substr(0,row.find('\t')));
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) { error.print(argv[0],errs()); return 1; }
  auto *btf=btf__parse(argv[2],nullptr);
  if (!btf || libbpf_get_error(btf)) return 1;
  Types types(btf,module->getDataLayout());
  ModuleSlotTracker slots(module.get());
  outs()<<"function\tinstructions\tcalls\tbyte_offset\t"
        <<(writes ? "storage_bits\taccess" : "load_bits")<<"\tcontained_bitfields\n";
  for (Function &f:*module) {
    if (!cohort.count(f.getName().str()) || f.isDeclaration()) continue;
    slots.incorporateFunction(f);
    unsigned count=0; std::set<std::string> calls;
    for (Instruction &i:instructions(f)) {
      ++count;
      if (auto *c=dyn_cast<CallBase>(&i)) {
        if (c->isInlineAsm()) calls.insert("ASM");
        else if (auto *callee=c->getCalledFunction()) {
          if (!callee->isIntrinsic()) calls.insert(callee->getName().str());
        } else calls.insert("INDIRECT");
      }
    }
    for (Instruction &i:instructions(f)) {
      auto *l=dyn_cast<LoadInst>(&i);
      auto *s=writes ? dyn_cast<StoreInst>(&i) : nullptr;
      if (!l && !s) continue;
      Type *storage=l ? l->getType() : s->getValueOperand()->getType();
      if (!storage->isIntegerTy()) continue;
      auto found=types.view(l ? l->getPointerOperand() : s->getPointerOperand());
      if (!found || found->offset<0) continue;
      unsigned bits=storage->getIntegerBitWidth();
      std::vector<std::string> fields;
      types.overlaps(found->type,found->offset*8,bits,"",fields);
      if (fields.empty()) continue;
      outs()<<f.getName()<<'\t'<<count<<'\t';
      for (auto &c:calls) outs()<<c<<',';
      outs()<<'\t'<<found->offset<<'\t'<<bits<<'\t';
      if (writes) outs()<<(l ? "load" : "store")<<'\t';
      for (auto &field:fields) outs()<<field<<',';
      outs()<<'\n';
      errs()<<f.getName()<<":\n";
      i.print(errs(),slots); errs()<<'\n';
      for (const User *user:i.users()) { user->print(errs(),slots); errs()<<'\n'; }
    }
  }
  btf__free(btf);
}
