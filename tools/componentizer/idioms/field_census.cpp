// SPDX-License-Identifier: GPL-2.0-only
// Read-only source access inventory. BTF names fields; it grants no authority.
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
#include <vector>
using namespace llvm;

struct Field { unsigned record, member; std::string name; std::vector<unsigned> layouts; };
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
  std::string recordName(unsigned id) const {
    auto *record=type(id);
    return std::string(btf_is_union(record) ? "union " : "struct ")+
           btf__name_by_offset(types,record->name_off);
  }
  // By-value containment is a layout dependency, even when a function accesses
  // only another field of the containing object. Pointer members are not
  // embedding: their referent's layout does not determine the pointer's span.
  // This graph supplies potential epoch obligations, not live-object roots or
  // a claim that every concrete member edit changes all enclosing layouts.
  json::Object layoutDependencies() const {
    json::Array records,edges,unresolved;
    for (unsigned id=1;id<btf__type_cnt(types);++id) {
      auto *record=btf__type_by_id(types,id);
      if (!btf_is_struct(record) && !btf_is_union(record)) continue;
      records.push_back(json::Object{{"btf_record",id},{"name",recordName(id)},
        {"kind",btf_is_union(record) ? "union" : "struct"},{"bytes",record->size}});
      for (unsigned index=0;index<btf_vlen(record);++index) {
        const auto &member=btf_members(record)[index];
        unsigned contained=strip(member.type);
        auto *child=type(contained);
        json::Array dimensions;
        std::set<unsigned> seen;
        while (child && btf_is_array(child) && seen.insert(contained).second) {
          auto *array=btf_array(child);
          dimensions.push_back(array->nelems);
          contained=strip(array->type); child=type(contained);
        }
        if (!child || btf_is_array(child)) {
          unresolved.push_back(json::Object{{"container",id},{"member_index",index}});
          continue;
        }
        if (!btf_is_struct(child) && !btf_is_union(child)) continue;
        edges.push_back(json::Object{{"container",id},{"contained",contained},
          {"member_index",index},{"member_name",btf__name_by_offset(types,member.name_off)},
          {"bit_offset",btf_member_bit_offset(record,index)},
          {"array_dimensions",std::move(dimensions)}});
      }
    }
    return json::Object{{"records",std::move(records)},{"edges",std::move(edges)},
      {"unresolved_members",std::move(unresolved)},
      {"scope","Declared by-value struct/union member containment, through typedefs/modifiers and nested arrays including zero-extent flexible arrays. Pointer edges are excluded. Potential enclosing layout-version obligations, not concrete change impact, object identity, field authority or complete function/layout user sets."}};
  }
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
  bool isCodePointer(unsigned id) const {
    auto *pointer=type(id);
    auto *target=pointer && btf_is_ptr(pointer) ? type(pointer->type) : nullptr;
    return target && btf_is_func_proto(target);
  }
  bool isCodeField(const Field &field) const {
    return isCodePointer(btf_members(type(field.record))[field.member].type);
  }
  unsigned object(const Value *base,const btf_type *proto,const DataLayout &layout) const {
    unsigned budget=64;
    return objectFlow(base,proto,layout,0,budget);
  }
  unsigned objectFlow(const Value *base,const btf_type *proto,const DataLayout &layout,
                      unsigned depth,unsigned &budget) const {
    if (depth>16 || !budget) return 0;
    --budget;
    // Only a nominal declaration common to every incoming pointer survives.
    // Interior offsets, cycles, null/undef and unknown alternatives stay unknown;
    // common layout is not common object identity, bounds or pointer authority.
    auto sameInputs=[&](ArrayRef<const Value *> inputs) -> unsigned {
      unsigned common=0;
      for (const Value *input:inputs) {
        int64_t offset=0;
        auto *origin=GetPointerBaseWithConstantOffset(input,offset,layout)
                       ->stripPointerCastsAndAliases();
        if (offset) return 0;
        unsigned id=objectFlow(origin,proto,layout,depth+1,budget);
        if (!id || (common && common!=id)) return 0;
        common=id;
      }
      return common;
    };
    if (auto *select=dyn_cast<SelectInst>(base))
      return sameInputs({select->getTrueValue(),select->getFalseValue()});
    if (auto *phi=dyn_cast<PHINode>(base)) {
      SmallVector<const Value *,4> inputs;
      for (Value *input:phi->incoming_values()) inputs.push_back(input);
      return sameInputs(inputs);
    }
    if (auto *argument=dyn_cast<Argument>(base)) {
      auto *parameter=proto ? type(btf_params(proto)[argument->getArgNo()].type) : nullptr;
      return parameter && btf_is_ptr(parameter) ? strip(parameter->type) : 0;
    }
    if (auto *global=dyn_cast<GlobalVariable>(base)) {
      unsigned id=unique(BTF_KIND_VAR,global->getName());
      auto *variable=type(id);
      return variable && btf_is_var(variable) ? strip(variable->type) : 0;
    }
    // A direct callee's source declaration supplies a nominal return layout,
    // even when LLVM folded its struct spelling. It proves no object identity,
    // nullability, bounds, ownership or lifetime. Do not guess void* payloads
    // or reinterpret an ABI-erased/indirect call as this declaration.
    if (auto *call=dyn_cast<CallBase>(base); call && call->getType()->isPointerTy()) {
      auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
      auto *declared=callee && call->getFunctionType()==callee->getFunctionType()
                        ? signature(*callee) : nullptr;
      auto *result=declared ? type(declared->type) : nullptr;
      return result && btf_is_ptr(result) ? strip(result->type) : 0;
    }
    if (auto *load=dyn_cast<LoadInst>(base); load && load->getType()->isPointerTy()) {
      int64_t offset=0;
      auto *origin=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,layout)
                     ->stripPointerCastsAndAliases();
      unsigned container=objectFlow(origin,proto,layout,depth+1,budget);
      auto member=offset>=0 ? field(container,offset,layout.getTypeStoreSize(load->getType()).getFixedValue())
                            : std::nullopt;
      if (member) {
        auto *pointer=type(btf_members(type(member->record))[member->member].type);
        if (pointer && btf_is_ptr(pointer)) return strip(pointer->type);
      }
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
      if (btf_is_struct(nested) || btf_is_array(nested)) {
        auto found=field(member.type,offset-start,bytes,depth+1);
        if (found) found->layouts.push_back(id);
        return found;
      }
      if (btf_is_union(nested) || offset!=start || bytes!=uint64_t(size)) return {};
      std::string name=btf__name_by_offset(types,record->name_off);
      return Field{id,index,"struct "+name+"."+btf__name_by_offset(types,member.name_off),{id}};
    }
    return {};
  }
  // Nominal address users are update obligations, not exact field accesses.
  // Retain the root struct even for an out-of-range offset: that does not
  // grant bounds or infer a containing object from container-of arithmetic.
  void addressLayouts(unsigned id,int64_t offset,std::set<unsigned> &out,unsigned depth=0) const {
    if (depth>16) return;
    id=strip(id); auto *record=type(id);
    if (!record) return;
    if (btf_is_array(record)) {
      auto *array=btf_array(record); auto size=btf__resolve_size(types,array->type);
      if (offset>=0 && size>0 && uint64_t(offset)/size<array->nelems)
        addressLayouts(array->type,offset%size,out,depth+1);
      return;
    }
    if (!btf_is_struct(record)) return;
    out.insert(id);
    if (offset<0 || uint64_t(offset)>=record->size) return;
    for (unsigned index=0;index<btf_vlen(record);++index) {
      if (btf_member_bitfield_size(record,index) || btf_member_bit_offset(record,index)%8) continue;
      const auto &member=btf_members(record)[index];
      uint64_t start=btf_member_bit_offset(record,index)/8;
      auto size=btf__resolve_size(types,member.type);
      if (size>0 && uint64_t(offset)>=start && uint64_t(offset)-start<uint64_t(size)) {
        addressLayouts(member.type,uint64_t(offset)-start,out,depth+1);
        return;
      }
    }
  }
};

