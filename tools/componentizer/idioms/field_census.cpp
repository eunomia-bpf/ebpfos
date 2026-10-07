// SPDX-License-Identifier: GPL-2.0-only
// Read-only source write inventory. BTF names fields; it grants no authority.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <map>
#include <optional>
#include <set>
using namespace llvm;

struct Field { unsigned record, member; std::string name; };
class SourceTypes {
  btf *types;
  std::map<std::pair<unsigned,std::string>,std::vector<unsigned>> names;
public:
  explicit SourceTypes(btf *input) : types(input) {
    for (unsigned id=1;id<btf__type_cnt(types);++id) {
      auto *type=btf__type_by_id(types,id);
      if (btf_is_func(type) || btf_is_var(type))
        names[{btf_kind(type),btf__name_by_offset(types,type->name_off)}].push_back(id);
    }
  }
  unsigned strip(unsigned id) const {
    while (auto *type=btf__type_by_id(types,id)) {
      if (!btf_is_mod(type) && !btf_is_typedef(type) && !btf_is_type_tag(type)) break;
      id=type->type;
    }
    return id;
  }
  const btf_type *type(unsigned id) const { return btf__type_by_id(types,strip(id)); }
  unsigned unique(unsigned kind,StringRef name) const {
    auto found=names.find({kind,name.str()});
    return found!=names.end() && found->second.size()==1 ? found->second.front() : 0;
  }
  const btf_type *signature(const Function &function) const {
    unsigned id=unique(BTF_KIND_FUNC,function.getName());
    auto *fn=type(id);
    auto *proto=fn && btf_is_func(fn) ? type(fn->type) : nullptr;
    return proto && btf_is_func_proto(proto) && btf_vlen(proto)==function.arg_size() ? proto : nullptr;
  }
  unsigned object(const Value *base,const btf_type *proto) const {
    if (auto *argument=dyn_cast<Argument>(base)) {
      auto *parameter=proto ? type(btf_params(proto)[argument->getArgNo()].type) : nullptr;
      return parameter && btf_is_ptr(parameter) ? strip(parameter->type) : 0;
    }
    if (auto *global=dyn_cast<GlobalVariable>(base)) {
      unsigned id=unique(BTF_KIND_VAR,global->getName());
      auto *variable=type(id);
      return variable && btf_is_var(variable) ? strip(variable->type) : 0;
    }
    return 0;
  }
  std::optional<Field> field(unsigned id,uint64_t offset,uint64_t bytes,unsigned depth=0) const {
    if (depth>16) return {};
    id=strip(id);
    auto *record=type(id);
    if (!record) return {};
    if (btf_is_array(record)) {
      auto *array=btf_array(record);
      auto size=btf__resolve_size(types,array->type);
      if (size<=0 || offset/size>=array->nelems || bytes>uint64_t(size)-offset%size) return {};
      return field(array->type,offset%size,bytes,depth+1);
    }
    // Union alternatives and bitfield updates are intentionally ambiguous.
    if (!btf_is_struct(record)) return {};
    for (unsigned index=0;index<btf_vlen(record);++index) {
      auto member=btf_members(record)[index];
      if (btf_member_bitfield_size(record,index) || btf_member_bit_offset(record,index)%8) continue;
      uint64_t start=btf_member_bit_offset(record,index)/8;
      auto size=btf__resolve_size(types,member.type);
      if (size<=0 || offset<start || offset-start>=uint64_t(size) || bytes>uint64_t(size)-(offset-start)) continue;
      auto *nested=type(member.type);
      if (!nested) continue;
      if (btf_is_struct(nested) || btf_is_array(nested)) return field(member.type,offset-start,bytes,depth+1);
      if (btf_is_union(nested) || offset!=start || bytes!=uint64_t(size)) return {};
      std::string name=btf__name_by_offset(types,record->name_off);
      return Field{id,index,"struct "+name+"."+btf__name_by_offset(types,member.name_off)};
    }
    return {};
  }
};

