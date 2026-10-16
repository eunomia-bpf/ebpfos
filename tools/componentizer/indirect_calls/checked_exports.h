// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_dispatch.h"

namespace ebpfos {
// The catalog and typed entries must carry the same requested effect. Keep
// this validation shared with producers which prepare catalog permissions
// before constructing the entries themselves.
inline bool checkedDestructiveRequests(const json::Object &requests) {
  if(auto *mode=requests.get("checked_status");mode && !mode->getAsBoolean())
    report_fatal_error("checked_status must be a boolean");
  if(auto *mode=requests.get("destructive_dispatch");mode && !mode->getAsBoolean())
    report_fatal_error("destructive_dispatch must be a boolean");
  bool destructive=requests.getBoolean("destructive_dispatch").value_or(false);
  if(destructive && requests.getBoolean("checked_status")!=true)
    report_fatal_error("destructive dispatch requires verifier-visible checked status");
  return destructive;
}
// Explain named field drift in an already refused record. Anonymous members
// and all recursive types still use the unchanged full compatibility check.
inline json::Object checkedRecordMismatch(ImageTypes &source,unsigned id,DIType *description) {
  auto *type=source.image.type(id);auto *record=dyn_cast_or_null<DICompositeType>(description);
  if(!type || (!btf_is_struct(type) && !btf_is_union(type)) || !record || record->isForwardDecl() ||
     (record->getTag()!=dwarf::DW_TAG_structure_type && record->getTag()!=dwarf::DW_TAG_union_type))return {};
  using Fields=std::map<std::string,SmallVector<uint64_t,2>>;
  Fields expected,actual;
  for(unsigned i=0;i<btf_vlen(type);++i) {
    StringRef name=btf__name_by_offset(source.image.data,btf_members(type)[i].name_off);
    if(!name.empty())expected[name.str()].push_back(btf_member_bit_offset(type,i));
  }
  for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element))
    if(member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember() && !member->getName().empty())
      actual[member->getName().str()].push_back(member->getOffsetInBits());
  json::Array missing,extra,offsets;
  for(auto &[name,positions]:expected) {
    auto found=actual.find(name);
    if(found==actual.end())missing.push_back(name);
    else if(positions.size()==1 && found->second.size()==1 && positions[0]!=found->second[0])
      offsets.push_back(json::Object{{"name",name},{"source_btf_bits",positions[0]},
                                   {"native_debug_bits",found->second[0]}});
  }
  for(auto &[name,positions]:actual)if(!expected.count(name))extra.push_back(name);
  return json::Object{{"missing_native_members",std::move(missing)},
    {"extra_native_members",std::move(extra)},{"changed_member_offsets",std::move(offsets)}};
}
// Apply class requests in the ORIGINAL native module, before final native
// optimization. A separate module cannot refer to an original private body.
// Missing/mismatched symbols stay refused; never synthesize their bodies or
// an external declaration as a substitute for a private definition.
inline json::Object checkedExports(Module &native,ImageTypes &source,const json::Object &requests,
                                   raw_ostream &definitions) {
  auto *calls=requests.getArray("dispatch"),*symbols=requests.getArray("references");
  if(!calls || !symbols)report_fatal_error("checked export requests need dispatch and references arrays");
  auto type=[&](StringRef name,bool result)->Type * {
    auto &c=native.getContext();
    if(result && name=="void")return Type::getVoidTy(c);
    if(name=="ptr")return PointerType::getUnqual(c);
    unsigned width=0;
    if(!name.consume_front("i") || name.getAsInteger(10,width) || !width || width>64)return nullptr;
    return IntegerType::get(c,width);
  };
  auto shape=[&](const json::Object &row)->FunctionType * {
    auto result=row.getString("result");auto *parameters=row.getArray("parameters");
    auto *ret=result ? type(*result,true) : nullptr;if(!ret || !parameters)return nullptr;
    SmallVector<Type *> args;
    for(auto &p:*parameters) {
      auto name=p.getAsString();auto *arg=name ? type(*name,false) : nullptr;
      if(!arg)return nullptr;args.push_back(arg);
    }
    return FunctionType::get(ret,args,false);
  };
  bool destructive=checkedDestructiveRequests(requests);
  json::Array rows;unsigned entries=0,references=0;
  CheckedDispatch dispatch(native,source,requests.getBoolean("checked_status").value_or(false),0,destructive);
  for(auto &value:*calls) {
    auto *row=value.getAsObject();if(!row)report_fatal_error("malformed checked dispatch request");
    auto id=row->getInteger("prototype");auto *physical=shape(*row);
    if(!id || *id<=0 || uint64_t(*id)>UINT32_MAX || !physical)
      report_fatal_error("malformed checked dispatch register ABI");
    if(row->get("null_mask") && !row->getInteger("null_mask"))report_fatal_error("invalid checked NULL projection");
    auto mask=row->getInteger("null_mask").value_or(0);
    if(mask<0 || uint64_t(mask)>65535)report_fatal_error("invalid checked NULL projection");
    auto *entry=dispatch.entry(physical,unsigned(*id),unsigned(mask));
    json::Object result{{"prototype",*id},{"kind","dispatch"}};
    if(mask)result["null_mask"]=mask;
    if(entry) {
      result["entry"]=entry->getName();result["status"]="emitted";++entries;
    } else result["status"]="refused";
    rows.push_back(std::move(result));
  }
  for(auto &value:*symbols) {
    auto *row=value.getAsObject();if(!row)report_fatal_error("malformed checked reference request");
    auto id=row->getInteger("prototype");auto name=row->getString("symbol");auto *physical=shape(*row);
    if(!id || *id<=0 || uint64_t(*id)>UINT32_MAX || !name || !physical)
      report_fatal_error("malformed checked reference register ABI");
    auto *target=native.getFunction(*name);auto *scope=target ? target->getSubprogram() : nullptr;
    std::set<std::pair<unsigned,DIType *>> matched;
    StringRef refusal;
    if(!target)refusal="no original native symbol";
    else if(target->isDeclaration())refusal="original native symbol has no body";
    else if(target->isWeakForLinker() || target->hasAvailableExternallyLinkage())
      refusal="original native definition is replaceable or not emitted";
    else if(target->hasFnAttribute(Attribute::Naked))refusal="naked native body has no ordinary call ABI";
    else if(target->getCallingConv()!=CallingConv::C)refusal="original native calling convention is not C";
    else if(target->getFunctionType()!=physical)refusal="original native physical parameters or result differ";
    else if(!scope || !scope->getType())refusal="original native source prototype is unavailable";
    else if(!CheckedDispatch::nativeABI(*target,source,unsigned(*id)))
      refusal="original native ABI attributes differ from requested BTF";
    else if(!source.describes(unsigned(*id),scope->getType(),matched,true,true))
      refusal="original native source prototype differs from requested BTF";
    auto *entry=refusal.empty() ? dispatch.reference(*target,unsigned(*id)) : nullptr;
    json::Object result{{"prototype",*id},{"kind","reference"},{"symbol",name->str()}};
    if(entry) {
      result["entry"]=entry->getName();result["status"]="emitted";++references;
    } else {
      result["status"]="missing_or_incompatible_original_definition";
      result["reason"]=refusal.empty() ? "source prototype has no supported checked reference ABI" : refusal;
      if(refusal=="original native source prototype differs from requested BTF")
        if(auto mismatch=source.describeMismatch(unsigned(*id),scope->getType(),true,true)) {
          auto *type=source.image.type(mismatch->type);auto *description=mismatch->description;
          result["prototype_mismatch"]=json::Object{
            {"source_btf_type",mismatch->type},
            {"source_btf_kind",type ? btf_kind(type):0},
            {"source_btf_name",type ? source.image.name(mismatch->type):"void"},
            {"source_btf_bytes",type ? btf__resolve_size(source.image.data,mismatch->type):0},
            {"native_debug_name",description ? description->getName():"void"},
            {"native_debug_tag",description ? description->getTag():0},
            {"native_debug_bits",description ? int64_t(description->getSizeInBits()):0},
            {"record_difference",checkedRecordMismatch(source,mismatch->type,description)}};
        }
      if(target) {
        result["native_calling_convention"]=unsigned(target->getCallingConv());
        result["native_arguments"]=target->arg_size();
        result["requested_arguments"]=physical->getNumParams();
      }
    }
    rows.push_back(std::move(result));
  }
  for(auto *entry:dispatch.allEntries())
    definitions<<"NATIVE_FUNCTION("<<entry->getName()<<", "<<entry->getName()<<", "
      <<dispatch.registrationFlags(*entry)<<")\n";
  for(auto &[name,entry]:dispatch.references)
    definitions<<"NATIVE_FUNCTION("<<entry->getName()<<", "<<entry->getName()<<", 0)\n";
  return json::Object{{"dispatch_entries",entries},{"reference_entries",references},{"entries",std::move(rows)}};
}
} // namespace ebpfos
