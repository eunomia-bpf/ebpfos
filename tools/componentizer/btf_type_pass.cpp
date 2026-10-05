// SPDX-License-Identifier: GPL-2.0-only
// Recover source type descriptions from matching-image BTF. These descriptions
// are not verifier provenance, allocation bounds, ownership or pointer trust.
#include "function_route/route_btf.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <optional>
using namespace llvm;
namespace {
struct Address {
  unsigned object;
  int64_t offset;
  bool operator==(const Address &other) const {
    return object == other.object && offset == other.offset;
  }
  bool operator!=(const Address &other) const { return !(*this == other); }
};

class ImageTypes {
public:
  ebpfos::BTF image;
  const DataLayout &layout;
  DenseMap<DIType *, unsigned> debugIds;
  std::set<unsigned> declarationTags;
  std::map<std::pair<unsigned,unsigned>,std::vector<unsigned>> wrappers;
  ImageTypes(const char *path, const DataLayout &dl) : image(path), layout(dl) {
    if (!image.data) report_fatal_error(Twine(image.error));
    if (btf__pointer_size(image.data) != layout.getPointerSize(0))
      report_fatal_error("BTF and LLVM pointer storage sizes differ");
    for (unsigned id=1; id<btf__type_cnt(image.data); ++id) {
      auto *type=image.type(id);
      if (btf_is_decl_tag(type)) declarationTags.insert(type->type);
      if (btf_is_ptr(type) || btf_is_const(type) || btf_is_volatile(type) ||
          btf_is_restrict(type)) wrappers[{btf_kind(type),type->type}].push_back(id);
    }
  }
  unsigned one(unsigned kind, StringRef name, uint64_t bits=0) {
    unsigned result=0;
    for (unsigned id:image.find(kind,name)) {
      int64_t size=btf__resolve_size(image.data,id);
      if (bits && (size<0 || uint64_t(size)*8!=bits)) continue;
      if (result) return 0;
      result=id;
    }
    return result;
  }
  unsigned wrapper(unsigned kind, unsigned base) {
    auto found=wrappers.find({kind,base});
    return found!=wrappers.end() && found->second.size()==1 ? found->second[0] : 0;
  }
  unsigned fromDebug(DIType *type) {
    if (!type) return 0;
    auto cached=debugIds.find(type);
    if (cached!=debugIds.end()) return cached->second;
    debugIds[type]=0;
    unsigned id=0,tag=type->getTag();
    if (tag==dwarf::DW_TAG_structure_type || tag==dwarf::DW_TAG_union_type)
      id=one(tag==dwarf::DW_TAG_structure_type ? BTF_KIND_STRUCT : BTF_KIND_UNION,
             type->getName(),type->getSizeInBits());
    else if (auto *derived=dyn_cast<DIDerivedType>(type)) {
      unsigned base=fromDebug(derived->getBaseType());
      if (tag==dwarf::DW_TAG_typedef) id=one(BTF_KIND_TYPEDEF,type->getName(),type->getSizeInBits());
      else if (tag==dwarf::DW_TAG_pointer_type && derived->getAnnotations().empty() &&
          type->getSizeInBits()==layout.getPointerSizeInBits(0) &&
          (base || !derived->getBaseType()))
        id=wrapper(BTF_KIND_PTR,base);
      else if (base && tag==dwarf::DW_TAG_const_type) id=wrapper(BTF_KIND_CONST,base);
      else if (base && tag==dwarf::DW_TAG_volatile_type) id=wrapper(BTF_KIND_VOLATILE,base);
      else if (base && tag==dwarf::DW_TAG_restrict_type) id=wrapper(BTF_KIND_RESTRICT,base);
    } else if (isa<DIBasicType>(type)) id=one(BTF_KIND_INT,type->getName(),type->getSizeInBits());
    debugIds[type]=id;
    return id;
  }
  bool addressValue(Type *type) const {
    return (type->isPointerTy() && type->getPointerAddressSpace()==0) ||
        type->isIntegerTy(layout.getPointerSizeInBits(0));
  }
  std::optional<Address> pointer(unsigned id, Type *value) const {
    auto *type=image.type(image.strip(id));
    if (!type || !btf_is_ptr(type) || !addressValue(value)) return std::nullopt;
    return Address{type->type,0};
  }
  // An exact field boundary is useful only when overlapping alternatives
  // agree. Bitfield storage and partial accesses are not whole pointer loads.
  std::optional<unsigned> field(unsigned id, int64_t offset, unsigned bytes,
                                 std::set<unsigned> seen={}) const {
    if (offset<0 || !seen.insert(id).second) return std::nullopt;
    auto *type=image.type(image.strip(id));
    if (!type) return std::nullopt;
    if (!offset && !btf_is_struct(type) && !btf_is_union(type) && !btf_is_array(type) &&
        (!bytes || btf__resolve_size(image.data,id)==bytes)) return id;
    if (!offset && !bytes) return id;
    if (btf_is_array(type)) {
      auto *array=btf_array(type);int64_t size=btf__resolve_size(image.data,array->type);
      if (size<=0 || uint64_t(offset/size)>=array->nelems) return std::nullopt;
      return field(array->type,offset%size,bytes,seen);
    }
    if (!btf_is_struct(type) && !btf_is_union(type)) return std::nullopt;
    std::optional<unsigned> result;
    for (unsigned index=0; index<btf_vlen(type); ++index) {
      if (btf_member_bitfield_size(type,index)) continue;
      unsigned bits=btf_member_bit_offset(type,index);
      if (bits%8 || int64_t(bits/8)>offset) continue;
      unsigned member=btf_members(type)[index].type;
      int64_t size=btf__resolve_size(image.data,member), delta=offset-bits/8;
      if (size<0 || delta>=size) continue;
      auto candidate=field(member,delta,bytes,seen);
      if (!candidate) continue;
      if (result && *result!=*candidate) return std::nullopt;
      result=candidate;
    }
    return result;
  }
};

// Use normal LLVM debug nodes so recovered prototypes reach LLVM's BTF
// emitter. Recursive records are cached before their members are imported.
class DebugTypes {
  ImageTypes &types;
  DIBuilder &debug;
  DIFile *file;
  std::map<unsigned,TrackingMDRef> imported;
  std::set<unsigned> visiting;
  std::set<unsigned> invalid;
  void fail() {supported=false;invalid.insert(visiting.begin(),visiting.end());}
  DIType *pointee(unsigned id, SmallVector<Metadata *,4> &tags) {
    if (!id) return nullptr;
    auto *type=types.image.type(id);
    if (btf_is_type_tag(type)) {
      tags.push_back(MDTuple::get(file->getContext(),{
          MDString::get(file->getContext(),"btf_type_tag"),
          MDString::get(file->getContext(),types.image.name(id))}));
      return pointee(type->type,tags);
    }
    if (btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type)) {
      unsigned tag=btf_is_const(type) ? dwarf::DW_TAG_const_type :
          btf_is_volatile(type) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      return debug.createQualifiedType(tag,pointee(type->type,tags));
    }
    return get(id);
  }
public:
  bool supported=true;
  DebugTypes(ImageTypes &t, DIBuilder &d, DIFile *f) : types(t),debug(d),file(f) {}
  DIType *get(unsigned id) {
    if (!id) return nullptr;
    auto found=imported.find(id);
    if (found!=imported.end()) {
      if (invalid.count(id))supported=false;
      return cast_or_null<DIType>(found->second.get());
    }
    if (!visiting.insert(id).second) {fail();return nullptr;}
    auto *type=types.image.type(id);DIType *result=nullptr;
    // Declaration tags may apply to records, members, typedefs or function
    // parameters. Do not silently erase them from an imported prototype.
    if (types.declarationTags.count(id)) fail();
    unsigned kind=btf_kind(type);auto name=types.image.name(id);
    if (kind==BTF_KIND_INT || kind==BTF_KIND_FLOAT)
      result=debug.createBasicType(name,type->size*8,kind==BTF_KIND_FLOAT ? dwarf::DW_ATE_float :
          btf_int_encoding(type)&BTF_INT_BOOL ? dwarf::DW_ATE_boolean :
          btf_int_encoding(type)&BTF_INT_SIGNED ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned);
    else if (kind==BTF_KIND_PTR) {
      auto temporary=debug.createPointerType(nullptr,types.layout.getPointerSizeInBits(0))->clone();
      imported[id]=TrackingMDRef(temporary.get());
      SmallVector<Metadata *,4> tags;
      result=debug.createPointerType(pointee(type->type,tags),types.layout.getPointerSizeInBits(0),
          0,std::nullopt,"",debug.getOrCreateArray(tags));
      result=debug.replaceTemporary(std::move(temporary),cast<DIDerivedType>(result));
    } else if (kind==BTF_KIND_CONST || kind==BTF_KIND_VOLATILE || kind==BTF_KIND_RESTRICT) {
      unsigned tag=kind==BTF_KIND_CONST ? dwarf::DW_TAG_const_type :
          kind==BTF_KIND_VOLATILE ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      auto temporary=debug.createQualifiedType(tag,nullptr)->clone();
      imported[id]=TrackingMDRef(temporary.get());
      result=debug.replaceTemporary(std::move(temporary),debug.createQualifiedType(tag,get(type->type)));
    } else if (kind==BTF_KIND_TYPEDEF) {
      auto temporary=debug.createTypedef(nullptr,name,file,0,file)->clone();
      imported[id]=TrackingMDRef(temporary.get());
      result=debug.replaceTemporary(std::move(temporary),debug.createTypedef(get(type->type),name,file,0,file));
    }
    else if (kind==BTF_KIND_STRUCT || kind==BTF_KIND_UNION) {
      auto *record=kind==BTF_KIND_STRUCT ? debug.createStructType(file,name,file,0,type->size*8,
          0,DINode::FlagZero,nullptr,debug.getOrCreateArray({})) :
          debug.createUnionType(file,name,file,0,type->size*8,0,DINode::FlagZero,debug.getOrCreateArray({}));
      imported[id]=TrackingMDRef(record);
      SmallVector<Metadata *,16> members;
      for (unsigned index=0; index<btf_vlen(type); ++index) {
        auto member=btf_members(type)[index];DIType *value=get(member.type);
        unsigned offset=btf_member_bit_offset(type,index),bits=btf_member_bitfield_size(type,index);
        int64_t size=btf__resolve_size(types.image.data,member.type);
        StringRef spelling=btf__name_by_offset(types.image.data,member.name_off);
        if (size<0) {fail();continue;}
        members.push_back(bits ? debug.createBitFieldMemberType(record,spelling,file,0,bits,offset,
            size ? offset/(size*8)*(size*8) : offset,DINode::FlagZero,value) :
            debug.createMemberType(record,spelling,file,0,size*8,0,offset,DINode::FlagZero,value));
      }
      debug.replaceArrays(record,debug.getOrCreateArray(members));result=record;
    } else if (kind==BTF_KIND_ARRAY) {
      auto *array=btf_array(type);int64_t size=btf__resolve_size(types.image.data,id);
      result=debug.createArrayType(size<0 ? 0 : size*8,0,get(array->type),
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,array->nelems)}));
    } else if (kind==BTF_KIND_FWD)
      result=debug.createForwardDecl(btf_kflag(type) ? dwarf::DW_TAG_union_type : dwarf::DW_TAG_structure_type,
          name,file,file,0);
    else if (kind==BTF_KIND_FUNC_PROTO) {
      SmallVector<Metadata *,8> signature{get(type->type)};
      for (unsigned i=0;i<btf_vlen(type);++i)signature.push_back(get(btf_params(type)[i].type));
      result=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
    } else if (kind==BTF_KIND_ENUM || kind==BTF_KIND_ENUM64) {
      SmallVector<Metadata *,8> values;
      for (unsigned i=0;i<btf_vlen(type);++i) {
        uint64_t number=kind==BTF_KIND_ENUM ?
            (btf_kflag(type) ? uint64_t(int64_t(btf_enum(type)[i].val)) : uint32_t(btf_enum(type)[i].val)) :
            uint64_t(btf_enum64(type)[i].val_lo32) | uint64_t(btf_enum64(type)[i].val_hi32)<<32;
        auto offset=kind==BTF_KIND_ENUM ? btf_enum(type)[i].name_off : btf_enum64(type)[i].name_off;
        values.push_back(debug.createEnumerator(btf__name_by_offset(types.image.data,offset),number,!btf_kflag(type)));
      }
      auto *underlying=debug.createBasicType("",type->size*8,btf_kflag(type) ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned);
      result=debug.createEnumerationType(file,name,file,0,type->size*8,0,debug.getOrCreateArray(values),underlying);
    } else fail();
    visiting.erase(id);imported[id]=TrackingMDRef(result);return result;
  }
};

