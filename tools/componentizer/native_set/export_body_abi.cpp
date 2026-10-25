// SPDX-License-Identifier: GPL-2.0-only
// Export the actual optimized Linux body through an ordinary C entry. No
// missing argument values or function bodies are reconstructed.
#include "declarations.h"
#include "debug_scalar_arguments.h"
#include "source_formal_annotations.h"
#include "scalar_boundary.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/TargetParser/Triple.h"

#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
#include <optional>

using namespace llvm;

static bool registers(Type *type, bool result = false) {
  return (result && type->isVoidTy()) || type->isPointerTy() ||
         (type->isIntegerTy() && type->getIntegerBitWidth() <= 64);
}

static bool scalar(DIType *type) {
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second ||
        (derived->getTag() != dwarf::DW_TAG_typedef &&
         derived->getTag() != dwarf::DW_TAG_const_type)) return false;
    type = derived->getBaseType();
  }
  auto *basic = dyn_cast_or_null<DIBasicType>(type);
  return (basic && (basic->getEncoding() == dwarf::DW_ATE_signed ||
      basic->getEncoding() == dwarf::DW_ATE_unsigned || basic->getEncoding() == dwarf::DW_ATE_boolean ||
      basic->getEncoding() == dwarf::DW_ATE_signed_char || basic->getEncoding() == dwarf::DW_ATE_unsigned_char)) ||
      (isa_and_nonnull<DICompositeType>(type) && type->getTag() == dwarf::DW_TAG_enumeration_type);
}

// A missing logical pointer is not a physical pointer argument. Accept it
// only when the entry debug binding explicitly marks the whole value erased,
// with no source contract to discard. Every physical input is mapped below.
static bool erasedPointer(Function &body, unsigned index, DIType *type) {
  DIType *description = type;
  std::set<DIType *> seen;
  for (DIType *node = type; node && seen.insert(node).second;) {
    if (auto *derived = dyn_cast<DIDerivedType>(node)) {
      if (!derived->getAnnotations().empty()) return false;
      node = derived->getBaseType();
    } else {
      auto *record = dyn_cast<DICompositeType>(node);
      if (record && !record->getAnnotations().empty()) return false;
      break;
    }
  }
  seen.clear();
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty()) return false;
    if (derived->getTag() == dwarf::DW_TAG_pointer_type) {
      auto *record = dyn_cast_or_null<DICompositeType>(derived->getBaseType());
      if (derived->getSizeInBits() != 64 || (record && !record->getAnnotations().empty())) return false;
      bool found = false;
      for (Instruction &instruction : body.getEntryBlock()) {
        auto *value = isa<DbgAssignIntrinsic>(instruction) ? nullptr : dyn_cast<DbgValueInst>(&instruction);
        if (!value) {
          if (!isa<DbgInfoIntrinsic>(instruction) && !isa<AllocaInst>(instruction)) break;
          continue;
        }
        auto *variable = value->getVariable();
        if (variable->getScope() != body.getSubprogram() || variable->getArg() != index + 1) continue;
        if (variable->getType() != description || !variable->getAnnotations().empty() ||
            value->getNumVariableLocationOps() != 1 || value->getExpression()->getNumElements()) return false;
        auto *erased = dyn_cast_or_null<PoisonValue>(value->getValue());
        if (!erased || !erased->getType()->isPointerTy() || erased->getType()->getPointerAddressSpace()) return false;
        found = true;
      }
      return found;
    }
    if (derived->getTag() != dwarf::DW_TAG_typedef && derived->getTag() != dwarf::DW_TAG_const_type &&
        derived->getTag() != dwarf::DW_TAG_volatile_type) return false;
    type = derived->getBaseType();
  }
  return false;
}

static bool registerType(DIType *source, Type *physical) {
  if (!source) return physical->isVoidTy();
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast<DIDerivedType>(source)) {
    if (derived->getTag() == dwarf::DW_TAG_pointer_type)
      return physical->isPointerTy();
    if (!seen.insert(source).second ||
        (derived->getTag() != dwarf::DW_TAG_typedef &&
         derived->getTag() != dwarf::DW_TAG_const_type &&
         derived->getTag() != dwarf::DW_TAG_volatile_type)) return false;
    source = derived->getBaseType();
    if (!source) return false;
  }
  if (source->getTag() == dwarf::DW_TAG_enumeration_type) {
    auto *enumeration = dyn_cast<DICompositeType>(source);
    return enumeration && enumeration->getBaseType() && registerType(enumeration->getBaseType(), physical);
  }
  auto *basic = dyn_cast<DIBasicType>(source);
  return basic && physical->isIntegerTy() && scalar(basic) &&
      (physical->getIntegerBitWidth() == basic->getSizeInBits() ||
       (physical->isIntegerTy(1) && basic->getEncoding() == dwarf::DW_ATE_boolean));
}

// Recover only ordinary C register types for formals that IPO removed. The
// live-formal mapping and erased-pointer witnesses below remain mandatory.
static Type *sourceRegister(DIType *source, LLVMContext &context) {
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(source)) {
    if (!seen.insert(source).second || !derived->getAnnotations().empty()) return nullptr;
    if (derived->getTag() == dwarf::DW_TAG_pointer_type)
      return derived->getSizeInBits() == 64 ? PointerType::get(context, 0) : nullptr;
    if (derived->getTag() != dwarf::DW_TAG_typedef &&
        derived->getTag() != dwarf::DW_TAG_const_type &&
        derived->getTag() != dwarf::DW_TAG_volatile_type) return nullptr;
    source = derived->getBaseType();
  }
  if (auto *enumeration = dyn_cast_or_null<DICompositeType>(source))
    return enumeration->getTag() == dwarf::DW_TAG_enumeration_type ?
        sourceRegister(enumeration->getBaseType(), context) : nullptr;
  auto *basic = dyn_cast_or_null<DIBasicType>(source);
  if (!basic || !scalar(basic)) return nullptr;
  unsigned bits = basic->getEncoding() == dwarf::DW_ATE_boolean ? 1 : basic->getSizeInBits();
  return bits && bits <= 64 ? IntegerType::get(context, bits) : nullptr;
}