int main(int argc,char **argv) {
  if (argc!=4) { errs()<<"usage: field-census ORIGINAL.bc SOURCE-BTF-ELF OUTPUT.json\n"; return 1; }
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) { error.print(argv[0],errs()); return 1; }
  btf *btf=btf__parse(argv[2],nullptr);
  if (!btf || libbpf_get_error(btf)) { errs()<<"cannot read source BTF\n"; return 1; }
  SourceTypes source(btf);
  const DataLayout &layout=module->getDataLayout();
  json::Array functions;
  uint64_t total=0,mapped=0,stack=0,unknown=0;
  for (Function &function:*module) {
    if (function.isDeclaration()) continue;
    const auto *signature=source.signature(function);
    std::map<std::string,Field> fields;
    std::map<std::string,unsigned> reasons;
    unsigned sites=0,known=0,privateStack=0;
    for (Instruction &instruction:instructions(function)) {
      Value *destination=nullptr;
      Type *valueType=nullptr;
      std::optional<uint64_t> bytes;
      if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        destination=store->getPointerOperand(); valueType=store->getValueOperand()->getType();
      } else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
        destination=atomic->getPointerOperand(); valueType=atomic->getValOperand()->getType();
      } else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
        destination=atomic->getPointerOperand(); valueType=atomic->getNewValOperand()->getType();
      } else if (auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
        destination=memory->getDest();
        if (auto *length=dyn_cast<ConstantInt>(memory->getLength()); length && length->getValue().getActiveBits()<=64)
          bytes=length->getZExtValue();
      }
      if (!destination) continue;
      ++sites;
      if (isa<AllocaInst>(getUnderlyingObject(destination))) { ++privateStack; continue; }
      if (valueType) {
        auto size=layout.getTypeStoreSize(valueType);
        if (!size.isScalable()) bytes=size.getFixedValue();
      }
      if (!bytes || !*bytes) { ++reasons["unknown_or_empty_extent"]; continue; }
      int64_t offset=0;
      auto *base=GetPointerBaseWithConstantOffset(destination,offset,layout);
      base=base->stripPointerCastsAndAliases();
      unsigned object=source.object(base,signature);
      if (!object) { ++reasons["no_unique_btf_root_or_constant_offset"]; continue; }
      auto found=offset>=0 ? source.field(object,offset,*bytes) : std::nullopt;
      if (!found) { ++reasons["no_exact_field_span_or_union"]; continue; }
      fields[std::to_string(found->record)+":"+std::to_string(found->member)]=*found;
      ++known;
    }
    json::Array declarations;
    for (const auto &[key,field]:fields)
      declarations.push_back(json::Object{{"identity",key},{"name",field.name},
        {"btf_record",field.record},{"member_index",field.member}});
    json::Object unresolved;
    for (const auto &[reason,count]:reasons) unresolved[reason]=count;
    functions.push_back(json::Object{{"function",function.getName()}, {"fields",std::move(declarations)},
      {"write_sites",sites},{"mapped_sites",known},{"stack_sites",privateStack},
      {"unresolved",std::move(unresolved)}});
    total+=sites; mapped+=known; stack+=privateStack; unknown+=sites-known-privateStack;
  }
  std::error_code io;
  raw_fd_ostream output(argv[3],io);
  if (io) { errs()<<io.message(); btf__free(btf); return 1; }
  output<<formatv("{0:2}\n",json::Value(json::Object{{"schema",1},{"functions",std::move(functions)},
    {"write_sites",(int64_t)total},{"mapped_sites",(int64_t)mapped},{"stack_sites",(int64_t)stack},
    {"unresolved_sites",(int64_t)unknown},
    {"scope","Exact declared field spans through unique source-BTF function arguments and named globals; no union, bitfield, dynamic-offset or pointer-flow inference. Assembly-output writes are outside this census."}}));
  btf__free(btf);
}
