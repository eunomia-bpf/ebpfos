// SPDX-License-Identifier: GPL-2.0-only
// Read-only canonical writer accounting. Unknowns are never non-null proofs.
#include "writer_bindings.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include <fstream>
using namespace llvm;
static std::set<std::string> targets{"list_head","hlist_node","hlist_head","rb_node"};
struct Slot { std::string type,field; };
static Slot slot(const ebpfos::BTF &btf,unsigned id,uint64_t off,unsigned bytes,
                 std::set<unsigned> &seen) {
  id=btf.strip(id);auto *t=btf.type(id);
  if (!t || !seen.insert(id).second) return {};
  Slot result;
  if (btf_is_struct(t)) {
    for (unsigned i=0;i<btf_vlen(t);++i) {
      auto m=btf_members(t)[i];uint64_t start=btf_member_bit_offset(t,i)/8;
      int64_t size=btf__resolve_size(btf.data,m.type);
      if (size<=0 || off<start || off-start>=uint64_t(size) || bytes>uint64_t(size)-(off-start)) continue;
      if (targets.count(btf.name(id)) && off==start && bytes==uint64_t(size) && !btf_member_bitfield_size(t,i))
        result={btf.name(id),btf__name_by_offset(btf.data,m.name_off)};
      else result=slot(btf,m.type,off-start,bytes,seen);
      break;
    }
  } else if (btf_is_array(t)) {
    auto *a=btf_array(t);int64_t size=btf__resolve_size(btf.data,a->type);
    if (size>0 && off/size<a->nelems && bytes<=uint64_t(size)-off%size)
      result=slot(btf,a->type,off%size,bytes,seen);
  }
  seen.erase(id);return result;
}
static std::string phase(StringRef names) {
  if (names.contains("list_sort") || names.contains("merge_final") || names.contains("lib/list_sort.c")) return "exclusive_sort";
  if (names.contains("INIT_LIST_HEAD") || names.contains("INIT_HLIST") || names.contains("RB_CLEAR_NODE")) return "construction";
  if (names.contains("list_del") || names.contains("hlist_del") || names.contains("__list_del") || names.contains("rb_erase")) return "unlink";
  if (names.contains("list_add") || names.contains("hlist_add") || names.contains("rb_link_node") || names.contains("list_replace") || names.contains("list_splice") || names.contains("list_move")) return "link";
  if (names.contains("rb_set") || names.contains("rb_insert") || names.contains("rb_rotate") || names.contains("__rb_change_child")) return "tree_update";
  return "unclassified";
}
// Source-typed GEPs identify candidate fields when address provenance is lost.
// This is layout evidence only; it grants no BTF trust or store authority.
static Slot irSlot(Value *dest,const ebpfos::BTF &btf,const DataLayout &dl,unsigned bytes,int64_t residual=0) {
  while(auto *gep=dyn_cast<GEPOperator>(dest->stripPointerCasts())) {
    APInt off(dl.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if(!gep->accumulateConstantOffset(dl,off))return {};
    residual+=off.getSExtValue();
    if(auto *record=dyn_cast<StructType>(gep->getSourceElementType());record && record->hasName()) {
      auto name=record->getName();name.consume_front("struct.");
      auto ids=btf.find(BTF_KIND_STRUCT,name);
      if(ids.size()==1 && residual>=0 && storageLayout(record,ids.front(),btf,dl)) {
        std::set<unsigned> seen;auto s=slot(btf,ids.front(),residual,bytes,seen);
        if(!s.type.empty())return s;
      }
    }
    dest=gep->getPointerOperand();
  }
  return {};
}
static std::string valueKind(Value *v,const DataLayout &dl) {
  if (isa<ConstantPointerNull>(v) || (isa<ConstantInt>(v) && cast<ConstantInt>(v)->isZero())) return "null";
  if (auto *expr=dyn_cast<ConstantExpr>(v);expr && expr->getOpcode()==Instruction::IntToPtr) return "integer_address";
  if (isa<IntToPtrInst>(v)) return "integer_address";
  if (v->getType()->isIntegerTy()) return "packed_integer";
  return isKnownNonZero(v,dl)?"nonnull_candidate":"maybe_null";
}
int main(int argc,char **argv) {
  if(argc!=5)return 2;
  LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);
  if(!m){e.print(argv[0],errs());return 3;}
  ebpfos::BTF btf(argv[2]);if(!btf.data){errs()<<btf.error;return 4;}
  std::ofstream rows(argv[3]),counts(argv[4]),audit(std::string(argv[3])+".audit.tsv");
  audit<<"function\tinstruction\tkind\topcode\tbytes\tbtf_root\toffset\treason\n";
  rows<<"function\tinstruction\ttype\tfield\tphase\tvalue\tbinding\tinline_scope\tfile\tline\n";
  std::map<std::string,uint64_t> totals;
  const auto &dl=m->getDataLayout();
  for(Function &f:*m) {
    if(f.isDeclaration() || f.isIntrinsic())continue;
    ++totals["functions"];auto *sig=prototype(f,btf);unsigned ordinal=0;
    for(Instruction &i:instructions(f)) {
      unsigned at=ordinal++;Value *dest=nullptr,*v=nullptr;
      if(auto *s=dyn_cast<StoreInst>(&i)){dest=s->getPointerOperand();v=s->getValueOperand();}
      else if(auto *s=dyn_cast<AtomicCmpXchgInst>(&i)){dest=s->getPointerOperand();v=s->getNewValOperand();}
      else if(auto *s=dyn_cast<AtomicRMWInst>(&i)){dest=s->getPointerOperand();v=s->getValOperand();}
      else if(auto *s=dyn_cast<CallBase>(&i)) {
        if(!s->onlyReadsMemory() && (!s->getCalledFunction() || s->getCalledFunction()->isDeclaration()) && !isa<DbgInfoIntrinsic>(i)) {
          ++totals["opaque_call_events"];
          audit<<f.getName().str()<<'\t'<<at<<"\topaque_call\tcall\t\t0\t\t"<<(s->getCalledFunction()?s->getCalledFunction()->getName().str():"indirect_or_assembly")<<'\n';
        }
        if(auto *bulk=dyn_cast<MemIntrinsic>(&i)) {
          ++totals["bulk_write_sites"];
          auto *len=dyn_cast<ConstantInt>(bulk->getLength());
          // A small range diagnostic, not a source execution cap or proof.
          // Larger/dynamic/partial operations remain unresolved writer events.
          if(!len || len->getZExtValue()>256 || len->getZExtValue()%8) {++totals["bulk_unexpanded_events"];continue;}
          auto *dest=bulk->getRawDest();SmallPtrSet<Value*,32> path;
          auto b=pointerBinding(dest,f,sig,btf,path);unsigned hits=0;
          for(uint64_t offset=0;offset<len->getZExtValue();offset+=8) {
            Slot target;std::set<unsigned> seen;
            if(b.root && b.offset>=0)target=slot(btf,b.root,b.offset+offset,8,seen);
            std::string binding="bulk_btf_layout";
            if(target.type.empty()){target=irSlot(dest,btf,dl,8,offset);binding="bulk_ir_layout_only";}
            if(target.type.empty())continue;
            ++hits;++totals["target_bulk_field_events"];
            std::string scopes=f.getName().str(),scope,file;unsigned line=0;
            for(auto *loc=i.getDebugLoc().get();loc;loc=loc->getInlinedAt()) {
              if(auto *sp=loc->getScope()->getSubprogram()){scopes+="|"+sp->getName().str();if(scope.empty())scope=sp->getName().str();}
              if(file.empty()){file=loc->getFilename().str();line=loc->getLine();}
            }
            std::string kind="bulk_copy";
            if(auto *set=dyn_cast<MemSetInst>(bulk))kind=isa<ConstantInt>(set->getValue()) && cast<ConstantInt>(set->getValue())->isZero()?"bulk_zero":"bulk_bytes";
            rows<<f.getName().str()<<'\t'<<at<<'\t'<<target.type<<'\t'<<target.field<<'\t'<<phase(scopes+"|"+file)<<'\t'<<kind<<'\t'<<binding<<'\t'<<scope<<'\t'<<file<<'\t'<<line<<'\n';
          }
          if(hits)++totals["target_bulk_write_sites"];else ++totals["bulk_without_resolved_target"];
        }
        continue;
      }
      if(!dest)continue;
      ++totals["direct_write_sites"];
      bool stack=isa<AllocaInst>(getUnderlyingObject(dest));
      if(stack)++totals["stack_write_sites"];
      SmallPtrSet<Value*,32> path;Binding b;if(!stack)b=pointerBinding(dest,f,sig,btf,path);
      auto size=dl.getTypeStoreSize(v->getType());
      audit<<f.getName().str()<<'\t'<<at<<"\tdirect_write\t"<<i.getOpcodeName()<<'\t';
      if(!size.isScalable())audit<<size.getFixedValue();
      audit<<'\t'<<b.root<<'\t'<<b.offset<<'\t'<<(stack?"stack_layout_unproved":b.reason)<<'\n';
      bool resolved=b.root && b.offset>=0 && !size.isScalable();
      if(resolved)++totals["layout_resolved_direct_writes"];
      else if(!stack)++totals["unresolved_direct_writes"];
      if(size.isScalable())continue;
      std::set<unsigned> seen;Slot s;if(resolved)s=slot(btf,b.root,b.offset,size.getFixedValue(),seen);
      std::string binding="btf_layout";
      if(s.type.empty()) {
        if(resolved)++totals["btf_spans_without_single_target"];
        s=irSlot(dest,btf,dl,size.getFixedValue());binding=stack?"stack_ir_layout":"ir_layout_only";
        if(!s.type.empty())++totals[stack?"stack_target_candidates":"ir_target_candidates"];
      } else ++totals["btf_target_write_sites"];
      if(s.type.empty())continue;
      std::string scopes=f.getName().str(),file,scope;unsigned line=0;
      for(auto *loc=i.getDebugLoc().get();loc;loc=loc->getInlinedAt()) {
        auto *sp=loc->getScope()->getSubprogram();
        if(sp){scopes+="|"+sp->getName().str();if(scope.empty())scope=sp->getName().str();}
        if(file.empty()){file=loc->getFilename().str();line=loc->getLine();}
      }
      auto kind=valueKind(v,dl),p=phase(scopes+"|"+file);
      // Linux poison is a literal address, not a verified live pointee.
      if(kind=="integer_address") {
        Value *bits=nullptr;
        if(auto *x=dyn_cast<ConstantExpr>(v))bits=x->getOperand(0);
        if(auto *x=dyn_cast<IntToPtrInst>(v))bits=x->getOperand(0);
        if(auto *k=dyn_cast_or_null<ConstantInt>(bits);k && (k->getZExtValue()==0xdead000000000100ULL || k->getZExtValue()==0xdead000000000122ULL || k->getZExtValue()==0x100 || k->getZExtValue()==0x122))p="poison";
      }
      ++totals["target_write_sites"];
      rows<<f.getName().str()<<'\t'<<at<<'\t'<<s.type<<'\t'<<s.field<<'\t'<<p<<'\t'<<kind<<'\t'<<binding<<'\t'<<scope<<'\t'<<file<<'\t'<<line<<'\n';
    }
  }
  // Every original initializer leaf is examined, including implicit zeros.
  for(GlobalVariable &g:m->globals()) {
    if(!g.hasInitializer()) {
      if(!g.isConstant()){++totals["external_global_events"];audit<<g.getName().str()<<"\t-1\texternal_global\t\t\t0\t\texternal_initialization\n";}continue;
    }
    auto ids=btf.find(BTF_KIND_VAR,g.getName());
    if(ids.size()!=1 || !storageLayout(g.getValueType(),btf.type(ids.front())->type,btf,dl)) {
      if(!g.isConstant()){++totals["unresolved_mutable_initializer_events"];audit<<g.getName().str()<<"\t-1\tunresolved_initializer\t\t\t0\t\tunmatched_layout\n";}continue;
    }
    unsigned root=btf.strip(btf.type(ids.front())->type);
    auto visit=[&](auto &&self,Constant *v,Type *t,uint64_t off)->void {
      if(t->isPointerTy() || t->isIntegerTy()) {
        std::set<unsigned> seen;auto s=slot(btf,root,off,dl.getTypeStoreSize(t).getFixedValue(),seen);
        if(!s.type.empty()) {
          ++totals["target_initializer_slots"];
          rows<<g.getName().str()<<"\t-1\t"<<s.type<<'\t'<<s.field<<"\tinitializer\t"<<valueKind(v,dl)<<"\tinitializer_layout\t\t\t0\n";
        }
      } else if(auto *r=dyn_cast<StructType>(t)) {
        if(!r->isOpaque())for(unsigned i=0;i<r->getNumElements();++i)
          if(auto *el=v->getAggregateElement(i))self(self,el,r->getElementType(i),off+dl.getStructLayout(r)->getElementOffset(i));
      } else if(auto *a=dyn_cast<ArrayType>(t)) {
        for(unsigned i=0;i<a->getNumElements();++i)if(auto *el=v->getAggregateElement(i))self(self,el,a->getElementType(),off+i*dl.getTypeAllocSize(a->getElementType()).getFixedValue());
      }
    };
    visit(visit,g.getInitializer(),g.getValueType(),0);
  }
  counts<<"kind\tcount\n";for(auto &[k,v]:totals)counts<<k<<'\t'<<v<<'\n';
}
