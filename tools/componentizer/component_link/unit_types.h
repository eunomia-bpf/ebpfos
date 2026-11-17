// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/MathExtras.h"
#include <set>

namespace component_link {
// Preserve physical ABI alignment metadata while distinguishing it from
// semantic type qualifiers. This is the same annotation interpretation used
// by callback-owner descriptions; an alignment tag grants no pointer role.
inline bool hasSourceTypeQualifiers(llvm::DINodeArray annotations) {
  using namespace llvm;
  auto *array = annotations.get();
  if (!array) return false;
  for (const MDOperand &operand : array->operands()) {
    auto *tuple = dyn_cast_or_null<MDNode>(operand.get());
    auto *kind = tuple && tuple->getNumOperands() == 2 ?
        dyn_cast_or_null<MDString>(tuple->getOperand(0)) : nullptr;
    auto *value = kind ? dyn_cast_or_null<MDString>(tuple->getOperand(1)) : nullptr;
    if (kind && value && kind->getString() == "btf_decl_tag") {
      StringRef spelling = value->getString();
      uint64_t alignment = 0;
      if (spelling.consume_front("bpf:abi-align:") &&
          !spelling.getAsInteger(10, alignment) && isPowerOf2_64(alignment)) continue;
    }
    return true;
  }
  return false;
}

// Enumerate complete source records once. Consumers retain their own naming,
// layout-schema and migration-policy rules over these module-owned types.
inline llvm::SmallVector<llvm::DICompositeType *> sourceRecords(llvm::Module &module) {
  llvm::DebugInfoFinder finder; finder.processModule(module);
  llvm::SmallVector<llvm::DICompositeType *> records;
  for (auto *type : finder.types())
    if (auto *record = llvm::dyn_cast<llvm::DICompositeType>(type); record && !record->isForwardDecl() &&
        (record->getTag() == llvm::dwarf::DW_TAG_structure_type ||
         record->getTag() == llvm::dwarf::DW_TAG_class_type || record->getTag() == llvm::dwarf::DW_TAG_union_type))
      records.push_back(record);
  return records;
}

// Parsing cached units in one context gives identified structs distinct LLVM
// identities. Check their complete IR shapes before the ordinary LLVM linker
// remaps them; opaque pointers still say nothing about a pointee's contract.
// BTF/type-version checks for component imports remain separate.
static bool sameUnitType(llvm::Type *left, llvm::Type *right,
                         std::set<std::pair<llvm::Type *, llvm::Type *>> &seen) {
  if (left == right) return true;
  if (left->getTypeID() != right->getTypeID()) return false;
  if (!seen.emplace(left, right).second) return true;
  if (auto *integer = llvm::dyn_cast<llvm::IntegerType>(left))
    return integer->getBitWidth() == llvm::cast<llvm::IntegerType>(right)->getBitWidth();
  if (auto *pointer = llvm::dyn_cast<llvm::PointerType>(left))
    return pointer->getAddressSpace() == llvm::cast<llvm::PointerType>(right)->getAddressSpace();
  if (auto *structure = llvm::dyn_cast<llvm::StructType>(left)) {
    auto *other = llvm::cast<llvm::StructType>(right);
    if (structure->isOpaque() || other->isOpaque() ||
        structure->isPacked() != other->isPacked()) return false;
  } else if (auto *array = llvm::dyn_cast<llvm::ArrayType>(left)) {
    if (array->getNumElements() != llvm::cast<llvm::ArrayType>(right)->getNumElements()) return false;
  } else if (auto *vector = llvm::dyn_cast<llvm::VectorType>(left)) {
    if (vector->getElementCount() != llvm::cast<llvm::VectorType>(right)->getElementCount()) return false;
  } else if (auto *function = llvm::dyn_cast<llvm::FunctionType>(left)) {
    if (function->isVarArg() != llvm::cast<llvm::FunctionType>(right)->isVarArg()) return false;
  } else {
    // Primitive types are context-unique and were handled by pointer equality.
    // Do not guess layouts for target-specific extension types.
    return false;
  }
  if (left->getNumContainedTypes() != right->getNumContainedTypes()) return false;
  for (unsigned i = 0; i < left->getNumContainedTypes(); ++i)
    if (!sameUnitType(left->getContainedType(i), right->getContainedType(i), seen)) return false;
  return true;
}


// An annotation list is metadata, and two units are parsed into two modules:
// identical declarations get separate MDNodes, so comparing the array's
// identity refuses every annotated type that appears in two units. Compare
// what the annotations say instead - the tag name and its operands - so a
// genuine difference still refuses and an identical one is accepted.
inline bool sameAnnotationOperand(const llvm::Metadata *left, const llvm::Metadata *right);

inline bool sameSourceAnnotations(llvm::DINodeArray left, llvm::DINodeArray right) {
  if (left.empty() && right.empty()) return true;
  if (left.size() != right.size()) return false;
  // DINodeArray's own operator[] casts to DINode*; the arrays here hold
  // general operands (tag tuples, strings), so index the underlying array.
  auto *leftNodes = left.get(), *rightNodes = right.get();
  for (unsigned index = 0; index < left.size(); ++index)
    if (!sameAnnotationOperand(leftNodes->getOperand(index).get(),
                               rightNodes->getOperand(index).get())) return false;
  return true;
}

inline bool sameAnnotationOperand(const llvm::Metadata *left, const llvm::Metadata *right) {
  using namespace llvm;
  const Metadata *a = left, *b = right;
  if (a == b) return true;
  if (!a || !b) return false;
  if (auto *text = dyn_cast<MDString>(a))
    return isa<MDString>(b) && text->getString() == cast<MDString>(b)->getString();
  if (auto *node = dyn_cast<MDNode>(const_cast<Metadata *>(a))) {
    auto *other = dyn_cast<MDNode>(b);
    if (!other || node->getNumOperands() != other->getNumOperands()) return false;
    for (unsigned index = 0; index < node->getNumOperands(); ++index)
      if (!sameAnnotationOperand(node->getOperand(index).get(), other->getOperand(index).get())) return false;
    return true;
  }
  if (auto *value = dyn_cast<ConstantAsMetadata>(a)) {
    auto *other = dyn_cast<ConstantAsMetadata>(b);
    if (!other) return false;
    const Constant *leftValue = value->getValue(), *rightValue = other->getValue();
    if (leftValue->getType() != rightValue->getType()) return false;
    if (auto *integer = dyn_cast<ConstantInt>(leftValue))
      return isa<ConstantInt>(rightValue) &&
          integer->getValue() == cast<ConstantInt>(rightValue)->getValue();
    return leftValue == rightValue;
  }
  return false;
}
// Clang omits C/C++ zero array lower bounds; BTF-derived descriptions spell
// them explicitly. Only those source languages establish the missing zero.
inline bool zeroBasedSourceArrays(const llvm::Function &function) {
  auto language=[](unsigned value) {
    using namespace llvm::dwarf;
    switch(value) {
    case DW_LANG_C: case DW_LANG_C89: case DW_LANG_C99: case DW_LANG_C11: case DW_LANG_C17:
    case DW_LANG_C_plus_plus: case DW_LANG_C_plus_plus_03: case DW_LANG_C_plus_plus_11:
    case DW_LANG_C_plus_plus_14: case DW_LANG_C_plus_plus_17: case DW_LANG_C_plus_plus_20:
      return true;
    default:return false;
    }
  };
  if(auto *scope=function.getSubprogram();scope && scope->getUnit())
    return language(scope->getUnit()->getSourceLanguage());
  auto *units=function.getParent()->getNamedMetadata("llvm.dbg.cu");
  if(!units || !units->getNumOperands())return false;
  for(auto *node:units->operands()) {
    auto *unit=llvm::dyn_cast<llvm::DICompileUnit>(node);
    if(!unit || !language(unit->getSourceLanguage()))return false;
  }
  return true;
}
inline bool sameSourceArrayLowerBound(llvm::Metadata *left,llvm::Metadata *right,bool zeroBased) {
  if(left==right)return true;
  if(!zeroBased)return false;
  auto *a=llvm::mdconst::dyn_extract_or_null<llvm::ConstantInt>(left);
  auto *b=llvm::mdconst::dyn_extract_or_null<llvm::ConstantInt>(right);
  return (!left && b && b->isZero()) || (!right && a && a->isZero());
}
// Opaque LLVM pointers do not describe an interface's pointee layout. Compare
// retained source types before the ordinary linker coalesces declarations.
// File/line/scope identities and typedef aliases do not change the layout.
inline bool sameSourceType(llvm::DIType *left, llvm::DIType *right,
                          std::set<std::pair<llvm::DIType *, llvm::DIType *>> &seen,
                          bool zeroBasedArrays=false, bool identicalForwards=false) {
  using namespace llvm;
  auto stripAliases = [](DIType *type) {
    std::set<DIType *> visited;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      if (derived->getTag() != dwarf::DW_TAG_typedef || !derived->getAnnotations().empty() ||
          !visited.insert(type).second) break;
      type = derived->getBaseType();
    }
    return type;
  };
  left = stripAliases(left); right = stripAliases(right);
  if (left == right) return true;
  if (!left || !right || left->getTag() != right->getTag()) return false;
  if (!seen.emplace(left, right).second) return true;
  auto *a = dyn_cast<DICompositeType>(left), *b = dyn_cast<DICompositeType>(right);
  // A forward declaration has no field-layout evidence. Preserve that limit:
  // it is not evidence of a complete layout match or verifier admission.
  if(a && b && !sameSourceAnnotations(a->getAnnotations(),b->getAnnotations()))return false;
  if (a && b && (a->isForwardDecl() || b->isForwardDecl()))
    // Packet forwarding can retain an opaque C type without knowing layout,
    // but only if both interfaces retain the identical declaration node.
    // The identical-node case was accepted above; names alone cannot prove it.
    return !identicalForwards && a->getName() == b->getName();
  if (left->getSizeInBits() != right->getSizeInBits() ||
      left->getOffsetInBits() != right->getOffsetInBits() ||
      (left->getAlignInBits() && right->getAlignInBits() &&
       left->getAlignInBits() != right->getAlignInBits())) return false;
  if (auto *basic = dyn_cast<DIBasicType>(left)) {
    auto *other = dyn_cast<DIBasicType>(right);
    // BTF records integer signedness/width, but not DWARF's separate char
    // spelling. Native debug reconstruction therefore describes unsigned
    // char as DW_ATE_unsigned while Clang uses DW_ATE_unsigned_char. Width
    // was checked above; keep signedness and every non-integral encoding.
    auto integerEncoding = [](unsigned encoding) {
      if (encoding == dwarf::DW_ATE_signed_char) return unsigned(dwarf::DW_ATE_signed);
      if (encoding == dwarf::DW_ATE_unsigned_char) return unsigned(dwarf::DW_ATE_unsigned);
      return encoding;
    };
    return other && integerEncoding(basic->getEncoding()) == integerEncoding(other->getEncoding());
  }
  if (auto *derived = dyn_cast<DIDerivedType>(left)) {
    auto *other = dyn_cast<DIDerivedType>(right);
    if (!other || !sameSourceAnnotations(derived->getAnnotations(),other->getAnnotations()) ||
        derived->getDWARFAddressSpace()!=other->getDWARFAddressSpace() ||
        derived->isBitField()!=other->isBitField() ||
        (derived->isBitField() && derived->getStorageOffsetInBits()!=other->getStorageOffsetInBits()) ||
        (derived->getTag() == dwarf::DW_TAG_member &&
                   derived->getName() != other->getName())) return false;
    return sameSourceType(derived->getBaseType(), other->getBaseType(), seen, zeroBasedArrays, identicalForwards);
  }
  if (auto *signature = dyn_cast<DISubroutineType>(left)) {
    auto *other = dyn_cast<DISubroutineType>(right);
    if (!other || signature->getCC() != other->getCC()) return false;
    auto types = signature->getTypeArray(), others = other->getTypeArray();
    if (types.size() != others.size()) return false;
    for (unsigned i = 0; i < types.size(); ++i)
      if (!sameSourceType(dyn_cast_or_null<DIType>(types[i]),
                          dyn_cast_or_null<DIType>(others[i]), seen, zeroBasedArrays, identicalForwards)) return false;
    return true;
  }
  if (!a || !b || a->getName() != b->getName() ||
      !sameSourceType(a->getBaseType(), b->getBaseType(), seen, zeroBasedArrays, identicalForwards)) return false;
  auto elements = a->getElements(), others = b->getElements();
  if (elements.size() != others.size()) return false;
  for (unsigned i = 0; i < elements.size(); ++i) {
    auto *element = elements[i], *other = others[i];
    if (element == other) continue;
    if (auto *type = dyn_cast<DIType>(element)) {
      if (!sameSourceType(type, dyn_cast<DIType>(other), seen, zeroBasedArrays, identicalForwards)) return false;
    } else if (auto *range = dyn_cast<DISubrange>(element)) {
      auto *next = dyn_cast<DISubrange>(other);
      if (!next || range->getRawCountNode()!=next->getRawCountNode() ||
          !sameSourceArrayLowerBound(range->getRawLowerBound(),next->getRawLowerBound(),zeroBasedArrays) ||
          range->getRawUpperBound()!=next->getRawUpperBound() ||
          range->getRawStride()!=next->getRawStride()) return false;
    } else if (auto *enumerator = dyn_cast<DIEnumerator>(element)) {
      auto *next = dyn_cast<DIEnumerator>(other);
      if (!next || enumerator->getName() != next->getName()) return false;
      // Enumerator constant metadata can use signed int for a positive
      // value in a packed unsigned enum. Fixed-underlying declarations use
      // unsigned constants instead. The enum's actual base type was checked
      // above; compare each constant's mathematical value, with an extra bit
      // so signed -1 cannot equal an unsigned all-ones value.
      const auto &value=enumerator->getValue(),&otherValue=next->getValue();
      unsigned width=std::max(value.getBitWidth(),otherValue.getBitWidth())+1;
      auto leftValue=enumerator->isUnsigned()?value.zext(width):value.sext(width);
      auto rightValue=next->isUnsigned()?otherValue.zext(width):otherValue.sext(width);
      if(leftValue!=rightValue)return false;
    } else return false; // No guessed layout for unmodelled metadata.
  }
  return true;
}