static const btf_type *prototype(ImageTypes &types, Function &function) {
  auto *scope=function.getSubprogram();
  // Imports resolve by their actual ELF symbol, including compiler-generated
  // adapters whose debug scope can still name the original source function.
  StringRef name=scope && !function.isDeclaration() ? scope->getName() : function.getName();
  auto ids=types.image.find(BTF_KIND_FUNC,name);
  if (ids.size()!=1) return nullptr;
  auto *result=types.image.type(types.image.type(ids[0])->type);
  return result && btf_is_func_proto(result) ? result : nullptr;
}
static bool matches(ImageTypes &types, Type *value, unsigned id) {
  if (!id) return value->isVoidTy();
  auto *type=types.image.type(types.image.strip(id));
  if (!type) return false;
  if (btf_is_ptr(type)) return value->isPointerTy() && value->getPointerAddressSpace()==0;
  if (!btf_is_int(type) && !btf_is_enum(type) && !btf_is_enum64(type)) return false;
  return value->isIntegerTy(type->size*8) ||
      (btf_is_int(type) && btf_int_encoding(type)&BTF_INT_BOOL && value->isIntegerTy(1));
}
static bool matches(ImageTypes &types, Function &function, const btf_type *proto) {
  if (!proto || function.isVarArg() || btf_vlen(proto)!=function.arg_size() ||
      !matches(types,function.getReturnType(),proto->type))return false;
  for (Argument &arg:function.args())
    if (!matches(types,arg.getType(),btf_params(proto)[arg.getArgNo()].type))return false;
  return true;
}
// Import declarations name the native function directly. If their generic IR
// fallback describes a native typed pointer as void*, recover the authoritative
// source prototype rather than emitting the erased pointee into object BTF.
// Definitions retain their source debug types, even after a source-level cast.
static bool erasedImportPointer(ImageTypes &types, Function &function,
                                const btf_type *proto) {
  auto *scope=function.getSubprogram();
  if (!scope || !scope->getType())return true;
  auto description=scope->getType()->getTypeArray();
  if (description.size()!=function.arg_size()+1)return true;
  auto erased=[&](unsigned id,DIType *source) {
    auto *native=types.image.type(types.image.strip(id));
    if (!native || !btf_is_ptr(native) || !types.image.strip(native->type))return false;
    std::set<DIType *> seen;
    while (source && seen.insert(source).second) {
      auto *derived=dyn_cast<DIDerivedType>(source);
      if (!derived)return true;
      if (source->getTag()==dwarf::DW_TAG_pointer_type) {
        if (!derived->getBaseType())return true;
        std::vector<std::string> nativeTags,sourceTags;
        std::set<unsigned> visited;
        for (unsigned next=native->type;next && visited.insert(next).second;) {
          auto *type=types.image.type(next);
          if (btf_is_type_tag(type))nativeTags.push_back(types.image.name(next));
          else if (!btf_is_const(type) && !btf_is_volatile(type) && !btf_is_restrict(type))break;
          next=type->type;
        }
        if (auto *annotations=dyn_cast_or_null<MDNode>(derived->getRawAnnotations()))
        for (const MDOperand &annotation:annotations->operands()) {
          auto *node=dyn_cast_or_null<MDNode>(annotation.get());
          if (!node || node->getNumOperands()!=2)continue;
          auto *kind=dyn_cast<MDString>(node->getOperand(0));
          auto *value=dyn_cast<MDString>(node->getOperand(1));
          if (kind && value && kind->getString()=="btf_type_tag")sourceTags.push_back(value->getString().str());
        }
        return nativeTags!=sourceTags;
      }
      if (source->getTag()!=dwarf::DW_TAG_typedef && source->getTag()!=dwarf::DW_TAG_const_type &&
          source->getTag()!=dwarf::DW_TAG_volatile_type && source->getTag()!=dwarf::DW_TAG_restrict_type)return true;
      source=derived->getBaseType();
    }
    return true;
  };
  if (erased(proto->type,dyn_cast_or_null<DIType>(description[0])))return true;
  for (Argument &arg:function.args())
    if (erased(btf_params(proto)[arg.getArgNo()].type,
               dyn_cast_or_null<DIType>(description[arg.getArgNo()+1])))return true;
  return false;
}

