// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../indirect_calls/checked_dispatch.h"
#include "tiers.h"
#include <llvm/ADT/StringExtras.h>
#include <llvm/Support/SHA256.h>

namespace ebpfos::scope {
// One native entry per typed owner field and register ABI. It accepts the
// owner, not an integer target address. The only function address it can call
// comes from that field; there is no target enumeration or run-time guard.
// The compiler may use this only when it preserves the source load and call
// order, and the ordinary kfunc checker must accept the owner and arguments.
struct OpenFieldCalls {
  Module &native;
  ImageTypes &source;
  ImageTypes &image;
  CheckedDispatch descriptions;
  std::map<unsigned,bool> ownerLayouts;
  std::string refusal;
  std::map<std::tuple<unsigned,uint64_t,std::string>,Function *> entries;
  OpenFieldCalls(Module &module,ImageTypes &types,ImageTypes &target):native(module),source(types),image(target),descriptions(module,types) {}
  Function *entry(unsigned record,uint64_t offset,unsigned prototype,FunctionType *physical,
                  const Function &caller) {
    refusal.clear();
    SmallVector<Attribute,8> codegen;
    std::string profile;
    // Different physical register signatures must never share one symbol,
    // including the i1/i8 representations of a source boolean.
    {raw_string_ostream signature(profile);physical->print(signature);signature<<'\n';}
    for(StringRef name:{"target-cpu","target-features","tune-cpu","frame-pointer","function-return",
                        "branch-target-enforcement","sign-return-address","sign-return-address-key"}) {
      auto attribute=caller.getFnAttribute(name);
      if(attribute.isValid()){codegen.push_back(attribute);profile+=attribute.getAsString()+"\n";}
    }
    if(caller.hasFnAttribute(Attribute::NoRedZone)) {
      auto attribute=Attribute::get(caller.getContext(),Attribute::NoRedZone);
      codegen.push_back(attribute);profile+=attribute.getAsString()+"\n";
    }
    auto key=std::make_tuple(record,offset,profile);
    auto *owner=source.image.type(record);
    if(!owner || !btf_is_struct(owner) || offset>owner->size || owner->size-offset<8 ||
       physical->getNumParams()>4 || !descriptions.supported(physical,prototype,false))return nullptr;
    auto *field=source.image.type(prototype);
    if(!field || !btf_is_func_proto(field))return nullptr;
    // The selected field itself must carry this exact prototype. A nearby
    // data pointer, bitfield, union alternative or offset into a pointer is
    // not a callable interface.
    bool found=false;
    for(unsigned i=0;i<btf_vlen(owner);++i) {
      auto *member=&btf_members(owner)[i];
      if(btf_member_bitfield_size(owner,i) || btf_member_bit_offset(owner,i)!=offset*8)continue;
      auto *pointer=source.image.type(source.image.strip(member->type,false));
      found |= pointer && btf_is_ptr(pointer) && source.image.strip(pointer->type,false)==prototype;
    }
    if(!found)return nullptr;
    auto &c=native.getContext();SmallVector<Type *,5> args{PointerType::getUnqual(c)};
    args.append(physical->param_begin(),physical->param_end());
    auto *type=FunctionType::get(physical->getReturnType(),args,false);
    if(auto prior=entries.find(key);prior!=entries.end())
      return prior->second->getFunctionType()==type ? prior->second:nullptr;
    auto &debug=descriptions.debug;auto &types=descriptions.types;
    types.supported=true;
    // A field prototype may already have been imported inside its owner's
    // layout. Its nested pointer descriptions can be forward declarations.
    // Each native argument is an outer interface: import its type at this
    // level so LLVM's BTF and native DWARF agree on record kinds.
    SmallVector<Metadata *,6> logicalArguments{types.get(field->type)};
    for(unsigned i=0;i<btf_vlen(field);++i)logicalArguments.push_back(types.get(btf_params(field)[i].type));
    auto *logical=debug.createSubroutineType(debug.getOrCreateTypeArray(logicalArguments));
    auto *object=types.get(record);
    CheckedSourceABI abi(source.image,physical,prototype,native.getTargetTriple());
    auto *flattened=logical ? abi.signature(logical,debug):nullptr;
    if(!types.supported || !flattened || !object)return nullptr;
    auto layout=ownerLayouts.find(record);
    if(layout==ownerLayouts.end()) {
      bool matches=false;
      for(unsigned target:image.image.find(BTF_KIND_STRUCT,source.image.name(record))) {
        std::set<std::pair<unsigned,DIType *>> compared;
        matches|=image.describes(target,object,compared,true,true);
      }
      layout=ownerLayouts.emplace(record,matches).first;
    }
    if(!layout->second){refusal="owner_layout_mismatch";return nullptr;}
    SmallVector<Metadata *,6> signature{checkedRegisterDescription(
        dyn_cast_or_null<DIType>(flattened->getTypeArray()[0]),physical->getReturnType(),debug),
        debug.createPointerType(object,64)};
    for(unsigned i=0;i<physical->getNumParams();++i)
      signature.push_back(checkedRegisterDescription(dyn_cast_or_null<DIType>(flattened->getTypeArray()[i+1]),
          physical->getParamType(i),debug));
    auto name="__ebpfos_scope_C_field_"+std::to_string(record)+"_"+std::to_string(offset);
    if(!profile.empty())name+="_"+toHex(SHA256::hash(ArrayRef(
        reinterpret_cast<const uint8_t *>(profile.data()),profile.size())),true);
    if(native.getNamedValue(name))report_fatal_error("open field entry has conflicting register ABI");
    auto *function=Function::Create(type,GlobalValue::ExternalLinkage,name,native);
    function->addFnAttr(Attribute::NoInline);
    for(auto attribute:codegen)function->addFnAttr(attribute);
    auto *scope=debug.createFunction(descriptions.file,name,name,descriptions.file,1,
        debug.createSubroutineType(debug.getOrCreateTypeArray(signature)),1,DINode::FlagPrototyped,
        DISubprogram::SPFlagDefinition);function->setSubprogram(scope);
    function->getArg(0)->setName("owner");
    IRBuilder<> builder(BasicBlock::Create(c,"entry",function));
    builder.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
    auto *address=builder.CreateConstGEP1_64(builder.getInt8Ty(),function->getArg(0),offset);
    auto *target=builder.CreateAlignedLoad(PointerType::getUnqual(c),address,Align(1),"source.callback");
    SmallVector<Value *,4> actuals;
    SmallVector<AttributeSet,4> attributes;
    for(unsigned i=0;i<physical->getNumParams();++i) {
      actuals.push_back(function->getArg(i+1));
      auto extension=CheckedDispatch::extension(source,physical->getParamType(i),abi.slots[i].type);
      AttrBuilder attr(c);if(extension!=Attribute::None){function->addParamAttr(i+1,extension);attr.addAttribute(extension);}
      attributes.push_back(AttributeSet::get(c,attr));
    }
    AttrBuilder result(c);auto extension=CheckedDispatch::extension(source,physical->getReturnType(),field->type);
    if(extension!=Attribute::None){function->addRetAttr(extension);result.addAttribute(extension);}
    auto *call=builder.CreateCall(physical,target,actuals);
    call->setAttributes(AttributeList::get(c,AttributeSet(),AttributeSet::get(c,result),attributes));
    call->setTailCallKind(CallInst::TCK_Tail);
    if(physical->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
    for(unsigned i=0;i<function->arg_size();++i) {
      auto *description=cast<DIType>(signature[i+1]);
      auto argument=i ? abi.name(prototype,i-1):"owner";
      if(argument.empty())argument="argument";
      auto *variable=debug.createParameterVariable(scope,argument,i+1,descriptions.file,1,description,true);
      debug.insertDbgValueIntrinsic(function->getArg(i),variable,debug.createExpression(),
          DILocation::get(c,1,0,scope),&*function->getEntryBlock().getFirstInsertionPt());
    }
    recordScope(*function);
    appendToCompilerUsed(native,{function});entries[key]=function;return function;
  }
  static void recordScope(Function &function) {record(function,"C");}
};
}
