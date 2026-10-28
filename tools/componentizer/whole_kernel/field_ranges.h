// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/ScopeExit.h"
#include "owned_types.h"
#include "../idioms/source_stored_integer_bounds.h"
#include "llvm/Analysis/ConstantFolding.h"

namespace ebpfos::field_ranges {
// During extraction a retained global's declaration may not yet be listed
// in its compile unit. Walk its real attachment too, before dead-debug cleanup.
inline std::vector<llvm::DIType *> referencedTypes(llvm::Module &module) {
  using namespace llvm;
  std::vector<DIType *> result;std::set<DIType *> seen;
  std::function<void(DIType *)> visit=[&](DIType *type) {
    if(!type || !seen.insert(type).second)return;
    result.push_back(type);
    if(auto *derived=dyn_cast<DIDerivedType>(type))visit(derived->getBaseType());
    if(auto *record=dyn_cast<DICompositeType>(type)) {
      visit(record->getBaseType());
      for(auto *node:record->getElements())if(auto *member=dyn_cast<DIType>(node))visit(member);
    }
    if(auto *function=dyn_cast<DISubroutineType>(type))
      for(auto *node:function->getTypeArray())visit(dyn_cast_or_null<DIType>(node));
  };
  DebugInfoFinder debug;debug.processModule(module);
  for(auto *type:debug.types())visit(type);
  for(GlobalVariable &global:module.globals()) {
    SmallVector<DIGlobalVariableExpression *,2> values;sourceGlobalDebug(global,values);
    for(auto *value:values)visit(value->getVariable()->getType());
  }
  return result;
}
// All constructors are source static objects and every typed pointer use
// resolves to them. Mutable objects additionally require a closed writer
// graph and a source bound for every overlapping write; no observed maximum
// or optimizer arithmetic promise establishes a field invariant.
class StaticFields {
  using Roots=std::optional<std::set<llvm::GlobalVariable *>>;
  llvm::Module &module;
  ImageTypes types;
  struct Record {
    llvm::DICompositeType *source=nullptr;
    std::map<unsigned,uint64_t> maxima;
    std::set<unsigned> unknown;
  };
  std::map<unsigned,Record> records;
  std::set<unsigned> invalid;
  std::map<llvm::GlobalVariable *,std::set<unsigned>> objects;
  llvm::DenseMap<llvm::DICompositeType *,unsigned> ids;
  std::map<llvm::GlobalVariable *,std::vector<std::pair<unsigned,uint64_t>>> locations;
  std::set<unsigned> mutableTypes;
  bool constructorsComplete=true,closedWriters=true;
  unsigned identity(llvm::DICompositeType *source) {
    using namespace llvm;
    auto found=ids.find(source);if(found!=ids.end())return found->second;
    unsigned id=0;
    auto candidates=types.image.find(BTF_KIND_STRUCT,source->getName());
    for(unsigned candidate:candidates)if(objectParameterLayout(types,candidate,source)) {
      if(id){id=0;break;}id=candidate;
    }
    if(!id)invalid.insert(candidates.begin(),candidates.end());
    ids[source]=id;return id;
  }
  void instance(llvm::GlobalVariable &global,llvm::DIType *source,uint64_t offset,
                bool constant=false,unsigned depth=0,bool stable=true) {
    using namespace llvm;
    if(!source)return;
    if(depth>32){constructorsComplete=false;return;}
    while(auto *alias=dyn_cast<DIDerivedType>(source)) {
      unsigned tag=alias->getTag();
      if(tag==dwarf::DW_TAG_const_type)constant=true;
      else if(tag==dwarf::DW_TAG_volatile_type)stable=false;
      else if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
              tag!=dwarf::DW_TAG_restrict_type)return;
      source=alias->getBaseType();if(!source)return;
    }
    auto *record=dyn_cast<DICompositeType>(source);if(!record)return;
    if(record->getTag()==dwarf::DW_TAG_array_type) {
      auto *element=record->getBaseType();
      auto *physical=owned_types::unqualified(element);
      uint64_t bits=physical ? physical->getSizeInBits():0;
      if(!global.hasInitializer() || !bits || bits%8 || record->getSizeInBits()%bits) {
        instance(global,element,offset,false,depth+1,false);return;
      }
      uint64_t count=record->getSizeInBits()/bits;
      if(count>65536){instance(global,element,offset,false,depth+1,false);return;}
      for(uint64_t i=0;i<count;++i)instance(global,element,offset+i*(bits/8),constant,depth+1,stable);
      return;
    }
    if(record->getTag()==dwarf::DW_TAG_union_type) {
      for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
        if(member->getTag()==dwarf::DW_TAG_member)
          instance(global,member->getBaseType(),offset,false,depth+1,false);
      return;
    }
    if(record->getTag()!=dwarf::DW_TAG_structure_type || record->getName().empty())return;
    unsigned id=identity(record);if(!id)return;
    objects[&global].insert(id);locations[&global].push_back({id,offset});
    if(!constant || !global.isConstant())mutableTypes.insert(id);
    if(!stable || !global.hasInitializer() ||
        global.isDeclarationForLinker() || global.isWeakForLinker() ||
        global.isInterposable() || global.isExternallyInitialized())invalid.insert(id);
    auto &fact=records[id];fact.source=record;
    auto *native=types.image.type(id);
    for(unsigned i=0;i<btf_vlen(native);++i) {
      auto member=btf_members(native)[i];
      unsigned declared=member.type;bool volatileField=false;std::set<unsigned> visited;
      while(declared && visited.insert(declared).second) {
        auto *part=types.image.type(declared);
        if(btf_is_volatile(part))volatileField=true;
        if(!btf_is_const(part) && !btf_is_volatile(part) && !btf_is_restrict(part) && !btf_is_typedef(part))break;
        declared=part->type;
      }
      auto *field=types.image.type(types.image.strip(member.type));
      unsigned bytes=field && btf_is_int(field) ? field->size:0;
      if(volatileField || !bytes || bytes>8 || !isPowerOf2_32(bytes) || btf_int_encoding(field)&BTF_INT_SIGNED ||
          btf_member_bitfield_size(native,i) || btf_member_bit_offset(native,i)%8)continue;
      uint64_t at=offset+btf_member_bit_offset(native,i)/8;
      auto *value=global.hasInitializer() ? dyn_cast_or_null<ConstantInt>(
        ConstantFoldLoadFromConst(global.getInitializer(),IntegerType::get(module.getContext(),bytes*8),
          APInt(64,at),module.getDataLayout())):nullptr;
      if(!value)fact.unknown.insert(i);
      else fact.maxima[i]=std::max(fact.maxima[i],value->getZExtValue());
    }
    for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
      if(member->getTag()==dwarf::DW_TAG_member && !member->isBitField() && member->getOffsetInBits()%8==0)
        instance(global,member->getBaseType(),offset+member->getOffsetInBits()/8,constant,depth+1,stable);
  }
  Roots roots(llvm::Value *value,llvm::SmallPtrSetImpl<llvm::Value *> &active,unsigned depth=0) {
    using namespace llvm;
    if(!value || !value->getType()->isPointerTy() || depth>48 || !active.insert(value).second)return {};
    auto leave=make_scope_exit([&]{active.erase(value);});
    if(isa<ConstantPointerNull>(value))return std::set<GlobalVariable *>{};
    if(auto *global=dyn_cast<GlobalVariable>(value))return std::set<GlobalVariable *>{global};
    if(auto *gep=dyn_cast<GEPOperator>(value))return roots(gep->getPointerOperand(),active,depth+1);
    if(auto *cast=dyn_cast<BitCastOperator>(value))return roots(cast->getOperand(0),active,depth+1);
    SmallVector<Value *,8> incoming;
    if(auto *phi=dyn_cast<PHINode>(value))append_range(incoming,phi->incoming_values());
    else if(auto *select=dyn_cast<SelectInst>(value))incoming={select->getTrueValue(),select->getFalseValue()};
    else if(auto *argument=dyn_cast<Argument>(value)) {
      auto *function=argument->getParent();
      if(function->hasAddressTaken(nullptr,false,true,true))return {};
      for(User *user:function->users())if(auto *call=dyn_cast<CallBase>(user)) {
        if(call->getCalledOperand()->stripPointerCastsAndAliases()!=function ||
            call->getFunctionType()!=function->getFunctionType())return {};
        incoming.push_back(call->getArgOperand(argument->getArgNo()));
      }
      if(incoming.empty())return {};
    } else if(auto *call=dyn_cast<CallBase>(value)) {
      auto *function=call->getCalledFunction();if(!function || function->isDeclaration())return {};
      for(BasicBlock &block:*function)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
        if(ret->getReturnValue())incoming.push_back(ret->getReturnValue());
      if(incoming.empty())return {};
    } else if(auto *load=dyn_cast<LoadInst>(value)) {
      auto *pointer=dyn_cast<Constant>(load->getPointerOperand());if(!pointer)return {};
      auto *global=dyn_cast<GlobalVariable>(getUnderlyingObject(pointer));
      if(!global || !global->isConstant())return {};
      auto *loaded=ConstantFoldLoadFromConstPtr(pointer,load->getType(),module.getDataLayout());
      return loaded ? roots(loaded,active,depth+1):Roots{};
    } else return {};
    std::set<GlobalVariable *> result;
    for(Value *arm:incoming) {
      auto known=roots(arm,active,depth+1);if(!known)return {};
      result.insert(known->begin(),known->end());
    }
    return result;
  }
  void pointer(llvm::Value *value,llvm::DIType *description) {
    auto *record=owned_types::record(description,true);if(!record)return;
    unsigned id=identity(record);if(!id || !records.count(id))return;
    llvm::SmallPtrSet<llvm::Value *,32> active;auto known=roots(value,active);
    if(!known){invalid.insert(id);return;}
    for(auto *global:*known)if(!objects[global].count(id))invalid.insert(id);
  }
  void physical(llvm::Type *type,std::set<llvm::Type *> &seen) {
    using namespace llvm;
    if(!seen.insert(type).second)return;
    if(auto *array=dyn_cast<ArrayType>(type))physical(array->getElementType(),seen);
    if(auto *record=dyn_cast<StructType>(type)) {
      StringRef name=record->getName();
      if(name.consume_front("struct."))for(unsigned id:types.image.find(BTF_KIND_STRUCT,name))invalid.insert(id);
      if(!record->isOpaque())for(Type *member:record->elements())physical(member,seen);
    }
  }
public:
  StaticFields(llvm::Module &module,const char *btf):module(module),types(btf,module.getDataLayout()) {}
  unsigned analyze() {
    using namespace llvm;
    for(GlobalVariable &global:module.globals()) {
      SmallVector<DIGlobalVariableExpression *,2> debug;sourceGlobalDebug(global,debug);
      if(debug.empty()){std::set<Type *> seen;physical(global.getValueType(),seen);}
      for(auto *value:debug)
        instance(global,value->getVariable()->getType(),0,false,0,value->getExpression()->getNumElements()==0 && !global.getAddressSpace());
    }
    // A typed pointer stored in another object can introduce instances whose
    // construction is not covered by the current static-object proof.
    for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
      auto *record=types.image.type(id);if(!btf_is_struct(record) && !btf_is_union(record))continue;
      for(unsigned i=0;i<btf_vlen(record);++i) {
        unsigned target=types.image.strip(btf_members(record)[i].type);bool pointer=false;
        std::set<unsigned> seen;
        while(target && seen.insert(target).second) {
          auto *node=types.image.type(target);
          if(btf_is_ptr(node)){pointer=true;target=types.image.strip(node->type);}
          else if(btf_is_array(node))target=types.image.strip(btf_array(node)->type);
          else break;
        }
        if(pointer && records.count(target))invalid.insert(target);
      }
    }
    if(!module.getModuleInlineAsm().empty())closedWriters=false;
    for(Function &function:module) {
      if(function.isDeclaration())continue;
      DominatorTree dominance(function);
      for(Argument &argument:function.args())if(argument.getType()->isPointerTy())
        pointer(&argument,scalarArgumentSource(argument));
      for(Instruction &instruction:instructions(function)) {
        if(auto *ret=dyn_cast<ReturnInst>(&instruction);ret && ret->getReturnValue()) {
          auto *scope=function.getSubprogram();auto *signature=scope ? scope->getType():nullptr;
          if(signature && signature->getTypeArray().size())
            pointer(ret->getReturnValue(),dyn_cast_or_null<DIType>(signature->getTypeArray()[0]));
        }
        if(auto *allocation=dyn_cast<AllocaInst>(&instruction)) {
          std::set<Type *> seen;physical(allocation->getAllocatedType(),seen);
        }
        auto local=[&](Value *value,DIType *description,bool address) {
          if(!address){pointer(value,description);return;}
          // A lowered stack slot can be a scalar/byte array while its source
          // declaration is a record. It is another constructor, not one of
          // the enumerated global initializers.
          if(auto *record=owned_types::record(description,false))
            if(unsigned id=identity(record))invalid.insert(id);
        };
        if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
          if(debug->getNumVariableLocationOps()==1 && debug->getExpression()->getNumElements()==0)
            local(debug->getVariableLocationOp(0),debug->getVariable()->getType(),isa<DbgDeclareInst>(debug));
        for(DPValue &debug:instruction.getDbgValueRange())
          if(debug.getNumVariableLocationOps()==1 && debug.getExpression()->getNumElements()==0)
            local(debug.getVariableLocationOp(0),debug.getVariable()->getType(),debug.isDbgDeclare());
        Value *destination=nullptr;
        if(auto *store=dyn_cast<StoreInst>(&instruction))destination=store->getPointerOperand();
        else if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction))destination=atomic->getPointerOperand();
        else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction))destination=atomic->getPointerOperand();
        else if(auto *memory=dyn_cast<MemIntrinsic>(&instruction))destination=memory->getRawDest();
        if(destination) {
          SmallPtrSet<Value *,32> active;auto targets=roots(destination,active);
          if(!targets)closedWriters=false;
          int64_t offset=0;
          auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(destination,offset,module.getDataLayout()));
          if(targets)for(auto *target:*targets) {
            if(target!=global || offset<0) {
              invalid.insert(objects[target].begin(),objects[target].end());continue;
            }
            auto *store=dyn_cast<StoreInst>(&instruction);
            Value *value=store ? store->getValueOperand():nullptr;
            uint64_t bytes=value && value->getType()->isSized() ? module.getDataLayout().getTypeStoreSize(value->getType()):0;
            if(!value || !value->getType()->isIntegerTy() || !bytes || bytes>8) {
              invalid.insert(objects[target].begin(),objects[target].end());continue;
            }
            for(auto [id,start]:locations[target]) {
              auto &fact=records[id];auto *record=types.image.type(id);
              for(auto [member,maximum]:fact.maxima) {
                auto field=btf_members(record)[member];
                uint64_t at=start+btf_member_bit_offset(record,member)/8;
                unsigned width=types.image.type(types.image.strip(field.type))->size;
                if(uint64_t(offset)>=at+width || uint64_t(offset)+bytes<=at)continue;
                if(uint64_t(offset)!=at || bytes!=width) {fact.unknown.insert(member);continue;}
                auto bound=sourceStoredIntegerBound(value,width*8,StoredIntegerOperation::Assign,
                    instruction,dominance,nullptr);
                if(!bound)fact.unknown.insert(member);
                else fact.maxima[member]=std::max(maximum,bound->maximum);
              }
            }
          }
        }
        if(auto *call=dyn_cast<CallBase>(&instruction);call && call->mayWriteToMemory() &&
            (!call->getCalledFunction() || call->getCalledFunction()->isDeclaration())) {
          closedWriters=false;
          for(Value *argument:call->args())if(argument->getType()->isPointerTy()) {
            SmallPtrSet<Value *,32> active;auto targets=roots(argument,active);
            if(targets)for(auto *global:*targets)invalid.insert(objects[global].begin(),objects[global].end());
          }
        }
      }
    }
    DebugInfoFinder debug;debug.processModule(module);
    for(auto *scope:debug.subprograms())if(scope->getType() && scope->getType()->getTypeArray().size()) {
      auto *source=owned_types::record(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[0]),true);
      if(!source)continue;
      StringRef name=scope->getLinkageName().empty() ? scope->getName():scope->getLinkageName();
      auto *function=module.getFunction(name);
      if(!function || function->isDeclaration())if(unsigned id=identity(source))invalid.insert(id);
    }
    if(!closedWriters)invalid.insert(mutableTypes.begin(),mutableTypes.end());
    unsigned count=0;auto &context=module.getContext();
    auto *facts=module.getOrInsertNamedMetadata("ebpfos.field.ranges");
    for(auto &[id,record]:records)if(constructorsComplete && !invalid.count(id))for(auto [member,maximum]:record.maxima) {
      if(record.unknown.count(member))continue;
      auto field=btf_members(types.image.type(id))[member];
      unsigned bytes=types.image.type(types.image.strip(field.type))->size;
      uint64_t full=bytes==8 ? UINT64_MAX:(uint64_t(1)<<(bytes*8))-1;
      if(maximum>=full)continue;
      facts->addOperand(MDNode::get(context,{record.source,
        MDString::get(context,btf__name_by_offset(types.image.data,field.name_off)),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),maximum))}));++count;
    }
    return count;
  }
};
inline unsigned analyze(llvm::Module &module) {
  const char *btf=std::getenv("EBPFOS_TYPE_BTF");
  if(!btf || module.getNamedMetadata("ebpfos.field.ranges"))return 0;
  return StaticFields(module,btf).analyze();
}
inline unsigned emit(llvm::Module &module) {
  using namespace llvm;
  auto *facts=module.getNamedMetadata("ebpfos.field.ranges");if(!facts)return 0;
  SmallVector<TrackingMDRef,16> records;
  for(auto *type:referencedTypes(module))if(auto *record=dyn_cast<DICompositeType>(type))records.emplace_back(record);
  unsigned count=0;
  for(auto *fact:facts->operands()) {
    if(fact->getNumOperands()!=3)report_fatal_error("invalid field-range fact");
    auto *source=dyn_cast<DICompositeType>(fact->getOperand(0));
    auto *name=dyn_cast<MDString>(fact->getOperand(1));auto *maximum=mdconst::dyn_extract<ConstantInt>(fact->getOperand(2));
    if(!source || !name || !maximum)report_fatal_error("invalid field-range fact");
    for(auto &reference:records) {
      auto *record=cast<DICompositeType>(reference.get());std::set<std::pair<DIType *,DIType *>> seen;
      if(!owned_types::sameLayout(source,record,seen))continue;
      SmallVector<TrackingMDRef,16> members;
      for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
        if(member->getName()==name->getString())members.emplace_back(member);
      for(auto &memberReference:members) {
        auto *member=cast<DIDerivedType>(memberReference.get());SmallVector<Metadata *,4> tags;
        if(auto *previous=dyn_cast_or_null<MDNode>(member->getRawAnnotations()))
          for(const auto &tag:previous->operands())tags.push_back(tag.get());
        tags.push_back(MDTuple::get(module.getContext(),{MDString::get(module.getContext(),"btf_decl_tag"),
          MDString::get(module.getContext(),"field:umax:"+std::to_string(maximum->getZExtValue()))}));
        member->replaceOperandWith(5,MDTuple::get(module.getContext(),tags));++count;
      }
    }
  }
  module.eraseNamedMetadata(facts);return count;
}
} // namespace ebpfos::field_ranges