inline bool sameUnitSourceTypes(const llvm::Function &left, const llvm::Function &right) {
  // Equal integer register types do not distinguish address bits from a
  // same-object cursor offset, or offsets relative to different inputs.
  if (left.getFnAttribute("ebpfos.cursor.result") != right.getFnAttribute("ebpfos.cursor.result"))
    return false;
  if (left.getFnAttribute("ebpfos.integer.result") != right.getFnAttribute("ebpfos.integer.result"))
    return false;
  if (left.getFnAttribute("ebpfos.symbol.results") != right.getFnAttribute("ebpfos.symbol.results"))
    return false;
  auto *a = left.getSubprogram(), *b = right.getSubprogram();
  auto sourcePrototype = [](const llvm::Function &function) {
    auto *original = function.getMetadata("ebpfos.source.value-abi");
    return original && original->getNumOperands() == 1 ?
        llvm::dyn_cast_or_null<llvm::DISubroutineType>(original->getOperand(0)) : nullptr;
  };
  auto *originalA = sourcePrototype(left), *originalB = sourcePrototype(right);
  // Imports without source type records still face actual BTF/stock checks;
  // do not invent a pointee description from their opaque LLVM pointer.
  if (!a || !b || !a->getType() || !b->getType()) return !originalA && !originalB;
  std::set<std::pair<llvm::DIType *, llvm::DIType *>> seen;
  auto *typeA=originalA ? originalA : a->getType();
  auto *typeB=originalB ? originalB : b->getType();
  // A unit carries private copies of its own inlined callees, named
  // __wk_btf_<hex of the source name> (whole_kernel/btf_function_names.h).
  // Such a copy is the same source function as the declaration it stands in
  // for, so its source type is that function's by construction; comparing
  // the two debug scopes otherwise refuses a legitimate closure.
  auto sameSourceFunction = [](const llvm::Function &one, const llvm::Function &other) {
    auto source = [](llvm::StringRef name) {
      llvm::StringRef prefix = "__wk_btf_";
      if (!name.consume_front(prefix) || name.size() % 2) return name.str();
      std::string decoded;
      for (unsigned index = 0; index + 1 < name.size(); index += 2) {
        auto digit = [](char value) -> int {
          if (value >= '0' && value <= '9') return value - '0';
          if (value >= 'a' && value <= 'f') return value - 'a' + 10;
          return -1;
        };
        int high = digit(name[index]), low = digit(name[index+1]);
        if (high < 0 || low < 0) return name.str();
        decoded += char(high*16 + low);
      }
      return decoded;
    };
    return source(one.getName()) == source(other.getName());
  };
  if (sameSourceFunction(left, right)) return true;
  if(sameSourceType(typeA,typeB,seen))return true;
  // Keep the common exact comparison fast; consult source languages only
  // for an otherwise refused pair, then repeat the complete graph proof.
  if(!zeroBasedSourceArrays(left) || !zeroBasedSourceArrays(right))return false;
  seen.clear();return sameSourceType(typeA,typeB,seen,true);
}
} // namespace component_link