struct RecordField { DIType *type; uint64_t offset, width; };
// Project only complete, ordinary value records. Each leaf remains a typed
// pointer or a same-width integer. A union with several alternatives, padding
// and field contracts need a separate representation.
static bool recordFields(DIType *type, SmallVectorImpl<RecordField> &fields,
                         uint64_t base, std::set<DIType *> &active) {
  if (!type || !active.insert(type).second) return false;
  auto done = [&](bool okay) { active.erase(type); return okay; };
  if (auto *alias = dyn_cast<DIDerivedType>(type)) {
    auto tag = alias->getTag();
    if (tag == dwarf::DW_TAG_pointer_type) {
      if (alias->getSizeInBits() != 64) return done(false);
      // Keep the exact pointer node, including all pointee/type tags.
      fields.push_back({type, base, 64}); return done(true);
    }
    if (!alias->getAnnotations().empty()) return done(false);
    if (tag == dwarf::DW_TAG_typedef || tag == dwarf::DW_TAG_const_type ||
        tag == dwarf::DW_TAG_volatile_type || tag == dwarf::DW_TAG_restrict_type)
      return done(recordFields(alias->getBaseType(), fields, base, active));
    return done(false);
  }
  auto *record = dyn_cast<DICompositeType>(type);
  if (!record) {
    if (!scalar(type) || !type->getSizeInBits() || type->getSizeInBits() > 64)
      return done(false);
    fields.push_back({type, base, type->getSizeInBits()}); return done(true);
  }
  if (record->getTag() == dwarf::DW_TAG_enumeration_type) {
    if (!record->getAnnotations().empty() || !record->getSizeInBits() || record->getSizeInBits() > 64)
      return done(false);
    fields.push_back({type, base, record->getSizeInBits()}); return done(true);
  }
  bool singleUnion = record->getTag() == dwarf::DW_TAG_union_type && record->getElements().size() == 1;
  if ((record->getTag() != dwarf::DW_TAG_structure_type && !singleUnion) || record->isForwardDecl() ||
      !record->getAnnotations().empty() || !record->getSizeInBits() ||
      record->getSizeInBits() > 128 || record->getElements().empty()) return done(false);
  uint64_t end = 0;
  for (auto *node : record->getElements()) {
    auto *field = dyn_cast<DIDerivedType>(node);
    if (!field || field->getTag() != dwarf::DW_TAG_member || field->isBitField() ||
        field->isStaticMember() || !field->getAnnotations().empty() ||
        field->getOffsetInBits() != end || !field->getSizeInBits() ||
        !field->getBaseType() ||
        field->getSizeInBits() > record->getSizeInBits() - end ||
        !recordFields(field->getBaseType(), fields, base + end, active) || fields.empty() ||
        fields.back().offset + fields.back().width != base + end + field->getSizeInBits()) return done(false);
    end += field->getSizeInBits();
  }
  return done(end == record->getSizeInBits());
}

static SmallVector<RecordField, 4> recordFields(DIType *type) {
  DIType *storage = type; std::set<DIType *> seen;
  while (auto *alias = dyn_cast_or_null<DIDerivedType>(storage)) {
    auto tag = alias->getTag();
    if (!seen.insert(storage).second || !alias->getAnnotations().empty() ||
        (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
         tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type)) return {};
    storage = alias->getBaseType();
  }
  if (!isa_and_nonnull<DICompositeType>(storage) ||
      storage->getTag() != dwarf::DW_TAG_structure_type) return {};
  SmallVector<RecordField, 4> fields; seen.clear();
  if (!recordFields(type, fields, 0, seen)) fields.clear();
  return fields;
}

// The ordinary ABI projector already proves the entire record's layout.
// Pure native-contract inference additionally excludes pointer-bearing leaves
// and partial representations; it never treats an integer carrier as proof
// that the source value or its object has an integer-only contract.
static bool scalarValueRecord(Type *physical, DIType *source) {
  if(!physical->isIntegerTy() || physical->getIntegerBitWidth()>64)return false;
  auto fields=recordFields(source);
  if(fields.empty() || fields.back().offset+fields.back().width!=physical->getIntegerBitWidth())return false;
  for(auto field:fields)
    if(!ebpfos::native_set::scalarResultInteger(field.type,
        IntegerType::get(physical->getContext(),field.width)))return false;
  return true;
}

