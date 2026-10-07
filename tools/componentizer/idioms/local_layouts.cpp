// SPDX-License-Identifier: GPL-2.0-only
// Read-only nominal local-layout inventory; no pointer or admission authority.
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <map>
#include <set>
#include <vector>
using namespace llvm;
static DIType *strip(DIType *type) {
  std::set<DIType *> seen;
  while (type && seen.insert(type).second) {
    auto *derived=dyn_cast<DIDerivedType>(type);
    if (!derived) return type;
    switch (type->getTag()) {
    case dwarf::DW_TAG_typedef: case dwarf::DW_TAG_const_type:
    case dwarf::DW_TAG_volatile_type: case dwarf::DW_TAG_restrict_type:
    case dwarf::DW_TAG_atomic_type: type=derived->getBaseType();break;
    default:return type;
    }
  }
  return nullptr;
}
class Layouts {
  btf *types;
  std::map<std::pair<unsigned,std::string>,std::vector<unsigned>> records;
  unsigned stripBtf(unsigned id) const {
    std::set<unsigned> seen;
    while (id && seen.insert(id).second) {
      auto *t=btf__type_by_id(types,id);
      if (!t) return 0;
      if (!btf_is_mod(t) && !btf_is_typedef(t) && !btf_is_type_tag(t)) return id;
      id=t->type;
    }
    return 0;
  }
  bool match(unsigned id,DIType *debug,unsigned depth=0) const {
    debug=strip(debug);id=stripBtf(id);
    auto *t=btf__type_by_id(types,id);
    if (!debug || !t || depth>32) return false;
    auto bytes=btf__resolve_size(types,id);
    if (bytes<0 || uint64_t(bytes)*8!=debug->getSizeInBits()) return false;
    if (btf_is_int(t)) {
      auto *basic=dyn_cast<DIBasicType>(debug);if (!basic) return false;
      auto encoding=basic->getEncoding();
      bool signedValue=encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_signed_char;
      bool unsignedValue=encoding==dwarf::DW_ATE_unsigned || encoding==dwarf::DW_ATE_unsigned_char;
      if (btf_int_encoding(t)&BTF_INT_BOOL) return encoding==dwarf::DW_ATE_boolean;
      return !btf_int_offset(t) && btf_int_bits(t)==uint64_t(bytes)*8 &&
          (btf_int_encoding(t)&BTF_INT_SIGNED ? signedValue : unsignedValue);
    }
    if (btf_is_ptr(t)) {
      auto *pointer=dyn_cast<DIDerivedType>(debug);
      if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type) return false;
      auto *target=strip(pointer->getBaseType());unsigned targetId=stripBtf(t->type);
      if (!target || !targetId) return !target && !targetId;
      auto *pointee=btf__type_by_id(types,targetId);
      // A pointer does not embed its referent. Check nominal record identity,
      // without turning that into a referent-layout use or chasing cycles.
      if (btf_is_struct(pointee) || btf_is_union(pointee))
        return target->getTag()==(btf_is_struct(pointee)?dwarf::DW_TAG_structure_type:dwarf::DW_TAG_union_type) &&
            target->getName()==btf__name_by_offset(types,pointee->name_off);
      return match(targetId,target,depth+1);
    }
    auto *composite=dyn_cast<DICompositeType>(debug);if (!composite) return false;
    if (btf_is_array(t)) {
      if (composite->getTag()!=dwarf::DW_TAG_array_type || composite->getElements().size()!=1) return false;
      auto *range=dyn_cast<DISubrange>(composite->getElements()[0]);
      auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      return count && count->getValue().getActiveBits()<=64 &&
          count->getZExtValue()==btf_array(t)->nelems &&
          match(btf_array(t)->type,composite->getBaseType(),depth+1);
    }
    unsigned tag=btf_is_struct(t)?dwarf::DW_TAG_structure_type:
                 btf_is_union(t)?dwarf::DW_TAG_union_type:0;
    if (!tag || composite->getTag()!=tag || composite->isForwardDecl() ||
        composite->getName()!=btf__name_by_offset(types,t->name_off) ||
        composite->getElements().size()!=btf_vlen(t)) return false;
    for (unsigned i=0;i<btf_vlen(t);++i) {
      auto *member=dyn_cast<DIDerivedType>(composite->getElements()[i]);
      const auto &field=btf_members(t)[i];
      if (!member || member->getTag()!=dwarf::DW_TAG_member ||
          member->getName()!=btf__name_by_offset(types,field.name_off) ||
          member->getOffsetInBits()!=btf_member_bit_offset(t,i) ||
          member->isBitField() || btf_member_bitfield_size(t,i) ||
          !match(field.type,member->getBaseType(),depth+1) ||
          member->getSizeInBits()!=strip(member->getBaseType())->getSizeInBits()) return false;
    }
    return true;
  }