struct TypeRecovery : PassInfoMixin<TypeRecovery> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if (!path)report_fatal_error("ebpfos-btf-types requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    auto &context=module.getContext();DIBuilder debug(module,true);
    auto *file=debug.createFile("matching-image-btf",".");DebugTypes imported(types,debug,file);
    DICompileUnit *unit=nullptr;unsigned recovered=0,imports=0,values=0,fields=0,containers=0,integerPointers=0;
    bool changed=false;
    auto number=[&](int64_t value) {return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),value));};
    for (Function &function:module) {
      if (function.isIntrinsic())continue;
      auto *proto=prototype(types,function);
      bool exact=matches(types,function,proto);
      // A native declaration's erased fallback can be repaired from its
      // matching source BTF. Definitions retain existing source prototypes.
      if (exact && (!function.getSubprogram() ||
          (function.isDeclaration() && erasedImportPointer(types,function,proto)))) {
        imported.supported=true;
        SmallVector<Metadata *,8> signature{imported.get(proto->type)};
        for (Argument &arg:function.args())signature.push_back(imported.get(btf_params(proto)[arg.getArgNo()].type));
        auto functionIds=types.image.find(BTF_KIND_FUNC,function.getName());
        bool declTags=functionIds.size()==1 && types.declarationTags.count(functionIds[0]);
        if (imported.supported && !declTags) {
          if (!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS matching BTF",true,"",0);
          auto flags=DISubprogram::SPFlagOptimized;
          if (!function.isDeclaration())flags |= DISubprogram::SPFlagDefinition;
          if (function.hasLocalLinkage())flags |= DISubprogram::SPFlagLocalToUnit;
          auto *scope=debug.createFunction(file,function.getName(),function.getName(),file,0,
              debug.createSubroutineType(debug.getOrCreateTypeArray(signature)),0,DINode::FlagPrototyped,flags);
          if (!function.isDeclaration())scope->replaceUnit(unit);
          function.setSubprogram(scope);
          if (!function.isDeclaration())for (Argument &arg:function.args()) {
            StringRef name=btf__name_by_offset(types.image.data,btf_params(proto)[arg.getArgNo()].name_off);
            auto *variable=debug.createParameterVariable(scope,name.empty() ? "arg"+std::to_string(arg.getArgNo()) : name.str(),arg.getArgNo()+1,
                file,0,cast<DIType>(signature[arg.getArgNo()+1]),true);
            debug.insertDbgValueIntrinsic(&arg,variable,debug.createExpression(),DILocation::get(context,0,0,scope),
                &*function.getEntryBlock().getFirstInsertionPt());
          }
          for (Instruction &instruction:instructions(function))
            if (!instruction.getDebugLoc())instruction.setDebugLoc(DebugLoc(DILocation::get(context,0,0,scope)));
          if (function.isDeclaration())++imports;else ++recovered;
          changed=true;
        }
      }
      if (function.isDeclaration())continue;
      DenseMap<Value *,Address> facts;DenseMap<Value *,Address> expected;
      DenseMap<Value *,Address> descriptions;
      SmallPtrSet<Value *,16> ambiguous;
      auto describe=[&](Value *value,Address fact) {
        auto found=descriptions.find(value);
        if (found!=descriptions.end() && found->second!=fact)ambiguous.insert(value);
        else descriptions.try_emplace(value,fact);
      };
      if (exact) {
        for (Argument &arg:function.args())if (auto fact=types.pointer(btf_params(proto)[arg.getArgNo()].type,arg.getType()))facts[&arg]=*fact;
        for (BasicBlock &block:function)if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
          if (ret->getReturnValue())if (auto fact=types.pointer(proto->type,ret->getReturnValue()->getType()))expected[ret->getReturnValue()]=*fact;
      }
      for (Instruction &instruction:instructions(function)) {
        if (auto *value=dyn_cast<DbgValueInst>(&instruction)) {
          if (value->getExpression()->getNumElements() || value->getNumVariableLocationOps()!=1)continue;
          auto *location=value->getValue();if (!location)continue;
          if (auto fact=types.pointer(types.fromDebug(value->getVariable()->getType()),location->getType())) {
            if (isa<Argument>(location)) {
              if (value->getVariable()->getScope()==function.getSubprogram() && value->getVariable()->getArg())
                describe(location,*fact);
            } else describe(location,*fact);
          }
        } else if (auto *decl=dyn_cast<DbgDeclareInst>(&instruction)) {
          if (decl->getExpression()->getNumElements())continue;
          unsigned id=types.fromDebug(decl->getVariable()->getType());
          if (id && isa_and_nonnull<AllocaInst>(decl->getAddress()))describe(decl->getAddress(),Address{id,0});
        }
      }
      for (auto &description:descriptions) {
        if (ambiguous.count(description.first))continue;
        auto *value=description.first;
        if (isa<Argument>(value) || isa<AllocaInst>(value) || isa<LoadInst>(value) || isa<CallInst>(value))
          facts.try_emplace(value,description.second);
        else expected.try_emplace(value,description.second);
      }
      // Recompute derived facts until stable. Only exact homogeneous joins,
      // full pointer-width conversions and constant address offsets qualify.
      bool progress=true;SmallPtrSet<Instruction *,16> containerValues;
      while (progress) {
        progress=false;
        for (Instruction &instruction:instructions(function)) {
          if (!types.addressValue(instruction.getType()) || facts.count(&instruction))continue;
          std::optional<Address> fact;
          auto copy=[&](Value *value) {auto found=facts.find(value);if (found!=facts.end())fact=found->second;};
          if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction)) {
            APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
            if (gep->accumulateConstantOffset(types.layout,offset) && offset.isSignedIntN(64)) {
              copy(gep->getPointerOperand());
              if (fact) {int64_t next;if (__builtin_add_overflow(fact->offset,offset.getSExtValue(),&next))fact.reset();else fact->offset=next;}
            }
          } else if (auto *conversion=dyn_cast<CastInst>(&instruction)) {
            if ((isa<PtrToIntInst>(conversion) || isa<IntToPtrInst>(conversion) || isa<BitCastInst>(conversion)) &&
                types.addressValue(conversion->getOperand(0)->getType()))copy(conversion->getOperand(0));
          } else if (auto *binary=dyn_cast<BinaryOperator>(&instruction)) {
            auto *constant=dyn_cast<ConstantInt>(binary->getOperand(1));
            if (constant && constant->getValue().isSignedIntN(64) &&
                (binary->getOpcode()==Instruction::Add || binary->getOpcode()==Instruction::Sub)) {
              copy(binary->getOperand(0));
              if (fact) {int64_t next;bool overflow=binary->getOpcode()==Instruction::Add ?
                  __builtin_add_overflow(fact->offset,constant->getSExtValue(),&next) :
                  __builtin_sub_overflow(fact->offset,constant->getSExtValue(),&next);
                if (overflow)fact.reset();else fact->offset=next;}
            }
          } else if (auto *load=dyn_cast<LoadInst>(&instruction)) {
            auto address=facts.find(load->getPointerOperand());
            if (address!=facts.end())if (auto member=types.field(address->second.object,address->second.offset,
                types.layout.getTypeStoreSize(load->getType()).getFixedValue()))fact=types.pointer(*member,load->getType());
          } else if (auto *call=dyn_cast<CallInst>(&instruction)) {
            if (auto *callee=call->getCalledFunction())if (auto *calleeProto=prototype(types,*callee))
              if (matches(types,*callee,calleeProto))fact=types.pointer(calleeProto->type,call->getType());
          } else if (isa<PHINode>(instruction) || isa<SelectInst>(instruction)) {
            SmallVector<Value *,8> inputs;
            if (auto *phi=dyn_cast<PHINode>(&instruction))for (Value *value:phi->incoming_values())inputs.push_back(value);
            else {auto *select=cast<SelectInst>(&instruction);inputs={select->getTrueValue(),select->getFalseValue()};}
            bool complete=true;
            for (Value *value:inputs) {
              if (value==&instruction || isa<ConstantPointerNull>(value))continue;
              auto found=facts.find(value);
              if (found==facts.end() || (fact && *fact!=found->second)) {complete=false;break;}
              fact=found->second;
            }
            if (!complete)fact.reset();
          }
          if (!fact)continue;
          auto destination=expected.find(&instruction);
          if (destination!=expected.end() && fact->offset<0 && fact->offset!=INT64_MIN) {
            auto child=types.field(destination->second.object,-fact->offset,0);
            if (child && types.image.strip(*child)==types.image.strip(fact->object)) {
              fact=destination->second;containerValues.insert(&instruction);
            }
          }
          facts[&instruction]=*fact;progress=true;
        }
      }
      for (Argument &arg:function.args()) {
        auto found=facts.find(&arg);
        if (found==facts.end()) {
          if (function.getAttributes().hasParamAttr(arg.getArgNo(),"ebpfos.btf.pointee")) {
            function.removeParamAttr(arg.getArgNo(),"ebpfos.btf.pointee");changed=true;
          }
          continue;
        }
        auto attr=Attribute::get(context,"ebpfos.btf.pointee",std::to_string(found->second.object));
        if (function.getAttributes().getParamAttr(arg.getArgNo(),"ebpfos.btf.pointee")!=attr) {arg.addAttr(attr);changed=true;}
      }
      for (Instruction &instruction:instructions(function)) {
        // Recompute pass-owned descriptions; facts from a previous run must
        // not survive when their inputs or the matching BTF have changed.
        for (const char *key:{"ebpfos.btf.pointee","ebpfos.btf.access","ebpfos.btf.container"})
          if (instruction.getMetadata(key)) {instruction.setMetadata(key,nullptr);changed=true;}
        auto found=facts.find(&instruction);
        if (found!=facts.end()) {
          auto *description=MDNode::get(context,{number(found->second.object),number(found->second.offset)});
          if (instruction.getMetadata("ebpfos.btf.pointee")!=description) {
            instruction.setMetadata("ebpfos.btf.pointee",description);changed=true;
          }
          ++values;integerPointers+=instruction.getType()->isIntegerTy();
        }
        Value *address=nullptr;Type *value=nullptr;
        if (auto *load=dyn_cast<LoadInst>(&instruction)) {address=load->getPointerOperand();value=load->getType();}
        if (auto *store=dyn_cast<StoreInst>(&instruction)) {address=store->getPointerOperand();value=store->getValueOperand()->getType();}
        auto origin=facts.find(address);
        if (origin!=facts.end())if (auto member=types.field(origin->second.object,origin->second.offset,
            types.layout.getTypeStoreSize(value).getFixedValue())) {
          auto *description=MDNode::get(context,{number(origin->second.object),number(origin->second.offset),number(*member)});
          if (instruction.getMetadata("ebpfos.btf.access")!=description) {
            instruction.setMetadata("ebpfos.btf.access",description);changed=true;
          }
          ++fields;
        }
        if (containerValues.count(&instruction)) {
          auto *description=MDNode::get(context,{MDString::get(context,"enclosing-allocation-required")});
          if (instruction.getMetadata("ebpfos.btf.container")!=description) {
            instruction.setMetadata("ebpfos.btf.container",description);changed=true;
          }
          ++containers;
        }
      }
    }
    debug.finalize();
    if ((recovered || imports) && !module.getModuleFlag("Debug Info Version"))
      module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    if (verifyModule(module,&errs()))report_fatal_error("BTF recovery produced invalid LLVM debug information");
    outs()<<json::Value(json::Object{{"prototypes",recovered},{"import_prototypes",imports},{"pointer_values",values},
        {"integer_pointer_values",integerPointers},{"field_accesses",fields},{"container_relations",containers}})<<'\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};


}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-btf-types",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if (name!="ebpfos-btf-types")return false;
        passes.addPass(TypeRecovery());return true;
      });}};
}