// A scalar-only C value record can be passed in one machine integer register.
// Describe that actual optimized register at the native entry, without
// reconstructing a record or erasing any pointer-valued member capability.
static bool scalarRecord(DIType *source, std::set<DIType *> &seen) {
  if (!source || !seen.insert(source).second) return false;
  if (auto *derived = dyn_cast<DIDerivedType>(source); derived && !derived->getAnnotations().empty()) return false;
  if (auto *record = dyn_cast<DICompositeType>(source); record && !record->getAnnotations().empty()) return false;
  if (scalar(source)) return true;
  if (auto *derived = dyn_cast<DIDerivedType>(source)) {
    unsigned tag = derived->getTag();
    return (tag == dwarf::DW_TAG_typedef || tag == dwarf::DW_TAG_const_type ||
            tag == dwarf::DW_TAG_volatile_type) && scalarRecord(derived->getBaseType(), seen);
  }
  auto *record = dyn_cast<DICompositeType>(source);
  if (!record || record->isForwardDecl() || !record->getSizeInBits() ||
      record->getSizeInBits() > 64) return false;
  if (record->getTag() == dwarf::DW_TAG_array_type) {
    if (record->getFlags() & DINode::FlagVector) return false;
    auto *element = record->getBaseType();
    auto *storage = element;
    std::set<DIType *> qualifiers;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(storage)) {
      unsigned tag = derived->getTag();
      if (!qualifiers.insert(storage).second || !derived->getAnnotations().empty() || (tag != dwarf::DW_TAG_typedef &&
          tag != dwarf::DW_TAG_const_type && tag != dwarf::DW_TAG_volatile_type)) return false;
      storage = derived->getBaseType();
    }
    // Ordinary integer elements preserve every bit pattern. Boolean and
    // vector representations need a separate checked value ABI.
    auto *integer = dyn_cast_or_null<DIBasicType>(storage);
    if (!integer || (integer->getEncoding() != dwarf::DW_ATE_signed &&
        integer->getEncoding() != dwarf::DW_ATE_unsigned &&
        integer->getEncoding() != dwarf::DW_ATE_signed_char &&
        integer->getEncoding() != dwarf::DW_ATE_unsigned_char)) return false;
    auto *range = record->getElements().size() == 1 ?
        dyn_cast_or_null<DISubrange>(record->getElements()[0]) : nullptr;
    auto *count = range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
    auto *lower = range ? range->getLowerBound().dyn_cast<ConstantInt *>() : nullptr;
    return storage && storage->getSizeInBits() && count && count->getValue().isStrictlyPositive() &&
        count->getValue().ule(64) && (!range->getRawLowerBound() || (lower && lower->isZero())) &&
        !range->getRawUpperBound() && !range->getRawStride() &&
        !record->getRawDataLocation() && !record->getRawAssociated() &&
        !record->getRawAllocated() && !record->getRawRank() &&
        storage->getSizeInBits() <= 64 / count->getZExtValue() &&
        storage->getSizeInBits() * count->getZExtValue() == record->getSizeInBits() &&
        scalarRecord(element, seen);
  }
  if (record->getTag() != dwarf::DW_TAG_structure_type) return false;
  bool memberSeen = false;
  SmallVector<std::pair<uint64_t, uint64_t>, 8> spans;
  for (DINode *node : record->getElements()) {
    auto *member = dyn_cast<DIDerivedType>(node);
    if (!member || member->getTag() != dwarf::DW_TAG_member || member->isStaticMember() ||
        !member->getAnnotations().empty() || !member->getSizeInBits() ||
        member->getOffsetInBits() > record->getSizeInBits() ||
        member->getSizeInBits() > record->getSizeInBits() - member->getOffsetInBits()) return false;
    uint64_t begin = member->getOffsetInBits(), end = begin + member->getSizeInBits();
    for (auto [priorBegin, priorEnd] : spans)
      if (begin < priorEnd && priorBegin < end) return false;
    spans.push_back({begin, end});
    if (member->isBitField()) {
      DIType *storage = member->getBaseType(); std::set<DIType *> qualifiers;
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(storage)) {
        unsigned tag = derived->getTag();
        if (!qualifiers.insert(storage).second || !derived->getAnnotations().empty() ||
            (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
             tag != dwarf::DW_TAG_volatile_type)) return false;
        storage = derived->getBaseType();
      }
      auto *integer = dyn_cast_or_null<DIBasicType>(storage);
      if (!integer || !integer->getSizeInBits() || integer->getSizeInBits() > 64 ||
          member->getSizeInBits() > integer->getSizeInBits() ||
          (integer->getEncoding() != dwarf::DW_ATE_signed &&
           integer->getEncoding() != dwarf::DW_ATE_unsigned &&
           integer->getEncoding() != dwarf::DW_ATE_signed_char &&
           integer->getEncoding() != dwarf::DW_ATE_unsigned_char &&
           !(integer->getEncoding() == dwarf::DW_ATE_boolean && member->getSizeInBits() == 1))) return false;
      // The entire native register is retained, including padding. No field
      // is reconstructed, masked, extended or used as a pointer capability.
      memberSeen = true; continue;
    }
    auto branch = seen;
    if (!scalarRecord(member->getBaseType(), branch)) return false;
    memberSeen = true;
  }
  return memberSeen;
}

// The supported SysV INTEGER subset has ordinary integer leaves, naturally
// aligned at every offset. Packed/bitfield, floating, enum and pointer records
// need their explicit existing value witnesses rather than this ABI fallback.
static bool publicIntegerWord(DIType *type,uint64_t offset=0) {
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
    auto tag=alias->getTag();
    if(!alias->getAnnotations().empty() || (tag!=dwarf::DW_TAG_typedef &&
        tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type))return false;
    type=alias->getBaseType();
  }
  if(auto *basic=dyn_cast_or_null<DIBasicType>(type)) {
    unsigned bits=basic->getSizeInBits();
    return (bits==8 || bits==16 || bits==32 || bits==64) && !(offset%bits) &&
        (basic->getEncoding()==dwarf::DW_ATE_signed || basic->getEncoding()==dwarf::DW_ATE_unsigned ||
         basic->getEncoding()==dwarf::DW_ATE_signed_char || basic->getEncoding()==dwarf::DW_ATE_unsigned_char);
  }
  auto *record=dyn_cast_or_null<DICompositeType>(type);if(!record)return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=record->getBaseType();DIType *storage=element;
    while(auto *alias=dyn_cast_or_null<DIDerivedType>(storage))storage=alias->getBaseType();
    if(!storage || !storage->getSizeInBits())return false;
    for(uint64_t at=0;at<record->getSizeInBits();at+=storage->getSizeInBits())
      if(!publicIntegerWord(element,offset+at))return false;
    return true;
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(DINode *node:record->getElements()) {
    auto *field=dyn_cast<DIDerivedType>(node);
    if(!field || field->getTag()!=dwarf::DW_TAG_member || field->isBitField() ||
        !publicIntegerWord(field->getBaseType(),offset+field->getOffsetInBits()))return false;
  }
  return true;
}

