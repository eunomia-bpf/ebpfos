// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_static_variables.h"
#include "scalar_storage_expression.h"
#include "llvm/IR/IRBuilder.h"

namespace ebpfos::native_set {
// A physical VAR is usable only when source and native value expressions
// describe the same C declaration and bits. Loads retain the original low
// source bits; stores explicitly zero-extend to the native storage width.
class EncodedStorageValues {
  using Key=SourceStaticVariables::Key;
  struct Native {
    uint64_t address;unsigned bits,encoding;std::string name;
    ScalarStorageExpression expression;
    bool same(const Native &other)const {
      return address==other.address && bits==other.bits && encoding==other.encoding &&
          name==other.name && expression.bytes==other.expression.bytes &&
          expression.factor==other.expression.factor && expression.constant==other.expression.constant;
    }
  };
  const char *path;const StaticDataIdentities &allocations;
  std::map<Key,Native> descriptions;std::set<Key> conflicts;bool loaded=false;
  std::optional<Native> decode(llvm::DWARFDie die,llvm::DWARFUnit &unit,
      llvm::ArrayRef<uint8_t> bytes,bool little) {
    using namespace llvm;
    auto type=die.getAttributeValueAsReferencedDie(dwarf::DW_AT_type);
    if(!type || type.getTag()!=dwarf::DW_TAG_base_type || type.hasChildren() || die.hasChildren())return {};
    auto size=dwarf::toUnsigned(type.find(dwarf::DW_AT_byte_size));
    auto encoding=dwarf::toUnsigned(type.find(dwarf::DW_AT_encoding));
    auto *name=type.getName(DINameKind::ShortName);
    if(!size || (*size!=1 && *size!=2 && *size!=4 && *size!=8) || !encoding || !name ||
        (*encoding!=dwarf::DW_ATE_boolean && *encoding!=dwarf::DW_ATE_signed &&
         *encoding!=dwarf::DW_ATE_unsigned && *encoding!=dwarf::DW_ATE_signed_char &&
         *encoding!=dwarf::DW_ATE_unsigned_char))return {};
    DataExtractor data(bytes,little,unit.getAddressByteSize());DataExtractor::Cursor cursor(0);
    unsigned opcode=data.getU8(cursor);std::optional<uint64_t> address;
    if(opcode==dwarf::DW_OP_addr)address=data.getAddress(cursor);
    else if(opcode==dwarf::DW_OP_addrx) {
      auto index=data.getULEB128(cursor);
      if(index<=UINT32_MAX)if(auto item=unit.getAddrOffsetSectionItem(index))address=item->Address;
    }
    std::vector<StorageValueOperation> operations;bool valid=bool(address);
    while(valid && cursor.tell()<bytes.size()) {
      unsigned code=data.getU8(cursor);uint64_t argument=0;
      if(code==dwarf::DW_OP_deref_size)argument=data.getU8(cursor);
      else if(code==dwarf::DW_OP_constu)argument=data.getULEB128(cursor);
      else if(code==dwarf::DW_OP_consts)argument=data.getSLEB128(cursor);
      else if(!(code>=dwarf::DW_OP_lit0 && code<=dwarf::DW_OP_lit31) &&
          code!=dwarf::DW_OP_mul && code!=dwarf::DW_OP_plus && code!=dwarf::DW_OP_minus &&
          code!=dwarf::DW_OP_not && code!=dwarf::DW_OP_neg && code!=dwarf::DW_OP_stack_value)valid=false;
      operations.push_back({code,argument});
    }
    auto error=cursor.takeError();if(error){consumeError(std::move(error));return {};}
    auto expression=scalarStorageExpression(operations);
    if(!valid || !expression || !expression->factor || expression->bytes>*size)return {};
    return Native{*address,unsigned(*size*8),unsigned(*encoding),name,*expression};
  }
  void load(llvm::Module &module,const Key &wanted) {
    using namespace llvm;
    loaded=true;if(!path || !*path)return;
    auto object=object::ObjectFile::createObjectFile(path);
    if(!object){consumeError(object.takeError());return;}
    auto context=DWARFContext::create(*object->getBinary());
    std::set<Key> requested{wanted};
    for(auto &global:module.globals()) {
      SmallVector<DIGlobalVariableExpression *,2> source;sourceDescriptions(global,source);
      if(auto key=SourceStaticVariables::sourceKey(source,true,global.getName()))requested.insert(*key);
    }
    for(auto &unit:context->compile_units()) {
      auto *line=context->getLineTableForUnit(unit.get());
      std::function<void(DWARFDie,unsigned)> visit=[&](DWARFDie die,unsigned depth) {
        if(depth>128)return;
        if(auto key=SourceStaticVariables::nativeKey(die,line);key && requested.count(*key)) {
          std::optional<Native> value;auto locations=die.getLocations(dwarf::DW_AT_location);
          if(!locations)consumeError(locations.takeError());
          else if(locations->size()==1 && !locations->front().Range)
            value=decode(die,*unit,locations->front().Expr,object->getBinary()->isLittleEndian());
          if(!value)conflicts.insert(*key);
          else {
            auto [entry,inserted]=descriptions.emplace(*key,*value);
            if(!inserted && !entry->second.same(*value))conflicts.insert(*key);
          }
        }
        for(auto child:die.children())visit(child,depth+1);
      };
      visit(unit->getUnitDIE(false),0);
    }
  }
public:
  struct Proof {
    unsigned sourceBits,storageBits;
    llvm::SmallVector<llvm::LoadInst *,4> loads;
    llvm::SmallVector<llvm::StoreInst *,4> stores;
  };
  EncodedStorageValues(const char *image,const StaticDataIdentities &objects):path(image),allocations(objects) {}
  static void sourceDescriptions(llvm::GlobalVariable &global,
      llvm::SmallVectorImpl<llvm::DIGlobalVariableExpression *> &source) {
    if(auto *witness=sourceGlobalMetadata(global,"ebpfos.source.encoded.value")) {
      for(auto &operand:witness->operands())
        if(auto *description=llvm::dyn_cast_or_null<llvm::DIGlobalVariableExpression>(operand))source.push_back(description);
        else {source.clear();return;}
    } else sourceGlobalDebug(global,source);
  }
  // The Native IR producer records the complete declaration/value witness,
  // not a permission bit. A source user must reproduce every field exactly.
  static std::optional<std::string> sourceContract(llvm::StringRef symbol,
      llvm::ArrayRef<llvm::DIGlobalVariableExpression *> source) {
    using namespace llvm;
    auto key=SourceStaticVariables::sourceKey(source,true,symbol,true);if(!key)return {};
    std::optional<std::string> result;
    for(auto *description:source) {
      auto *variable=description->getVariable();
      auto *logical=dyn_cast_or_null<DIBasicType>(variable->getType());
      if(!logical || !variable->getAnnotations().empty() || !variable->isDefinition() ||
          (logical->getSizeInBits()!=8 && logical->getSizeInBits()!=16 &&
           logical->getSizeInBits()!=32 && logical->getSizeInBits()!=64) ||
          (logical->getEncoding()!=dwarf::DW_ATE_signed && logical->getEncoding()!=dwarf::DW_ATE_unsigned &&
           logical->getEncoding()!=dwarf::DW_ATE_signed_char && logical->getEncoding()!=dwarf::DW_ATE_unsigned_char))return {};
      std::vector<StorageValueOperation> operations;
      for(auto op:description->getExpression()->expr_ops())
        operations.push_back({op.getOp(),op.getNumArgs()?op.getArg(0):0});
      auto expression=scalarStorageExpression(operations);
      if(!expression || expression->bytes!=1 || !expression->factor)return {};
      std::string value="ebpfos.storage.encoded_source:";
      auto append=[&](StringRef field){value+=std::to_string(field.size())+":"+field.str();};
      append(std::get<0>(*key));append(std::to_string(std::get<1>(*key)));
      append(std::get<2>(*key));append(std::get<3>(*key));
      append(logical->getName());append(std::to_string(logical->getSizeInBits()));
      append(std::to_string(logical->getEncoding()));
      append(std::to_string(expression->factor));append(std::to_string(expression->constant));
      if(result && *result!=value)return {};
      result=std::move(value);
    }
    return result;
  }
  bool matchesDeclaration(llvm::GlobalVariable &global,llvm::StringRef symbol,
      ImageTypes &types,unsigned variable,unsigned value,
      llvm::ArrayRef<llvm::DIGlobalVariableExpression *> source) {
    using namespace llvm;
    auto tags=types.image.storageDeclTags.find(variable);
    if(tags==types.image.storageDeclTags.end())return false;
    bool encoded=false;std::optional<std::string> retained;
    for(auto &[flags,index,name]:tags->second) {
      if(flags || index!=-1)return false;
      if(name=="ebpfos.storage.encoded_value")encoded=true;
      else if(StringRef(name).starts_with("ebpfos.storage.encoded_source:") && !retained)retained=name;
      else return false;
    }
    if(!encoded)return false;
    auto *physical=types.image.type(value);
    if(types.declarationTags.count(types.image.type(variable)->type) ||
        !physical || !btf_is_int(physical) || btf_int_offset(physical) ||
        (btf_int_encoding(physical)&~BTF_INT_CHAR) ||
        btf_int_bits(physical)!=physical->size*8 || types.declarationTags.count(value))return false;
    auto key=SourceStaticVariables::sourceKey(source,true,symbol,bool(retained));if(!key)return false;
    for(auto &other:global.getParent()->globals())if(&other!=&global) {
      SmallVector<DIGlobalVariableExpression *,2> descriptions;sourceDescriptions(other,descriptions);
      if(SourceStaticVariables::sourceKey(descriptions,true,symbol,bool(retained))==key)return false;
    }
    std::optional<ScalarStorageExpression> expression;
    for(auto *description:source) {
      std::vector<StorageValueOperation> operations;
      for(auto op:description->getExpression()->expr_ops())
        operations.push_back({op.getOp(),op.getNumArgs()?op.getArg(0):0});
      auto parsed=scalarStorageExpression(operations);
      if(!parsed || parsed->bytes!=physical->size || !parsed->factor ||
          !description->getVariable()->getAnnotations().empty())return false;
      if(expression && (expression->factor!=parsed->factor || expression->constant!=parsed->constant))return false;
      expression=parsed;
    }
    if(!expression)return false;
    if(retained) {
      auto witness=sourceContract(symbol,source);
      return witness && *witness==*retained && expression->bytes==1 &&
          allocations.namedAllocation(symbol,physical->size).has_value();
    }
    if(!loaded)load(*global.getParent(),*key);
    auto found=descriptions.find(*key);
    if(found==descriptions.end() || conflicts.count(*key))return false;
    auto &native=found->second;
    auto allocation=allocations.allocationAt(native.address,physical->size);
    if(!allocation || allocation->name!=symbol || native.expression.bytes!=expression->bytes ||
        native.expression.factor!=expression->factor || native.expression.constant!=expression->constant)return false;
    for(auto *description:source) {
      auto *logical=dyn_cast_or_null<DIBasicType>(description->getVariable()->getType());
      if(!logical || logical->getName()!=native.name || logical->getSizeInBits()!=native.bits ||
          logical->getEncoding()!=native.encoding)return false;
    }
    return true;
  }
  std::optional<Proof> prove(llvm::GlobalVariable &global,llvm::StringRef symbol,
      ImageTypes &types,unsigned variable,unsigned value) {
    using namespace llvm;
    auto *integer=dyn_cast<IntegerType>(global.getValueType());
    // Only retained i1 encodings establish a canonical source stored domain.
    if(!integer || integer->getBitWidth()!=1)return {};
    SmallVector<DIGlobalVariableExpression *,2> source;sourceGlobalDebug(global,source);
    if(!matchesDeclaration(global,symbol,types,variable,value,source))return {};
    Proof proof{1,types.image.type(value)->size*8,{},{}};
    for(auto *user:global.users()) {
      if(auto *read=dyn_cast<LoadInst>(user)) {
        if(read->getPointerOperand()!=&global || read->getType()!=integer ||
            read->isVolatile() || read->isAtomic())return {};
        proof.loads.push_back(read);
      } else if(auto *write=dyn_cast<StoreInst>(user)) {
        if(write->getPointerOperand()!=&global || write->getValueOperand()->getType()!=integer ||
            write->isVolatile() || write->isAtomic())return {};
        proof.stores.push_back(write);
      } else return {};
    }
    return proof;
  }
  // Read-only write-table analysis repeats the native/source representation
  // proof. The witness alone grants nothing: all current users must retain
  // direct scalar storage, and every actual store must be a canonical bit.
  bool boundStores(llvm::GlobalVariable &global,ImageTypes &types,unsigned variable,unsigned value) {
    using namespace llvm;
    if(global.getSection()!=".ksyms" || !sourceGlobalMetadata(global,"ebpfos.source.encoded.value"))return false;
    SmallVector<DIGlobalVariableExpression *,2> source;sourceDescriptions(global,source);
    if(!matchesDeclaration(global,global.getName(),types,variable,value,source))return false;
    auto *storage=IntegerType::get(global.getContext(),types.image.type(value)->size*8);
    for(auto *user:global.users()) {
      if(auto *read=dyn_cast<LoadInst>(user)) {
        if(read->getPointerOperand()!=&global || read->getType()!=storage ||
            read->isAtomic() || read->isVolatile())return false;
      } else if(auto *write=dyn_cast<StoreInst>(user)) {
        auto *bits=write->getValueOperand();
        if(write->getPointerOperand()!=&global || bits->getType()!=storage ||
            write->isAtomic() || write->isVolatile())return false;
        if(auto *constant=dyn_cast<ConstantInt>(bits)) {if(constant->getValue().ugt(1))return false;}
        else if(auto *cast=dyn_cast<ZExtInst>(bits)) {if(!cast->getOperand(0)->getType()->isIntegerTy(1))return false;}
        else return false;
      } else return false;
    }
    return true;
  }
  // The representation proof is complete before rewriting. LLVM's original
  // i1 load observes the low bit; widening and truncating preserves it without
  // a new branch, exception call or requirement on the caller's frame.
  llvm::Type *materialize(llvm::GlobalVariable &global,const Proof &proof) {
    using namespace llvm;
    auto *storage=IntegerType::get(global.getContext(),proof.storageBits);
    for(auto *read:proof.loads)if(proof.sourceBits<proof.storageBits) {
      IRBuilder<> builder(read);auto *bits=builder.CreateLoad(storage,&global,"kernel.encoded.bits");
      bits->setAlignment(Align(1));bits->setDebugLoc(read->getDebugLoc());
      auto *narrow=builder.CreateTrunc(bits,read->getType());
      read->replaceAllUsesWith(narrow);read->eraseFromParent();
    }
    for(auto *write:proof.stores)if(proof.sourceBits<proof.storageBits) {
      IRBuilder<> builder(write);auto *bits=builder.CreateZExt(write->getValueOperand(),storage);
      auto *next=builder.CreateStore(bits,&global);next->setAlignment(Align(1));next->setDebugLoc(write->getDebugLoc());
      write->eraseFromParent();
    }
    return storage;
  }
};
} // namespace ebpfos::native_set