public:
  explicit Layouts(btf *input):types(input) {
    for (unsigned id=1;id<btf__type_cnt(types);++id) {
      auto *t=btf__type_by_id(types,id);
      if (btf_is_struct(t) || btf_is_union(t))
        records[{btf_kind(t),btf__name_by_offset(types,t->name_off)}].push_back(id);
    }
  }
  json::Array candidates(DICompositeType *debug) const {
    json::Array ids;unsigned kind=debug->getTag()==dwarf::DW_TAG_structure_type?BTF_KIND_STRUCT:BTF_KIND_UNION;
    auto found=records.find({kind,debug->getName().str()});
    if (!debug->getName().empty() && found!=records.end())
      for (unsigned id:found->second) if (match(id,debug)) ids.push_back(id);
    return ids;
  }
};
int main(int argc,char **argv) {
  if (argc!=4) {errs()<<"usage: local-layouts INPUT.bc BTF OUTPUT.json\n";return 2;}
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if (!module) {diagnostic.print(argv[0],errs());return 1;}
  btf *types=btf__parse(argv[2],nullptr);
  if (!types || libbpf_get_error(types)) {errs()<<"cannot read BTF\n";return 1;}
  Layouts layouts(types);json::Array functions;unsigned total=0,mapped=0,unknown=0,pointers=0;
  for (Function &function:*module) {
    if (function.isDeclaration()) continue;
    std::map<DILocalVariable *,std::set<std::string>> variables;
    std::vector<DILocalVariable *> order;
    auto recordVariable=[&](DILocalVariable *variable,StringRef form) {
      if (!variables.count(variable)) order.push_back(variable);
      variables[variable].insert(form.str());
    };
    for (Instruction &i:instructions(function)) {
      if (auto *v=dyn_cast<DbgVariableIntrinsic>(&i))
        recordVariable(v->getVariable(),isa<DbgDeclareInst>(v)?"declare":isa<DbgAssignIntrinsic>(v)?"assign":"value");
      for (DPValue &v:i.getDbgValueRange())
        recordVariable(v.getVariable(),v.isDbgDeclare()?"declare":v.isDbgAssign()?"assign":"record_value");
    }
    json::Array sites;
    for (auto *variable:order) {
      auto *type=strip(variable->getType());
      if (type && type->getTag()==dwarf::DW_TAG_pointer_type) {++pointers;continue;}
      bool array=false;unsigned depth=0;
      while (type && type->getTag()==dwarf::DW_TAG_array_type && depth++<32) {
        auto *a=dyn_cast<DICompositeType>(type);type=a?strip(a->getBaseType()):nullptr;array=true;
      }
      auto *record=dyn_cast_or_null<DICompositeType>(type);
      if (!record || (record->getTag()!=dwarf::DW_TAG_structure_type && record->getTag()!=dwarf::DW_TAG_union_type)) continue;
      ++total;auto ids=layouts.candidates(record);bool unique=ids.size()==1;
      if (unique) ++mapped;else ++unknown;
      json::Array forms;for (const auto &form:variables[variable]) forms.push_back(form);
      sites.push_back(json::Object{{"variable",variable->getName()},{"argument",variable->getArg()},
        {"line",variable->getLine()},{"source_record",record->getName()},
        {"record_bytes",record->getSizeInBits()/8},{"array_element",array},
        {"debug_forms",std::move(forms)},{"matching_btf_records",std::move(ids)},
        {"mapped",unique},{"reason",unique?"unique_complete_geometry":"missing_unsupported_or_ambiguous"}});
    }
    if (!sites.empty()) functions.push_back(json::Object{{"function",function.getName()},{"locals",std::move(sites)}});
  }
  json::Object result{{"aggregate_variables",total},{"mapped_variables",mapped},
    {"unresolved_variables",unknown},{"excluded_pointer_variables",pointers},
    {"functions",std::move(functions)},
    {"scope","Read-only debug local aggregates/array elements with unique complete BTF name/kind/member/span/integer-encoding agreement. Includes scalarized/optimized-out locations; potential function/type quiescence obligations, not actual stack allocations, live objects, complete users, pointer authority, admission or switching proof. Pointer referents excluded; enum/bitfield/multidimensional-array members unsupported."}};
  std::error_code error;raw_fd_ostream output(argv[3],error);if (error) {btf__free(types);return 1;}
  output<<formatv("{0:2}\n",json::Value(std::move(result)));btf__free(types);return 0;
}