// A public SysV C interface fixes the source argument order even when Clang
// describes a by-value word only through its stack home. That home may already
// contain a modified value; it is not evidence for the incoming SSA bits.
// Recover only the C ABI's unchanged one-word scalar record, with a complete
// source formal and no hidden/special parameter convention. Private/IPO
// interfaces still require their existing value/fragment witnesses.
static void publicRecordFormals(Function &body,
    SmallVectorImpl<DILocalVariable *> &variables, SmallVectorImpl<uint64_t> &fragments,
    bool completeRegisters = false) {
  auto *scope=body.getSubprogram();
  if(!scope || !scope->getType() || scope->isLocalToUnit() || !scope->getUnit() ||
      !body.hasExternalLinkage() || body.getCallingConv()!=CallingConv::C || body.isVarArg() ||
      body.getAddressSpace() || body.hasFnAttribute(Attribute::Naked))return;
  Triple target(body.getParent()->getTargetTriple());
  const auto &layout=body.getParent()->getDataLayout();
  if(target.getArch()!=Triple::x86_64 || !target.isOSLinux() ||
      !layout.isLittleEndian() || layout.getPointerSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0) ||
      (scope->getType()->getCC() && scope->getType()->getCC()!=dwarf::DW_CC_normal))return;
  switch(scope->getUnit()->getSourceLanguage()) {
  case dwarf::DW_LANG_C: case dwarf::DW_LANG_C89: case dwarf::DW_LANG_C99:
  case dwarf::DW_LANG_C11: case dwarf::DW_LANG_C17: break;
  default:return;
  }
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=body.arg_size()+1)return;
  for(Argument &a:body.args()) {
    if(variables[a.getArgNo()] && variables[a.getArgNo()]->getArg()!=a.getArgNo()+1)return;
    for(Attribute attr:body.getAttributes().getParamAttrs(a.getArgNo()))
      if(attr.hasAttribute(Attribute::ByVal) || attr.hasAttribute(Attribute::ByRef) ||
          attr.hasAttribute(Attribute::StructRet) || attr.hasAttribute(Attribute::InAlloca) ||
          attr.hasAttribute(Attribute::Preallocated) || attr.hasAttribute(Attribute::InReg) ||
          attr.hasAttribute(Attribute::Nest) || attr.hasAttribute(Attribute::SwiftSelf) ||
          attr.hasAttribute(Attribute::SwiftError))return;
  }
  for(Argument &a:body.args()) {
    unsigned index=a.getArgNo();if(variables[index])continue;
    auto *type=dyn_cast_or_null<DIType>(signature[index+1]);
    if (completeRegisters && registerType(type,a.getType())) {
      // An externally callable, unchanged C ABI fixes this formal's
      // position even if optimization describes its current value with a
      // loop PHI instead of the incoming SSA argument. This is a source
      // type witness, not a reconstruction of that later value.
      DILocalVariable *formal=nullptr;bool valid=true;
      for (Instruction &instruction:instructions(body))
        if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction)) {
          auto *variable=value->getVariable();
          if(variable->getScope()!=scope || variable->getArg()!=index+1)continue;
          if(variable->getType()!=type || !variable->getAnnotations().empty() ||
              (formal && formal!=variable)){valid=false;break;}
          formal=variable;
        }
      if(valid && formal) {
        variables[index]=formal;fragments[index]=~uint64_t(0);
      }
      continue;
    }
    if(!a.getType()->isIntegerTy())continue;
    unsigned bits=a.getType()->getIntegerBitWidth();
    if(bits!=8 && bits!=16 && bits!=32 && bits!=64)continue;
    std::set<DIType *> seen;
    if(!type || registerType(type,a.getType()) || !scalarRecord(type,seen))continue;
    DIType *record=type;while(auto *alias=dyn_cast<DIDerivedType>(record))record=alias->getBaseType();
    if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->getSizeInBits()!=bits ||
        record->getAlignInBits()>64 || !publicIntegerWord(type))continue;
    DILocalVariable *formal=nullptr;bool valid=true;
    for(Instruction &instruction:body.getEntryBlock()) {
      auto *declare=dyn_cast<DbgDeclareInst>(&instruction);if(!declare)continue;
      auto *variable=declare->getVariable();
      if(variable->getScope()!=scope || variable->getArg()!=index+1)continue;
      int64_t offset=0;
      auto *storage=dyn_cast_or_null<AllocaInst>(GetPointerBaseWithConstantOffset(declare->getAddress(),offset,layout));
      auto *count=storage?dyn_cast<ConstantInt>(storage->getArraySize()):nullptr;
      if(variable->getType()!=type || !variable->getAnnotations().empty() ||
          declare->getExpression()->getNumElements() || !storage || offset ||
          storage->getAddressSpace() || !count || !count->isOne() ||
          !storage->getAllocatedType()->isSized() ||
          layout.getTypeAllocSize(storage->getAllocatedType()).isScalable() ||
          layout.getTypeAllocSize(storage->getAllocatedType()).getFixedValue()*8!=bits ||
          (formal && formal!=variable)){valid=false;break;}
      formal=variable;
    }
    if(valid && formal) {
      variables[index]=formal;fragments[index]=bits==64?~uint64_t(0):(uint64_t(1)<<bits)-1;
    }
  }
}

static DIType *physicalDescription(DIBuilder &debug, DIType *source, Type *physical, bool &adapted,
                                   bool pointerArgument = false) {
  if (registerType(source, physical)) return source;
  auto fields = recordFields(source);
  if (pointerArgument && physical->isPointerTy() && !physical->getPointerAddressSpace() &&
      fields.size() == 1 && fields[0].offset == 0 &&
      registerType(fields[0].type, physical)) {
    adapted = true; return fields[0].type;
  }
  DIType *storage = source;
  std::set<DIType *> qualifiers;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(storage)) {
    unsigned tag = derived->getTag();
    if (!qualifiers.insert(storage).second || (tag != dwarf::DW_TAG_typedef &&
        tag != dwarf::DW_TAG_const_type && tag != dwarf::DW_TAG_volatile_type)) return nullptr;
    storage = derived->getBaseType();
  }
  std::set<DIType *> seen;
  if (!physical->isIntegerTy() || physical->getIntegerBitWidth() > 64 || !source ||
      !storage || storage->getSizeInBits() != physical->getIntegerBitWidth() || !scalarRecord(source, seen)) return nullptr;
  adapted = true;
  return debug.createBasicType("__ebpfos_value_u" + std::to_string(physical->getIntegerBitWidth()),
      physical->getIntegerBitWidth(), dwarf::DW_ATE_unsigned);
}

// Debug fragments must cover a complete source value in the same register
// bit positions. A fragment is not a license to recover an omitted field.
static Argument *registerSlice(Value *value, unsigned &offset, unsigned &width, unsigned depth = 0) {
  if (depth > 16 || !value->getType()->isIntegerTy()) return nullptr;
  width = value->getType()->getIntegerBitWidth();
  if (auto *arg = dyn_cast<Argument>(value)) { offset = 0; return arg; }
  if (auto *shift = dyn_cast<BinaryOperator>(value); shift && shift->getOpcode() == Instruction::LShr) {
    auto *count = dyn_cast<ConstantInt>(shift->getOperand(1)); unsigned prior;
    auto *arg = count ? registerSlice(shift->getOperand(0), offset, prior, depth + 1) : nullptr;
    if (!arg || count->getValue().uge(prior)) return nullptr;
    offset += count->getZExtValue(); width = prior - count->getZExtValue(); return arg;
  }
  if (auto *cast = dyn_cast<CastInst>(value); cast && cast->getOpcode() == Instruction::Trunc) {
    unsigned prior; auto *arg = registerSlice(cast->getOperand(0), offset, prior, depth + 1);
    if (!arg || width > prior) return nullptr;
    return arg;
  }
  return nullptr;
}