#include "code_references.h"

struct Accesses {
  uint64_t sites=0, mapped=0, stack=0;
  std::map<std::string,Field> fields;
  std::set<unsigned> layouts;
  std::map<std::string,unsigned> reasons;
  void record(Value *pointer,std::optional<uint64_t> bytes,const DataLayout &layout,
              const SourceTypes &source,const btf_type *signature) {
    ++sites;
    if (isa<AllocaInst>(getUnderlyingObject(pointer))) { ++stack; return; }
    if (!bytes || !*bytes) { ++reasons["unknown_or_empty_extent"]; return; }
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(pointer,offset,layout)->stripPointerCastsAndAliases();
    unsigned object=source.object(base,signature,layout);
    if (!object) { ++reasons["no_unique_btf_root_or_constant_offset"]; return; }
    auto found=offset>=0 ? source.field(object,offset,*bytes) : std::nullopt;
    if (!found) { ++reasons["no_exact_field_span_or_union"]; return; }
    fields[std::to_string(found->record)+":"+std::to_string(found->member)]=*found;
    layouts.insert(found->layouts.begin(),found->layouts.end());
    ++mapped;
  }
  json::Array declarations() const {
    json::Array result;
    for (const auto &[key,field]:fields)
      result.push_back(json::Object{{"identity",key},{"name",field.name},
        {"btf_record",field.record},{"member_index",field.member}});
    return result;
  }
  json::Array layoutNames(const SourceTypes &source) const {
    json::Array result;
    for (unsigned id:layouts)
      result.push_back(json::Object{{"btf_record",id},{"name",source.recordName(id)}});
    return result;
  }
  json::Object unresolved() const {
    json::Object result;
    for (const auto &[reason,count]:reasons) result[reason]=count;
    return result;
  }
  void add(const Accesses &other) { sites+=other.sites; mapped+=other.mapped; stack+=other.stack; }
};

