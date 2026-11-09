// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"

namespace ebpfos {
// Retained units describe source types, never an image's numbering. Named
// children are nominal; anonymous children retain their source layout. Expand
// the outer node too, to distinguish same-name records from different CUs.
class TypeNames {
  const BTF &image;
  std::map<unsigned,std::string> names;
  std::map<std::string,unsigned> ids;
  llvm::json::Value shape(unsigned id, bool outer, std::vector<unsigned> active = {}) {
    using namespace llvm;
    if (!id) return json::Array{0};
    auto *type=image.type(id);
    auto name=image.name(id);
    unsigned kind=btf_kind(type);
    json::Array row{kind,name};
    if (!outer && !name.empty() &&
        (btf_is_composite(type) || btf_is_fwd(type) || btf_is_int(type) ||
         btf_is_enum(type) || btf_is_enum64(type) || btf_is_float(type))) return row;
    auto cycle=llvm::find(active,id);
    if (cycle!=active.end()) return json::Array{"back",int64_t(active.end()-cycle)};
    active.push_back(id);
    row.push_back(bool(btf_kflag(type)));
    auto child=[&](unsigned next) {return shape(next,false,active);};
    if (btf_is_composite(type)) {
      row.push_back(type->size);
      for (unsigned i=0;i<btf_vlen(type);++i) {
        auto member=btf_members(type)[i];
        row.push_back(json::Array{btf__name_by_offset(image.data,member.name_off),
                                 member.offset,child(member.type)});
      }
    } else if (btf_is_array(type)) {
      auto *array=btf_array(type);
      row.push_back(json::Array{array->nelems,child(array->index_type),child(array->type)});
    } else if (btf_is_int(type)) {
      row.push_back(type->size);row.push_back(*reinterpret_cast<const uint32_t *>(type+1));
    } else if (btf_is_enum(type) || btf_is_enum64(type)) {
      row.push_back(type->size);
      for (unsigned i=0;i<btf_vlen(type);++i) {
        unsigned offset=btf_is_enum(type) ? btf_enum(type)[i].name_off : btf_enum64(type)[i].name_off;
        uint64_t value=btf_is_enum(type) ? uint32_t(btf_enum(type)[i].val) :
            uint64_t(btf_enum64(type)[i].val_hi32)<<32 | btf_enum64(type)[i].val_lo32;
        row.push_back(json::Array{btf__name_by_offset(image.data,offset),int64_t(value)});
      }
    } else if (btf_is_func_proto(type)) {
      row.push_back(child(type->type));
      for (unsigned i=0;i<btf_vlen(type);++i) row.push_back(child(btf_params(type)[i].type));
    } else if (btf_is_float(type)) row.push_back(type->size);
    else if (!btf_is_fwd(type)) row.push_back(child(type->type));
    return row;
  }
public:
  explicit TypeNames(const BTF &btf) : image(btf) {}
  const BTF &nativeImage() const { return image; }
  std::string name(unsigned id) {
    auto [where,fresh]=names.try_emplace(id);
    if (fresh) {
      llvm::raw_string_ostream output(where->second);
      if (image.name(id)=="__percpu_layout")
        output << llvm::json::Value(llvm::json::Array{int64_t(BTF_KIND_STRUCT),"__percpu_layout"});
      else output << llvm::json::Value(shape(id,true));
    }
    return where->second;
  }
  unsigned id(llvm::StringRef text) {
    auto [where,fresh]=ids.try_emplace(text.str(),0);
    if (fresh) {
      auto value=llvm::json::parse(text);
      if (!value) {llvm::consumeError(value.takeError());return 0;}
      auto *row=value->getAsArray();
      if (!row || row->size()<2) return 0;
      auto kind=(*row)[0].getAsInteger();auto spelling=(*row)[1].getAsString();
      if (!kind || !spelling) return 0;
      for (unsigned candidate:image.find(*kind,*spelling))
        if (name(candidate)==text) {where->second=candidate;break;}
    }
    return where->second;
  }
};

// This conversion runs after lowering's last type consumer, and is reversed
// before packaging reads either the root or any imported Source provider.
inline bool typeNames(llvm::Module &module, TypeNames &types, bool bind = false) {
  using namespace llvm;
  auto &context=module.getContext();
  bool changed=false;
  if (!bind) for (GlobalVariable &global:module.globals()) {
    if (auto *area=global.getMetadata("ebpfos.percpu.area"))
      if (area->getNumOperands()==4 && isa<MDString>(area->getOperand(2)))
        global.setMetadata("ebpfos.percpu.area",MDNode::get(context,{
            MDString::get(context,"__percpu_area"),MDString::get(context,"__percpu_layout"),
            area->getOperand(2).get(),area->getOperand(3).get()}));
    if (global.getMetadata("ebpfos.percpu.area") || global.getMetadata("ebpfos.percpu.area.root"))
      global.setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{
          MDString::get(context,global.getName()),MDString::get(context,"percpu")}));
  }
  for (Function &function:module) {
    for (Argument &argument:function.args()) {
      auto attr=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.btf.pointee");
      if (!attr.isValid()) continue;
      StringRef value=attr.getValueAsString();
      if (bind) {
        if (value.consume_front("type:")) {
          changed=true;
          argument.addAttr(Attribute::get(context,"ebpfos.btf.pointee",std::to_string(types.id(value))));
        }
      } else {
        unsigned id=0;
        if (!value.getAsInteger(10,id))
          argument.addAttr(Attribute::get(context,"ebpfos.btf.pointee","type:"+types.name(id)));
      }
    }
    for (Instruction &instruction:instructions(function))
      for (StringRef key:{"ebpfos.btf.pointee","ebpfos.btf.access"})
        if (auto *node=instruction.getMetadata(key)) {
          SmallVector<Metadata *,3> fields;
          for (unsigned i=0;i<node->getNumOperands();++i) {
            Metadata *value=node->getOperand(i);
            // The middle operand is a byte offset, not a type.
            if (i!=1) {
              if (bind) {
                if (auto *text=dyn_cast<MDString>(value)) {
                  changed=true;
                  value=ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),types.id(text->getString())));
                }
              } else if (auto *number=mdconst::dyn_extract<ConstantInt>(value))
                value=MDString::get(context,types.name(number->getZExtValue()));
            }
            fields.push_back(value);
          }
          instruction.setMetadata(key,MDNode::get(context,fields));
        }
  }
  return changed;
}
} // namespace ebpfos