static bool registerFragment(DbgValueInst &value, Argument *&argument, uint64_t &mask) {
  auto *expression = value.getExpression();
  auto fragment = expression->getFragmentInfo();
  if (!fragment || !fragment->SizeInBits || fragment->OffsetInBits >= 64 ||
      fragment->SizeInBits > 64 - fragment->OffsetInBits) return false;
  auto operations = expression->getElements();
  // LLVM emits unsigned truncation conversions for scalar record fields.
  // Accept only that exact value-preserving low-bit extraction plus fragment.
  unsigned offset = 0, width = 0;
  argument = registerSlice(value.getValue(), offset, width);
  if (!argument || offset != fragment->OffsetInBits || width < fragment->SizeInBits) return false;
  if (operations.size() == 10) {
    if (operations[0] != dwarf::DW_OP_LLVM_convert || operations[1] != value.getValue()->getType()->getIntegerBitWidth() ||
        operations[2] != dwarf::DW_ATE_unsigned || operations[3] != dwarf::DW_OP_LLVM_convert ||
        operations[4] != fragment->SizeInBits || operations[5] != dwarf::DW_ATE_unsigned ||
        operations[6] != dwarf::DW_OP_stack_value) return false;
  } else if (operations.size() != 3) return false;
  unsigned end = operations.size() - 3;
  if (operations[end] != dwarf::DW_OP_LLVM_fragment || operations[end + 1] != fragment->OffsetInBits ||
      operations[end + 2] != fragment->SizeInBits) return false;
  mask = fragment->SizeInBits == 64 ? ~uint64_t(0) :
      ((uint64_t(1) << fragment->SizeInBits) - 1) << fragment->OffsetInBits;
  return true;
}