struct AddressUses : Accesses {
  json::Array locations;
  void record(Value *pointer,StringRef kind,unsigned ordinal,const DataLayout &layout,
              const SourceTypes &source,const btf_type *signature) {
    ++sites;
    json::Object site{{"instruction",ordinal},{"kind",kind}};
    if (isa<AllocaInst>(getUnderlyingObject(pointer))) {
      ++stack; site["reason"]="alloca_without_source_btf_root";
    } else {
      int64_t offset=0;
      auto *base=GetPointerBaseWithConstantOffset(pointer,offset,layout)->stripPointerCastsAndAliases();
      unsigned object=source.object(base,signature,layout);
      std::set<unsigned> found;
      if (object) source.addressLayouts(object,offset,found);
      if (found.empty()) {
        ++reasons["no_nominal_containing_struct"]; site["reason"]="no_nominal_containing_struct";
      } else {
        ++mapped; layouts.insert(found.begin(),found.end());
        json::Array records; for (unsigned id:found) records.push_back(id);
        site["nominal_layouts"]=std::move(records); site["constant_offset"]=offset;
      }
    }
    locations.push_back(std::move(site));
  }
};

int main(int argc,char **argv) {
  if (argc!=4) { errs()<<"usage: field-census ORIGINAL.bc SOURCE-BTF OUTPUT.json\n"; return 1; }
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) { error.print(argv[0],errs()); return 1; }
  btf *btf=btf__parse(argv[2],nullptr);
  if (!btf || libbpf_get_error(btf)) { errs()<<"cannot read source BTF\n"; return 1; }
  SourceTypes source(btf);
  const DataLayout &layout=module->getDataLayout();
  CodeReferences code(*module,source);
  json::Array functions;
  Accesses totalWrites,totalReads,totalAddresses;
  for (Function &function:*module) {
    if (function.isDeclaration()) continue;
    const auto *signature=source.signature(function);
    Accesses writes,reads;
    AddressUses addresses;
    unsigned ordinal=0;
    for (Instruction &instruction:instructions(function)) {
      ++ordinal;
      code.instruction(function,instruction,ordinal,signature);
      auto address=[&](Value *pointer,StringRef kind) {
        if (pointer && pointer->getType()->isPointerTy())
          addresses.record(pointer,kind,ordinal,layout,source,signature);
      };
      if (isa<GetElementPtrInst>(instruction)) address(&instruction,"gep_result");
      if (auto *convert=dyn_cast<PtrToIntInst>(&instruction)) address(convert->getPointerOperand(),"ptrtoint_input");
      if (auto *result=dyn_cast<ReturnInst>(&instruction)) address(result->getReturnValue(),"returned_pointer");
      if (auto *store=dyn_cast<StoreInst>(&instruction)) address(store->getValueOperand(),"stored_pointer");
      if (auto *call=dyn_cast<CallBase>(&instruction); call && !call->isInlineAsm() && !isa<IntrinsicInst>(call))
        for (Value *argument:call->args()) address(argument,"call_argument");
      Value *destination=nullptr;
      Value *origin=nullptr;
      Type *valueType=nullptr;
      std::optional<uint64_t> bytes;
      if (auto *load=dyn_cast<LoadInst>(&instruction)) {
        origin=load->getPointerOperand(); valueType=load->getType();
      } else if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        destination=store->getPointerOperand(); valueType=store->getValueOperand()->getType();
      } else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
        destination=atomic->getPointerOperand(); valueType=atomic->getValOperand()->getType();
        origin=destination;
      } else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
        destination=atomic->getPointerOperand(); valueType=atomic->getNewValOperand()->getType();
        origin=destination;
      } else if (auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
        destination=memory->getDest();
        if (auto *transfer=dyn_cast<MemTransferInst>(memory)) origin=transfer->getSource();
        if (auto *length=dyn_cast<ConstantInt>(memory->getLength()); length && length->getValue().getActiveBits()<=64)
          bytes=length->getZExtValue();
      }
      if (valueType) {
        auto size=layout.getTypeStoreSize(valueType);
        if (!size.isScalable()) bytes=size.getFixedValue();
      }
      if (destination) writes.record(destination,bytes,layout,source,signature);
      if (origin) reads.record(origin,bytes,layout,source,signature);
    }
    functions.push_back(json::Object{{"function",function.getName()}, {"fields",writes.declarations()},
      {"write_sites",(int64_t)writes.sites},{"mapped_sites",(int64_t)writes.mapped},{"stack_sites",(int64_t)writes.stack},
      {"unresolved",writes.unresolved()},{"write_layouts",writes.layoutNames(source)},
      {"read_fields",reads.declarations()},{"read_layouts",reads.layoutNames(source)},
      {"read_sites",(int64_t)reads.sites},{"mapped_read_sites",(int64_t)reads.mapped},
      {"stack_read_sites",(int64_t)reads.stack},{"unresolved_reads",reads.unresolved()},
      {"address_layouts",addresses.layoutNames(source)},{"address_locations",std::move(addresses.locations)},
      {"address_sites",(int64_t)addresses.sites},{"mapped_address_sites",(int64_t)addresses.mapped},
      {"stack_address_sites",(int64_t)addresses.stack},{"unresolved_addresses",addresses.unresolved()}});
    totalWrites.add(writes); totalReads.add(reads);
    totalAddresses.add(addresses);
  }
  std::error_code io;
  raw_fd_ostream output(argv[3],io);
  if (io) { errs()<<io.message(); btf__free(btf); return 1; }
  output<<formatv("{0:2}\n",json::Value(json::Object{{"schema",6},{"functions",std::move(functions)},
    {"code_references",code.report()},
    {"layout_dependencies",source.layoutDependencies()},
    {"write_sites",(int64_t)totalWrites.sites},{"mapped_sites",(int64_t)totalWrites.mapped},
    {"stack_sites",(int64_t)totalWrites.stack},
    {"unresolved_sites",(int64_t)(totalWrites.sites-totalWrites.mapped-totalWrites.stack)},
    {"read_sites",(int64_t)totalReads.sites},{"mapped_read_sites",(int64_t)totalReads.mapped},
    {"stack_read_sites",(int64_t)totalReads.stack},
    {"unresolved_read_sites",(int64_t)(totalReads.sites-totalReads.mapped-totalReads.stack)},
    {"address_sites",(int64_t)totalAddresses.sites},{"mapped_address_sites",(int64_t)totalAddresses.mapped},
    {"stack_address_sites",(int64_t)totalAddresses.stack},
    {"unresolved_address_sites",(int64_t)(totalAddresses.sites-totalAddresses.mapped-totalAddresses.stack)},
    {"scope","Nominal declared field spans and containing layouts through unique source-BTF arguments, named globals, direct-callee pointer returns with matching declarations and exact pointer-field loads, with unanimous zero-offset acyclic PHI/select declarations. Address obligations separately record GEP results, pointer call/return/store operands and pointer-to-integer inputs; mapped root declarations are not bounds, field permissions, escaped-reference tracking or complete layout dependency proofs. No union, bitfield, dynamic-offset, integer-pointer, conflicting/cyclic merge, indirect-result or void-pointer payload inference. Assembly accesses and stack source layouts remain outside this census; not pointer authority or a complete migration-user inventory."}}));
  btf__free(btf);
}