int main(int argc, char **argv) {
  if (argc != 6 && argc != 7) {
    errs() << "usage: export-body-abi NATIVE_MEMBER BASE_DEF FUNCTIONS_OR_--all_OR_--all-interfaces_OR_--interfaces=FILE_OR_--scalar-interfaces=FILE_OR_--source-interfaces=FILE OUTPUT_BC DEFINITION_FRAGMENT [SYMBOL_PREFIX]\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic error;
  auto native = parseIRFile(argv[1], error, context);
  if (!native) { error.print("export-body-abi", errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2]);
  SmallVector<std::string, 32> requests;
  StringRef selection(argv[3]);
  bool scalarImports=selection.starts_with("--scalar-interfaces=");
  bool sourceInterfaces=selection.starts_with("--source-interfaces=");
  bool interfaces = sourceInterfaces || scalarImports || selection == "--all-interfaces" || selection.starts_with("--interfaces=");
  if (selection == "--all" || selection == "--all-interfaces") {
    // One physical boundary per registered native symbol. Source aliases
    // share its export; matching ordinary C ABIs retain their direct entry.
    for (auto &[symbol, registration] : list.entries)
      if (auto *body = native->getFunction(symbol); interfaces || (body && !body->isDeclaration()))
        requests.push_back(registration.arguments[0]);
  } else {
    std::ifstream names((sourceInterfaces ? selection.drop_front(StringRef("--source-interfaces=").size()) :
        scalarImports ? selection.drop_front(StringRef("--scalar-interfaces=").size()) :
        selection.starts_with("--interfaces=") ? selection.drop_front(StringRef("--interfaces=").size()) : selection).str());
    if (!names) return 1;
    std::string name;
    while (std::getline(names, name)) if (!name.empty()) requests.push_back(name);
  }
  std::ofstream definition(argv[5]);
  if (!definition) return 1;
  DIBuilder debug(*native, true);
  unsigned exported = 0, keptInterfaces = 0; json::Array rows;
  for (auto &name : requests) {
    if(scalarImports) {
      auto *body=native->getFunction(name);
      std::string reason=list.sources.count(name)?"already declared; retain its existing contracts":
          !body?"no native source body":ebpfos::native_set::scalarBoundaryRefusal(*body,false,scalarValueRecord);
      if(!reason.empty()) {
        rows.push_back(json::Object{{"function",name},{"status","refused"},{"reason",reason}});continue;
      }
      list.sources[name]=name;
      list.entries.emplace(name,ebpfos::native_set::Row{"NATIVE_FUNCTION",{name,name,"KF_DESTRUCTIVE"}});
    }
    auto binding = list.sources.find(name);
    if (binding == list.sources.end()) {
      rows.push_back(json::Object{{"function", name}, {"status", "refused"}, {"reason", "no declared native binding"}}); continue;
    }
    auto *body = native->getFunction(binding->second);
    if (!body || body->isDeclaration()) {
      rows.push_back(json::Object{{"function", name}, {"status", "refused"}, {"reason", "no native body in member"}}); continue;
    }
    json::Object row{{"function", name}, {"native_body", binding->second}};
    SmallVector<unsigned, 4> ignoredArguments;
    // Only the successful, opt-in pure-body proof can establish this stock
    // kfunc contract. Existing declared exports keep all their obligations.
    if (scalarImports) for (Argument &argument : body->args())
      if (ebpfos::native_set::scalarBoundaryUnusedPointer(argument))
        ignoredArguments.push_back(argument.getArgNo());
    auto refuse = [&](StringRef reason) { row["status"] = "refused"; row["reason"] = reason.str(); };
    if (interfaces && (body->getSection().starts_with(".init") ||
        body->getSection().starts_with(".exit") || body->getSection().starts_with(".meminit") ||
        body->getSection().starts_with(".memexit") || body->getSection().starts_with(".discard"))) {
      refuse("source body has an expiring lifetime"); rows.push_back(std::move(row)); continue;
    }
    auto *scope = body->getSubprogram();
    SmallVector<DILocalVariable *, 8> variables(body->arg_size(), nullptr);
    SmallVector<uint64_t, 8> fragments(body->arg_size(), 0);
    SmallVector<std::optional<RecordField>, 8> recordParts(body->arg_size());
    bool mapping = scope && scope->getType();
    if (mapping) for (Instruction &instruction : instructions(*body))
      if (auto *value = dyn_cast<DbgValueInst>(&instruction)) {
        auto *variable = value->getVariable();
        if (variable->getScope() != scope || !variable->getArg() ||
            value->getNumVariableLocationOps() != 1 || !value->getValue()) continue;
        auto *argument = dyn_cast<Argument>(value->getValue()); uint64_t mask = ~uint64_t(0);
        if (!value->getExpression()->getElements().empty()) {
          bool field = false;
          auto fragment = value->getExpression()->getFragmentInfo();
          if (argument && argument->getParent() == body && fragment &&
              value->getExpression()->getNumElements() == 3 &&
              native->getDataLayout().isLittleEndian() &&
              native->getDataLayout().getPointerSizeInBits() == 64 &&
              (!argument->getType()->isPointerTy() || !argument->getType()->getPointerAddressSpace()))
            for (auto part : recordFields(variable->getType()))
              if (part.offset == fragment->OffsetInBits && part.width == fragment->SizeInBits &&
                  registerType(part.type, argument->getType())) {
                auto &prior = recordParts[argument->getArgNo()];
                if (prior && (prior->type != part.type || prior->offset != part.offset || prior->width != part.width))
                  mapping = false;
                prior = part; field = true;
              }
          if (!field && !(argument && ebpfos::native_set::booleanDescription(*value, *argument)) &&
              (!native->getDataLayout().isLittleEndian() || !registerFragment(*value, argument, mask))) continue;
        }
        if (!argument || argument->getParent() != body) continue;
        auto *&previous = variables[argument->getArgNo()];
        if (previous && previous->getArg() != variable->getArg()) mapping = false;
        previous = variable;
        fragments[argument->getArgNo()] |= mask;
      }
    if(mapping)publicRecordFormals(*body,variables,fragments,interfaces);
    auto signature = mapping ? scope->getType()->getTypeArray() : DITypeRefArray();
    std::set<unsigned> live;
    std::map<unsigned, SmallVector<unsigned, 4>> split;
    SmallVector<Metadata *, 8> types;
    if (mapping && signature.size()) {
      types.push_back(signature[0]);
      for (unsigned i = 0; i < variables.size(); ++i) {
        auto *variable = variables[i];
        if (!variable || variable->getArg() >= signature.size()) { mapping = false; break; }
        unsigned index = variable->getArg() - 1;
        bool unique = live.insert(index).second;
        if (recordParts[i]) {
          if (!unique && !split.count(index)) mapping = false;
          if (variable->getType() != signature[index + 1] || !variable->getAnnotations().empty())
            mapping = false;
          split[index].push_back(i);
          types.push_back(recordParts[i]->type);
        } else {
          if (!unique || split.count(index)) mapping = false;
          types.push_back(signature[index + 1]);
        }
      }
      for (auto &[index, registers] : split) {
        auto fields = recordFields(cast<DIType>(signature[index + 1]));
        if (fields.size() != registers.size()) { mapping = false; continue; }
        for (auto field : fields) {
          unsigned count = 0;
          for (unsigned reg : registers)
            count += recordParts[reg]->type == field.type && recordParts[reg]->offset == field.offset &&
                     recordParts[reg]->width == field.width;
          if (count != 1) mapping = false;
        }
      }
      for (Argument &argument : body->args()) if (argument.getType()->isIntegerTy()) {
        unsigned bits = argument.getType()->getIntegerBitWidth();
        uint64_t mask = bits >= 64 ? ~uint64_t(0) : (uint64_t(1) << bits) - 1;
        mapping &= (fragments[argument.getArgNo()] & mask) == mask;
      }
    } else mapping = false;
    bool dropped = mapping;
    bool droppedPointer = false;
    if (dropped) for (unsigned i = 1; i < signature.size(); ++i) if (!live.count(i - 1)) {
      auto *type = dyn_cast_or_null<DIType>(signature[i]);
      if (scalar(type)) continue;
      if (!erasedPointer(*body, i - 1, type)) dropped = false;
      else droppedPointer = true;
    }
    bool abi = !body->isVarArg() && (body->getCallingConv() == CallingConv::Fast ||
        body->getCallingConv() == CallingConv::C) &&
        // Ordinary native C exports can feed the scalar-packet exporter.
        // Registration and the final BPF call still use its five-slot ABI.
        body->arg_size() <= 16 && registers(body->getReturnType(), true);
    for (Argument &arg : body->args()) abi &= registers(arg.getType());
    bool adapted = false;
    std::set<unsigned> adaptedArguments;
    for (auto &[index, registers] : split) adaptedArguments.insert(index);
    adapted |= !split.empty();
    if (mapping) {
      auto *result = physicalDescription(debug, dyn_cast_or_null<DIType>(types[0]), body->getReturnType(), adapted);
      abi &= body->getReturnType()->isVoidTy() || result;
      types[0] = result;
      for (Argument &arg : body->args()) {
        bool changed = false;
        auto *type = physicalDescription(debug, dyn_cast_or_null<DIType>(types[arg.getArgNo() + 1]), arg.getType(), changed, true);
        abi &= type != nullptr;
        if (changed && arg.getType()->isPointerTy())
          abi &= native->getDataLayout().getPointerSizeInBits() == 64;
        if (changed) {
          abi &= variables[arg.getArgNo()]->getAnnotations().empty();
          adaptedArguments.insert(variables[arg.getArgNo()]->getArg() - 1);
        }
        adapted |= changed;
        types[arg.getArgNo() + 1] = type;
      }
    }
    // Ordinary C bodies already have their complete source argument list;
    // only their scalar-record register description needs adaptation.
    if (body->getCallingConv() == CallingConv::C && !interfaces)
      abi &= adapted && live.size() + 1 == signature.size();
    bool contracts = true;
    if (droppedPointer && (StringRef(list.entries.at(binding->second).arguments.back()).contains("KF_ACQUIRE") ||
        StringRef(list.entries.at(binding->second).arguments.back()).contains("KF_RELEASE"))) contracts = false;
    std::map<unsigned,unsigned> retained;
    if(mapping)for(unsigned i=0;i<variables.size();++i)retained[variables[i]->getArg()-1]=i;
    contracts &= ebpfos::native_set::stableFunctionAnnotations(*body,retained,adaptedArguments);
    for (const auto &contract : list.contracts) if (contract.arguments[0] == binding->second) {
      unsigned index;
      if (StringRef(contract.arguments[1]).getAsInteger(10, index) || !live.count(index) ||
          adaptedArguments.count(index)) contracts = false;
    }
    // Even a complete Fast signature needs a real C entry before native BTF
    // can describe it. Clone the instructions rather than calling Fast code
    // through a C declaration. Ordinary matching C entries keep their address.
    bool fullFast = body->getCallingConv() == CallingConv::Fast &&
        signature.size() == body->arg_size() + 1 && !adapted;
    bool fullC = interfaces && body->getCallingConv() == CallingConv::C &&
        signature.size() == body->arg_size() + 1 && !adapted;
    if (fullC)
      abi &= !body->getAddressSpace() && !body->hasPrefixData() &&
             !body->hasPrologueData() && !body->hasPersonalityFn();
    if (fullFast || fullC) for (unsigned index = 0; index <= body->arg_size(); ++index) {
      auto attributes = index ? body->getAttributes().getParamAttrs(index - 1) :
                                body->getAttributes().getRetAttrs();
      for (auto kind : {Attribute::ByVal, Attribute::ByRef, Attribute::StructRet,
                       Attribute::InReg, Attribute::InAlloca, Attribute::Preallocated,
                       Attribute::Nest, Attribute::SwiftSelf, Attribute::SwiftError,
                       Attribute::SwiftAsync})
        abi &= !attributes.hasAttribute(kind);
    }
    if (fullC) for (unsigned index = 0; index < variables.size(); ++index)
      mapping &= variables[index] && variables[index]->getArg() == index + 1;
    if (!mapping || !dropped || (!adapted && signature.size() == body->arg_size() + 1 && !fullFast && !fullC))
      refuse("no complete live-formal mapping with supported erased inputs");
    else if (!abi || body->hasFnAttribute(Attribute::Naked)) refuse("unsupported physical C export ABI");
    else if (!contracts) refuse("erased or ambiguous contracted formal");
    else if (sourceInterfaces) {
      // Keep every source slot, including unused inputs. Clone the original
      // instructions and map their live SSA inputs to those slots; no erased
      // input is filled with a constant or a manufactured pointer.
      Triple target(native->getTargetTriple());
      SmallVector<Type *, 8> parameters(signature.size() - 1, nullptr);
      SmallVector<Metadata *, 8> descriptions(signature.begin(), signature.end());
      SmallVector<AttributeSet, 8> attributes(parameters.size());
      bool valid = target.getArch() == Triple::x86_64 && target.isOSLinux() &&
          native->getDataLayout().isLittleEndian() &&
          native->getDataLayout().getPointerSizeInBits() == 64 &&
          !native->getDataLayout().isNonIntegralAddressSpace(0) &&
          parameters.size() <= 5 && split.empty() &&
          !body->hasFnAttribute(Attribute::AllocSize) && scope->getAnnotations().empty();
      for (DINode *node : scope->getRetainedNodes())
        if (auto *variable = dyn_cast<DILocalVariable>(node))
          valid &= variable->getAnnotations().empty();
      // Kfuncs also encode argument contracts in formal-name suffixes, such
      // as __sz and __ign. This flag-only mode does not translate those
      // contracts into its new source slots or manufacture ignored inputs.
      auto plainFormal = [&](DILocalVariable *variable) {
        if (variable->getScope() == scope && variable->isParameter())
          valid &= variable->getAnnotations().empty() && !variable->getName().contains("__");
      };
      for (DINode *node : scope->getRetainedNodes())
        if (auto *variable = dyn_cast<DILocalVariable>(node)) plainFormal(variable);
      for (Instruction &instruction : instructions(*body))
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) plainFormal(value->getVariable());
      for (Argument &argument : body->args()) {
        unsigned slot = variables[argument.getArgNo()]->getArg() - 1;
        parameters[slot] = argument.getType();
        descriptions[slot + 1] = types[argument.getArgNo() + 1];
        attributes[slot] = body->getAttributes().getParamAttrs(argument.getArgNo());
      }
      descriptions[0] = types[0];
      for (unsigned slot = 0; slot < parameters.size(); ++slot)
        if (!parameters[slot]) parameters[slot] = sourceRegister(
            dyn_cast_or_null<DIType>(signature[slot + 1]), context);
      for (Type *parameter : parameters) valid &= parameter && registers(parameter);
      for (const auto &contract : list.contracts)
        if (contract.arguments[0] == binding->second) valid = false;
      // Reindexing source contracts needs a separate proof. This mode only
      // handles flag-only entries; ordinary exports retain their old rules.
      for (unsigned index = 0; index <= body->arg_size(); ++index)
        for (Attribute attribute : body->getAttributes().getAttributes(index))
          if (attribute.hasAttribute(Attribute::ByVal) || attribute.hasAttribute(Attribute::ByRef) ||
              attribute.hasAttribute(Attribute::StructRet) || attribute.hasAttribute(Attribute::InReg) ||
              attribute.hasAttribute(Attribute::InAlloca) || attribute.hasAttribute(Attribute::Preallocated) ||
              attribute.hasAttribute(Attribute::Nest) || attribute.hasAttribute(Attribute::SwiftSelf) ||
              attribute.hasAttribute(Attribute::SwiftError)) valid = false;
      if (!valid) { refuse("unsupported complete source register interface"); rows.push_back(std::move(row)); continue; }
      std::string exportedName = "__ebpfos_native_source_abi_" + name;
      if (native->getNamedValue(exportedName)) { errs() << "export symbol collision\n"; return 1; }
      auto *entry = Function::Create(FunctionType::get(body->getReturnType(), parameters, false),
          GlobalValue::ExternalLinkage, exportedName, native.get());
      ValueToValueMapTy values;
      for (Argument &argument : body->args())
        values[&argument] = entry->getArg(variables[argument.getArgNo()]->getArg() - 1);
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(entry, body, values, CloneFunctionChangeType::LocalChangesOnly, returns);
      stripDebugInfo(*entry);
      entry->setCallingConv(CallingConv::C);
      entry->setAttributes(AttributeList::get(context, body->getAttributes().getFnAttrs(),
          body->getAttributes().getRetAttrs(), attributes));
      entry->removeFnAttr(Attribute::AlwaysInline); entry->addFnAttr(Attribute::NoInline);
      auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
      auto *entryScope = debug.createFunction(scope->getScope(), exportedName, exportedName,
          scope->getFile(), scope->getLine(), prototype, scope->getScopeLine(), scope->getFlags(),
          DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized,
          nullptr, nullptr, nullptr, scope->getAnnotations());
      entryScope->replaceUnit(scope->getUnit()); entry->setSubprogram(entryScope);
      auto *location = DILocation::get(context, scope->getLine(), 0, entryScope);
      for (Instruction &instruction : instructions(*entry)) instruction.setDebugLoc(location);
      SmallVector<Metadata *, 8> formals;
      for (Argument &argument : entry->args()) {
        auto *variable = debug.createParameterVariable(entryScope,
            "arg" + std::to_string(argument.getArgNo()), argument.getArgNo() + 1,
            scope->getFile(), scope->getLine(), cast<DIType>(descriptions[argument.getArgNo() + 1]), true);
        formals.push_back(variable);
        debug.insertDbgValueIntrinsic(&argument, variable, debug.createExpression(), location,
            &*entry->getEntryBlock().getFirstInsertionPt());
      }
      entryScope->replaceRetainedNodes(debug.getOrCreateArray(formals));
      appendToCompilerUsed(*native, {entry});
      definition << "NATIVE_FUNCTION(" << exportedName << ", " << exportedName << ", "
          << list.entries.at(binding->second).arguments.back() << ")\n";
      row["status"] = "exported"; row["native_symbol"] = exportedName;
      row["physical_arguments"] = entry->arg_size(); row["source_arguments"] = parameters.size();
      ++exported;
    }
    else if (fullC && ignoredArguments.empty()) {
      // Recover the existing complete C interface when linked-image BTF
      // omitted it. Keep its body, calling convention and address; encode
      // the actual definition's source types, not a guessed declaration.
      const auto &flags = list.entries.at(binding->second).arguments.back();
      definition << "NATIVE_FUNCTION(" << name << ", " << binding->second << ", " << flags << ")\n";
      for (const auto &contract : list.contracts) if (contract.arguments[0] == binding->second) {
        definition << contract.macro << '(';
        for (unsigned index = 0; index < contract.arguments.size(); ++index) {
          if (index) definition << ", ";
          definition << '"';
          for (char c : contract.arguments[index]) {
            if (c == '"' || c == '\\') definition << '\\';
            definition << c;
          }
          definition << '"';
        }
        definition << ")\n";
      }
      appendToCompilerUsed(*native, {body});
      row["status"] = "retained"; row["native_symbol"] = binding->second;
      row["physical_arguments"] = body->arg_size(); row["source_arguments"] = signature.size() - 1;
      ++keptInterfaces;
    } else {
      // Naming is independent of whether the owning unit already optimized
      // away a physical formal. Keep an existing declared provider name when
      // replaying its source-formal proof directly in that original unit.
      std::string exportedName = std::string(argc == 7 ? argv[6] : "__ebpfos_native_abi_") + binding->second;
      if (native->getNamedValue(exportedName)) { errs() << "export symbol collision\n"; return 1; }
      auto *entry = Function::Create(body->getFunctionType(), GlobalValue::ExternalLinkage, exportedName, native.get());
      // The physical registers already match. Publish the actual instructions
      // with their checked C description, without a call/jump adapter around
      // the old entry. Keep the original body and all its callers intact.
      ValueToValueMapTy values;
      for (Argument &argument : body->args())
        values[&argument] = entry->getArg(argument.getArgNo());
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(entry, body, values, CloneFunctionChangeType::LocalChangesOnly, returns);
      stripDebugInfo(*entry);
      entry->setCallingConv(CallingConv::C); entry->setAttributes(body->getAttributes());
      entry->removeFnAttr(Attribute::AlwaysInline); entry->addFnAttr(Attribute::NoInline);
      auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
      auto *entryScope = debug.createFunction(scope->getScope(), exportedName, exportedName,
          scope->getFile(), scope->getLine(), prototype, scope->getScopeLine(), scope->getFlags(),
          DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized,
          nullptr, nullptr, nullptr, scope->getAnnotations());
      entryScope->replaceUnit(scope->getUnit()); entry->setSubprogram(entryScope);
      auto *location = DILocation::get(context, scope->getLine(), 0, entryScope);
      for (Instruction &instruction : instructions(*entry)) instruction.setDebugLoc(location);
      SmallVector<Metadata *, 8> parameters;
      for (Argument &arg : entry->args()) {
        auto *original = variables[arg.getArgNo()];
        std::string parameterName = original->getName().str();
        if (llvm::is_contained(ignoredArguments, arg.getArgNo()) &&
            !StringRef(parameterName).ends_with("__ign")) parameterName += "__ign";
        arg.setName(parameterName);
        auto *variable = DILocalVariable::get(context, entryScope, parameterName, scope->getFile(),
            scope->getLine(), cast<DIType>(types[arg.getArgNo() + 1]), arg.getArgNo() + 1,
            DINode::FlagArtificial, original->getAlignInBits(), original->getAnnotations());
        parameters.push_back(variable);
        debug.insertDbgValueIntrinsic(&arg, variable, debug.createExpression(), location,
                                     &*entry->getEntryBlock().getFirstInsertionPt());
      }
      entryScope->replaceRetainedNodes(debug.getOrCreateArray(parameters));
      appendToCompilerUsed(*native, {entry});
      auto registered = list.entries.find(binding->second);
      std::string flags = registered->second.arguments.back();
      definition << "NATIVE_FUNCTION(" << name << ", " << exportedName << ", " << flags << ")\n";
      for (const auto &contract : list.contracts) if (contract.arguments[0] == binding->second) {
        unsigned originalIndex = std::stoul(contract.arguments[1]), newIndex = 0;
        while (variables[newIndex]->getArg() - 1 != originalIndex) ++newIndex;
        definition << contract.macro << '(' << exportedName << ", " << newIndex;
        for (unsigned i = 2; i < contract.arguments.size(); ++i)
          definition << ", " << (contract.macro == "NATIVE_ARG" || contract.macro == "NATIVE_POINTEE_TAG" ?
              formatv("{0}", json::Value(contract.arguments[i])).str() : contract.arguments[i]);
        definition << ")\n";
      }
      row["status"] = "exported"; row["native_symbol"] = exportedName;
      unsigned pointerRecords = 0;
      for (Argument &argument : body->args())
        if (argument.getType()->isPointerTy() &&
            (recordParts[argument.getArgNo()] ||
             !recordFields(cast<DIType>(signature[variables[argument.getArgNo()]->getArg()])).empty()))
          ++pointerRecords;
      row["scalar_record_registers"] = adapted && !pointerRecords;
      row["pointer_record_registers"] = pointerRecords;
      row["physical_arguments"] = body->arg_size(); row["source_arguments"] = signature.size() - 1; ++exported;
      if (!ignoredArguments.empty()) {
        json::Array indices;
        for (unsigned index : ignoredArguments) indices.push_back(index);
        row["ignored_arguments"] = std::move(indices);
      }
    }
    rows.push_back(std::move(row));
  }
  debug.finalize();
  if (verifyModule(*native, &errs())) return 1;
  std::error_code ec; raw_fd_ostream output(argv[4], ec, sys::fs::OF_None);
  if (ec) return 1;
  WriteBitcodeToFile(*native, output);
  outs() << formatv("{0:2}\n", json::Value(json::Object{{"exported", exported}, {"retained", keptInterfaces}, {"entries", std::move(rows)}}));
}
