// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic writer driver: clone one real direct-call unit unchanged, supply private
// source-sized records, and observe scalar fields / within-record link identity.
// Absolute addresses from independently owned guests are never compared.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "../idioms/numeric_pointer_reads.h"
#include "../idioms/pointer_exchange_values.h"
#include "../idioms/user_address_values.h"
#include "../idioms/incoming_address_copies.h"
#include "../idioms/literal_pointer_storage.h"
#include "../idioms/writable_byte_arguments.h"
#include "../idioms/optional_record_writers.h"
#include "../idioms/writable_source_record_arguments.h"
#include "fixed_writer_addresses.h"
#include <optional>
#include <set>
using namespace llvm;
static cl::opt<std::string> Input("input",cl::Required),Out("out",cl::Required),Entry("entry",cl::Required);
static cl::opt<std::string> ViewInput("view-input",cl::init(""));
static cl::opt<bool> Native("native",cl::init(false)),MemoryInput("memory-input",cl::init(false));
static cl::opt<std::string> Control("writer-control",cl::init("valid"));
static cl::opt<unsigned> ShortArgument("writer-short-argument",cl::init(~0u),
    cl::desc("undersized control: shorten only this memory argument by one byte"));
static cl::opt<bool> ObservationSelector("observation-selector",cl::init(false));
static cl::opt<unsigned> ObservationStart("observation-start",cl::init(0));
static cl::opt<unsigned> WriterInputWord("writer-input-word",cl::init(1),
    cl::desc("diagnostic request word used for the first memory field (modulo five)"));
static cl::opt<bool> WriterSharedInputs("writer-shared-inputs",cl::init(false),
    cl::desc("diagnostic equal input columns for separate argument objects"));
static cl::opt<uint64_t> WriterAddressInputMask("writer-address-input-mask",
    cl::desc("diagnostic domain mask for opaque address-slot inputs"));
static cl::opt<uint64_t> ScalarInputLimit("scalar-input-limit",cl::init(0));
static cl::opt<bool> InstructionEffects("instruction-effects",cl::init(false));
static cl::opt<bool> PerCpuScalarStorage("percpu-scalar-storage",cl::init(false),
    cl::desc("diagnostic private scalar CPU templates / compiled instance arrays"));
// Diagnostic inputs only: an independently owned, pointer-free global image
// for native assembly which reads configuration (e.g. CPU feature bits).
// This neither supplies storage to compiled kernel code nor changes a body.
static cl::list<std::string> ScalarGlobalInputs("scalar-global-input",cl::ZeroOrMore,
    cl::desc("native diagnostic input: global=raw-byte-file"));
struct WriterField {int64_t offset;IntegerType *type;std::optional<int64_t> selfTarget=std::nullopt;bool zeroWrite=false;
  std::optional<unsigned> targetArgument=std::nullopt;
  std::optional<ConstantRange> inputRange=std::nullopt;
  bool pointerBits=false, pointerLeaf=false; uint64_t tagMask=0;
  bool literalPointerBits=false, relocatedPointerBits=false;
  StoreInst *addressStore=nullptr;};
// Diagnostic relocation domain for incoming addresses with low tag bits.
// Private argument objects are aligned to eight bytes. Retain both identity
// and every tag bit in separate observations; unexpected words stay visible.
struct ExchangeTarget {unsigned argument;uint64_t mask;};
static std::optional<ExchangeTarget> exchangeTarget(Value *value,unsigned depth=0) {
  if(depth>32)return std::nullopt;
  if(auto *argument=dyn_cast<Argument>(value);argument && argument->getType()->isPointerTy())
    return ExchangeTarget{argument->getArgNo(),0};
  if(auto *conversion=dyn_cast<PtrToIntInst>(value))return exchangeTarget(conversion->getPointerOperand(),depth+1);
  if(auto *conversion=dyn_cast<IntToPtrInst>(value))return exchangeTarget(conversion->getOperand(0),depth+1);
  if(auto *choice=dyn_cast<SelectInst>(value)) {
    auto left=exchangeTarget(choice->getTrueValue(),depth+1),right=exchangeTarget(choice->getFalseValue(),depth+1);
    if(left && right && left->argument==right->argument)return ExchangeTarget{left->argument,left->mask|right->mask};
  }
  if(auto *operation=dyn_cast<BinaryOperator>(value);operation && operation->getOpcode()==Instruction::Or) {
    for(unsigned index=0;index<2;++index) {
      auto *constant=dyn_cast<ConstantInt>(operation->getOperand(index));
      auto target=exchangeTarget(operation->getOperand(1-index),depth+1);
      if(constant && constant->getValue().getActiveBits()<=3 && target)
        return ExchangeTarget{target->argument,target->mask|constant->getZExtValue()};
    }
  }
  return std::nullopt;
}
// Diagnostic input domain: one level of private, read-only pointer slots.
// Preserve the original loads; no borrowed objects or production contracts.
static bool privatePointerLeaf(LoadInst &load) {
  if(load.isAtomic() || !load.getType()->isPointerTy() ||
      load.getType()->getPointerAddressSpace())return false;
  bool read=false;
  for(User *user:load.users()) {
    if(isa<DbgVariableIntrinsic>(user))continue;
    if(auto *compare=dyn_cast<ICmpInst>(user)) {
      if(!compare->isEquality())return false;
      continue;
    }
    auto *child=dyn_cast<LoadInst>(user);
    if(!child || child->getPointerOperand()!=&load || child->isAtomic() ||
        !child->getType()->isPointerTy() || child->getType()->getPointerAddressSpace())return false;
    for(User *leafUser:child->users()) {
      if(isa<DbgVariableIntrinsic>(leafUser))continue;
      auto *compare=dyn_cast<ICmpInst>(leafUser);
      if(!compare || !compare->isEquality() || !isa<ConstantPointerNull>(
          compare->getOperand(compare->getOperand(0)==child ? 1 : 0)))return false;
    }
    read=true;
  }
  return read;
}
class WriterReferences : public ValueMaterializer {
  Module &module;
  Function &original;
  ArrayRef<Function *> bodies;
  DenseMap<Function *,Function *> functions;
  DenseMap<GlobalVariable *,GlobalVariable *> globals;
  ValueToValueMapTy mapping;
public:
  bool hasStorage=false;
  struct CpuScalar { GlobalVariable *storage; IntegerType *type; bool padded; unsigned instances; };
  SmallVector<CpuScalar,4> cpuScalars;
  explicit WriterReferences(Module &m,Function &f,ArrayRef<Function *> b):module(m),original(f),bodies(b) {}
  static bool scalarStorage(Type *type) {
    if(type->isIntegerTy())return type->getIntegerBitWidth()<=64;
    if(auto *array=dyn_cast<ArrayType>(type))return scalarStorage(array->getElementType());
    if(auto *record=dyn_cast<StructType>(type)) {
      if(record->isOpaque())return false;
      for(Type *field:record->elements())if(!scalarStorage(field))return false;
      return true;
    }
    return false;
  }
  static bool scalarInitializer(Constant *value) {
    if(isa<ConstantInt>(value) || isa<ConstantAggregateZero>(value) ||
        isa<ConstantDataSequential>(value))return scalarStorage(value->getType());
    if(!isa<ConstantArray>(value) && !isa<ConstantStruct>(value))return false;
    for(Value *operand:value->operands())
      if(!scalarInitializer(cast<Constant>(operand)))return false;
    return true;
  }
  static bool literalRecordInitializer(Constant *value) {
    if(isa<ConstantInt>(value) || isa<ConstantAggregateZero>(value) ||
        isa<ConstantPointerNull>(value) || isa<ConstantDataSequential>(value))return true;
    if(!isa<ConstantArray>(value) && !isa<ConstantStruct>(value))return false;
    return llvm::all_of(value->operands(),[](Value *operand) {
      auto *constant=dyn_cast<Constant>(operand);
      return constant && literalRecordInitializer(constant);
    });
  }
  Value *materialize(Value *value) override {
    if(auto *function=dyn_cast<Function>(value)) {
      if(auto *copy=functions.lookup(function))return copy;
      auto *copy=Function::Create(function->getFunctionType(),GlobalValue::ExternalLinkage,
          function->getAddressSpace(),function->getName(),&module);
      functions[function]=copy;
      copy->copyAttributesFrom(function);copy->setLinkage(GlobalValue::ExternalLinkage);
      copy->setComdat(nullptr);copy->setSection("");
      if(!function->isDeclaration()) {
        mapping[function]=copy;
        auto dest=copy->arg_begin();for(Argument &argument:function->args())mapping[&argument]=&*dest++;
        SmallVector<ReturnInst *,8> returns;
        CloneFunctionInto(copy,function,mapping,CloneFunctionChangeType::DifferentModule,returns,"",nullptr,nullptr,this);
        // Cloning restores source text sections from the definition. Match
        // whole-image units: native text sections are BPF subprograms, not
        // entry sections. Leave the native oracle's source section intact.
        if(!Native)copy->setSection("");
        copy->removeFnAttr(Attribute::AlwaysInline);copy->addFnAttr(Attribute::NoInline);
        for(StringRef name:{"fentry-call","fentry-record","patchable-function-entry","patchable-function-prefix"})copy->removeFnAttr(name);
      }
      return copy;
    }
    // Read-only scalar configuration is an input to the differential. Own a
    // private copy at its source initializer on each side; never borrow native
    // objects or supply storage for source writes or pointer representations.
    if(auto *global=dyn_cast<GlobalVariable>(value)) {
      if(auto *copy=globals.lookup(global))return copy;
      // Diagnostic input objects only. Native GS runs with its private
      // template at GS base zero; compiled code uses the normal instance
      // array and CPU helper. Never replace the source instructions or turn
      // pointer-valued state into a capability.
      if(PerCpuScalarStorage && InstructionEffects && global->hasInitializer() &&
          !global->isConstant() && !global->getAddressSpace() && !global->isThreadLocal()) {
        Type *type=global->getValueType();unsigned instances=0;bool padded=false;
        if(Native && global->getSection().starts_with(".data..percpu")) {
          // The original source template is one scalar, not a native kernel
          // object borrowed by the diagnostic process.
        } else if(!Native && global->getMetadata("ebpfos.percpu.source")) {
          auto *array=dyn_cast<ArrayType>(type);
          if(array) {
            instances=array->getNumElements();type=array->getElementType();
            if(auto *record=dyn_cast<StructType>(type); record && record->getNumElements()==2) {
              auto *tail=dyn_cast<ArrayType>(record->getElementType(1));
              if(tail && tail->getElementType()->isIntegerTy(8)) {
                padded=true;type=record->getElementType(0);
              }
            }
          }
        } else type=nullptr;
        auto *integer=dyn_cast_or_null<IntegerType>(type);
        if(integer && integer->getBitWidth()<=64 &&
            (Native || instances) && scalarInitializer(global->getInitializer())) {
          auto *copy=new GlobalVariable(module,global->getValueType(),false,
              GlobalValue::InternalLinkage,global->getInitializer(),global->getName());
          copy->setAlignment(global->getAlign().valueOrOne());
          globals[global]=copy;cpuScalars.push_back({copy,integer,padded,instances});
          errs()<<"WRITER_PRIVATE_CPU_SCALAR "<<global->getName()
                <<" instances="<<instances<<" bits="<<integer->getBitWidth()<<'\n';
          return copy;
        }
      }
      for(StringRef input:ScalarGlobalInputs) {
        auto [name,path]=input.split('=');
        if(name!=global->getName())continue;
        const auto &layout=original.getParent()->getDataLayout();
        auto data=MemoryBuffer::getFile(path);
        if(!Native || !InstructionEffects || path.empty() || !data ||
            global->getAddressSpace() || global->isThreadLocal() ||
            !scalarStorage(global->getValueType()) ||
            (*data)->getBufferSize()!=layout.getTypeAllocSize(global->getValueType()).getFixedValue()) {
          errs()<<"invalid private scalar global input: "<<input<<'\n';
          hasStorage=true;return nullptr;
        }
        // Byte storage also preserves the input's padding. Original typed
        // GEPs and asm operands still address the same exact source extent.
        auto *initial=ConstantDataArray::getString(module.getContext(),(*data)->getBuffer(),false);
        auto *copy=new GlobalVariable(module,initial->getType(),false,
            GlobalValue::InternalLinkage,initial,global->getName());
        copy->setAlignment(global->getAlign().value_or(layout.getABITypeAlign(global->getValueType())));
        globals[global]=copy;
        errs()<<"WRITER_PRIVATE_SCALAR_INPUT "<<input<<" bytes="<<(*data)->getBufferSize()<<'\n';
        return copy;
      }
      bool optionalDefault=false;
      for(Function *body:bodies)for(Argument &argument:body->args()) {
        auto *source=ebpfos::scalarArgumentSource(argument);
        auto *record=ebpfos::writableSourceRecordType(argument,source);
        if(!record || !ebpfos::optionalRecordDefaultObject(global,*record) ||
            !ebpfos::optionalRecordWriter(argument,source))continue;
        for(User *user:argument.users())if(auto *choice=dyn_cast<SelectInst>(user))
          optionalDefault |= choice->getTrueValue()==global || choice->getFalseValue()==global;
      }
      if(optionalDefault && global->hasInitializer() && literalRecordInitializer(global->getInitializer())) {
        auto *copy=new GlobalVariable(module,global->getValueType(),false,
            GlobalValue::InternalLinkage,global->getInitializer(),global->getName());
        globals[global]=copy;copy->setAlignment(global->getAlign().valueOrOne());
        errs()<<"WRITER_PRIVATE_STATIC_DEFAULT "<<global->getName()<<'\n';
        return copy;
      }
      bool read=false,closed=true;
      auto refersToGlobal=[&](Value *value) {
        SmallVector<Value *,8> pending{value};SmallPtrSet<Value *,8> seen;
        while(!pending.empty()) {
          auto *next=pending.pop_back_val();if(next==global)return true;
          if(!seen.insert(next).second)continue;
          if(auto *expression=dyn_cast<ConstantExpr>(next))
            for(Value *operand:expression->operands())pending.push_back(operand);
        }
        return false;
      };
      for(Function *body:bodies)for(Instruction &instruction:instructions(body))
        for(Value *operand:instruction.operands())if(refersToGlobal(operand)) {
          if(!scalarStorage(global->getValueType())) {closed=false;read=true;continue;}
          auto *load=dyn_cast<LoadInst>(&instruction);
          auto *transfer=dyn_cast<MemTransferInst>(&instruction);
          int64_t offset=0;
          const auto &layout=original.getParent()->getDataLayout();
          uint64_t extent=layout.getTypeAllocSize(global->getValueType()).getFixedValue();
          bool scalarLoad=load && load->getType()->isIntegerTy() &&
              load->getType()->getIntegerBitWidth()<=64 &&
              GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,layout)==global &&
              offset>=0 && uint64_t(offset)<extent &&
              layout.getTypeStoreSize(load->getType()).getFixedValue()<=extent-uint64_t(offset);
          auto *length=transfer ? dyn_cast<ConstantInt>(transfer->getLength()) : nullptr;
          bool scalarCopy=transfer && global->isConstant() && length &&
              length->getValue().getActiveBits()<=64 && length->getZExtValue() &&
              GetPointerBaseWithConstantOffset(transfer->getSource(),offset,layout)==global &&
              getUnderlyingObject(transfer->getDest())!=global && offset>=0 &&
              uint64_t(offset)<extent && length->getZExtValue()<=extent-uint64_t(offset);
          closed &= scalarLoad || scalarCopy;
          read=true;
        }
      if((global->isConstant() || (read && closed)) && global->hasInitializer() &&
          !global->getAddressSpace() && !global->isThreadLocal() &&
          scalarStorage(global->getValueType()) && scalarInitializer(global->getInitializer())) {
        auto *copy=new GlobalVariable(module,global->getValueType(),global->isConstant(),
            GlobalValue::InternalLinkage,global->getInitializer(),global->getName());
        globals[global]=copy;
        copy->copyAttributesFrom(global);copy->setLinkage(GlobalValue::InternalLinkage);
        copy->setVisibility(GlobalValue::DefaultVisibility);
        copy->setComdat(nullptr);copy->setSection("");
        errs()<<"WRITER_SCALAR_CONFIG "<<global->getName()<<" = "<<*global->getInitializer()<<'\n';
        return copy;
      }
    }
    if(isa<GlobalValue>(value)) {
      errs()<<"writer diagnostic requires no external storage: "<<*value<<'\n';
      hasStorage=true;
    }
    return nullptr;
  }
};

struct WriterView {
  uint64_t bytes;
  uint64_t alignment;
  SmallVector<WriterField,8> fields, writes;
  GlobalVariable *defaultObject=nullptr;
};
static DIType *pointeeDescription(Argument &argument) {
  auto *scope=argument.getParent()->getSubprogram();
  if(!scope || !scope->getType())return nullptr;
  auto *signature=scope->getType();
  if(auto *original=argument.getParent()->getMetadata("ebpfos.source.value-abi"))
    if(original->getNumOperands()==1)
      if(auto *source=dyn_cast_or_null<DISubroutineType>(original->getOperand(0)))signature=source;
  auto types=signature->getTypeArray();
  if(types.size()!=argument.getParent()->arg_size()+1)return nullptr;
  DIType *type=dyn_cast_or_null<DIType>(types[argument.getArgNo()+1]);
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    if(derived->getTag()==dwarf::DW_TAG_pointer_type) {type=derived->getBaseType();break;}
    type=derived->getBaseType();
  }
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type))type=derived->getBaseType();
  if(!type || !type->getSizeInBits() || type->getSizeInBits()%8)return nullptr;
  return type;
}
static std::optional<WriterView> writerView(Argument &argument) {
  auto *type=pointeeDescription(argument);if(!type)return std::nullopt;
  WriterView view{type->getSizeInBits()/8,std::max(uint64_t(8),uint64_t(type->getAlignInBits()/8)),{}, {}};
  // A record pointer can designate an output array. Allocate the actual
  // statically bounded byte requirement in both private guests; preserve the
  // original source element description and every body instruction.
  view.bytes=std::max(view.bytes,ebpfos::writableByteExtent(argument,
      ebpfos::scalarArgumentSource(argument)));
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  SmallVector<std::pair<Value *,int64_t>,16> pending{{&argument,0}};
  DenseMap<Value *,SmallVector<int64_t,4>> seen;
  auto append=[](auto &fields,WriterField field,bool writing=false) {
    for(auto &old:fields)if(old.offset==field.offset && old.type==field.type) {
      old.pointerBits|=field.pointerBits;old.pointerLeaf|=field.pointerLeaf;old.tagMask|=field.tagMask;
      old.literalPointerBits|=field.literalPointerBits;
      old.relocatedPointerBits|=field.relocatedPointerBits;
      if(old.relocatedPointerBits) {
        // A mixed saved choice needs both its relocation identity and residual
        // bits, rather than the single-target equality observation below.
        old.selfTarget.reset();old.targetArgument.reset();old.addressStore=nullptr;
        return true;
      }
      if(field.inputRange) {
        old.inputRange=old.inputRange ? old.inputRange->intersectWith(*field.inputRange) : field.inputRange;
        if(old.inputRange->isEmptySet())return false;
      }
      if(old.selfTarget==field.selfTarget && old.targetArgument==field.targetArgument) {
        old.zeroWrite&=field.zeroWrite;
        if(old.selfTarget && (!old.addressStore || !field.addressStore))old.addressStore=nullptr;
        if(old.addressStore && field.addressStore) {
          if(old.addressStore->getParent()!=field.addressStore->getParent())old.addressStore=nullptr;
          else if(old.addressStore->comesBefore(field.addressStore))old.addressStore=field.addressStore;
        }
        return true;
      }
      // A straight-line constructor may initialize a self link and then
      // replace it with another private object's fixed address. Observe the
      // last original store, independently of the order of LLVM's use lists.
      // Conditional or different-block alternatives still need a richer
      // observation model and remain excluded from this diagnostic.
      if(old.selfTarget && field.selfTarget && old.addressStore && field.addressStore &&
          old.addressStore->getParent()==field.addressStore->getParent()) {
        if(old.addressStore->comesBefore(field.addressStore)) {
          old.selfTarget=field.selfTarget;old.targetArgument=field.targetArgument;
          old.addressStore=field.addressStore;old.zeroWrite=field.zeroWrite;
        }
        return true;
      }
      // NULL and the same fixed target use identity observations. Arbitrary
      // integer stores and different targets need more than a boolean;
      // complete literal pointer alternatives are handled separately below.
      if(old.selfTarget && !field.selfTarget && (!writing || field.zeroWrite))return true;
      if(field.selfTarget && !old.selfTarget && (!writing || old.zeroWrite)) {
        old.selfTarget=field.selfTarget;old.targetArgument=field.targetArgument;old.zeroWrite=false;old.tagMask=field.tagMask;return true;
      }
      // A complete literal pointer store (for example list poison) can share
      // a slot with its fixed self link. Observe both relocation domain and
      // all residual bits; never collapse foreign/sentinel bits to a boolean.
      if(old.selfTarget && !field.selfTarget && field.literalPointerBits)return true;
      if(field.selfTarget && !old.selfTarget && old.literalPointerBits) {
        old.selfTarget=field.selfTarget;old.targetArgument=field.targetArgument;
        old.zeroWrite=false;return true;
      }
      return false;
    }
    fields.push_back(field);return true;
  };
  while(!pending.empty()) {
    auto [value,offset]=pending.pop_back_val();
    auto &visited=seen[value];
    if(is_contained(visited,offset))continue;
    if((isa<Argument>(value) && !visited.empty()) || visited.size()>=256)return std::nullopt;
    visited.push_back(offset);
    for(User *user:value->users()) {
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *compare=dyn_cast<ICmpInst>(user)) {
        if(value!=&argument || offset || !compare->isEquality() ||
            !isa<ConstantPointerNull>(compare->getOperand(compare->getOperand(0)==value ? 1 : 0)))return std::nullopt;
        continue;
      }
      if(isa<PHINode>(user) || isa<SelectInst>(user)) {
        if(ebpfos::mutableAddressCopy(*cast<Value>(user)) &&
            ebpfos::numericPointerRead(*cast<Value>(user)))continue;
        if(value==&argument && !offset && ebpfos::optionalRecordWriter(argument,
            ebpfos::scalarArgumentSource(argument))) {
          auto *choice=dyn_cast<SelectInst>(user);
          auto *other=choice ? dyn_cast<GlobalVariable>(choice->getTrueValue()==value ?
              choice->getFalseValue() : choice->getTrueValue()) : nullptr;
          auto *record=ebpfos::writableSourceRecordType(argument,ebpfos::scalarArgumentSource(argument));
          if(other && record && ebpfos::optionalRecordDefaultObject(other,*record)) {
            if(view.defaultObject && view.defaultObject!=other)return std::nullopt;
            view.defaultObject=other;pending.push_back({choice,0});continue;
          }
        }

        auto join=writer_diagnostic::fixedAddresses(cast<Value>(user));
        if(!join)join=writer_diagnostic::fixedAddresses(cast<Value>(user),&argument);
        if(!join)return std::nullopt;
        auto root=seen.find(join->root);
        if(root==seen.end() || root->second.size()!=1)return std::nullopt;
        for(int64_t alternative:join->offsets) {
          int64_t next;
          if(__builtin_add_overflow(root->second.front(),alternative,&next))return std::nullopt;
          pending.push_back({cast<Value>(user),next});
        }
        continue;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value)return std::nullopt;
        auto addresses=writer_diagnostic::fixedAddresses(gep);
        if(!addresses)addresses=writer_diagnostic::fixedAddresses(gep,&argument);
        if(!addresses && seen.contains(gep->getPointerOperand())) {
          APInt delta(layout.getIndexTypeSizeInBits(gep->getType()),0);
          if(gep->accumulateConstantOffset(layout,delta) && delta.isSignedIntN(64)) {
            int64_t next;
            if(__builtin_add_overflow(offset,delta.getSExtValue(),&next))return std::nullopt;
            pending.push_back({gep,next});continue;
          }
        }
        auto root=addresses ? seen.find(addresses->root) : seen.end();
        if(!addresses || root==seen.end() || root->second.size()!=1)return std::nullopt;
        for(int64_t alternative:addresses->offsets) {
          int64_t next;
          if(__builtin_add_overflow(root->second.front(),alternative,&next))return std::nullopt;
          pending.push_back({gep,next});
        }
        continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {pending.push_back({cast,offset});continue;}
      if(auto *integer=dyn_cast<PtrToIntInst>(user)) {
        if(integer->getPointerOperand()!=value || integer->getType()->getIntegerBitWidth()!=64)return std::nullopt;
        if(ebpfos::numericExchangeUses(*integer) || ebpfos::numericUserAddressUses(*integer))continue;
        for(User *observation:integer->users()) {
          if(isa<DbgVariableIntrinsic>(observation))continue;
          if(auto *difference=dyn_cast<BinaryOperator>(observation);
              difference && ebpfos::sameObjectPointerDifference(*difference))continue;
          auto *store=dyn_cast<StoreInst>(observation);
          auto destination=store ? writer_diagnostic::fixedAddresses(store->getPointerOperand()) : std::nullopt;
          if(!store || store->isAtomic() || store->getValueOperand()!=integer ||
              !destination || destination->root!=&argument)return std::nullopt;
        }
        continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user)) {
        auto *sourceValue=store->getValueOperand();
        if(auto *integer=dyn_cast<PtrToIntInst>(sourceValue)) {
          if(integer->getType()->getIntegerBitWidth()!=64)return std::nullopt;
          sourceValue=integer->getPointerOperand();
        }
        if(!store->isAtomic() && sourceValue->getType()->isPointerTy() &&
            !ebpfos::literalPointerStorage(*sourceValue)) {
          int64_t from=0;
          auto *source=GetPointerBaseWithConstantOffset(sourceValue,from,layout);
          auto dest=writer_diagnostic::fixedAddresses(store->getPointerOperand());
          auto *sourceArgument=dyn_cast<Argument>(source);
          if(!sourceArgument && dest && dest->root==&argument &&
              ebpfos::mutableAddressCopy(*sourceValue) && ebpfos::numericPointerRead(*sourceValue)) {
            for(int64_t to:dest->offsets) {
              if(to<0 || uint64_t(to)>=view.bytes || 8>view.bytes-uint64_t(to))return std::nullopt;
              WriterField field{to,IntegerType::get(argument.getContext(),64)};
              field.relocatedPointerBits=true;
              if(!append(view.fields,field) || !append(view.writes,field,true))return std::nullopt;
            }
            continue;
          }
          if(dest && dest->root==&argument && sourceArgument &&
              ebpfos::userAddressArgument(*sourceArgument)) {
            // User addresses are finite numeric inputs, never relocated kernel
            // objects. Observe all eight stored bytes identically in both guests.
            for(int64_t to:dest->offsets) {
              if(to<0 || uint64_t(to)>=view.bytes || 8>view.bytes-uint64_t(to))return std::nullopt;
              WriterField field{to,IntegerType::get(argument.getContext(),64)};
              if(!append(view.fields,field) || !append(view.writes,field,true))return std::nullopt;
            }
            continue;
          }
          if(dest && dest->root==&argument &&
              ebpfos::loadedPointerRepresentation(*sourceValue)) {
            // Opaque loaded address bits are initialized identically in the
            // two private inputs. Observe the full copied representation,
            // without replacing the source store or granting dereference.
            for(int64_t to:dest->offsets) {
              if(to<0 || uint64_t(to)>=view.bytes ||
                  layout.getPointerSize(0)>view.bytes-uint64_t(to))return std::nullopt;
              WriterField field{to,IntegerType::get(argument.getContext(),layout.getPointerSizeInBits(0))};
              field.pointerBits=true;
              if(!append(view.fields,field) || !append(view.writes,field,true))return std::nullopt;
            }
            continue;
          }
          if(!sourceArgument && dest && dest->root==&argument) {
            auto sources=writer_diagnostic::fixedAddresses(sourceValue);
            auto delta=writer_diagnostic::addressDelta(sourceValue,store->getPointerOperand());
            if(!sources || sources->root!=&argument || !delta)return std::nullopt;
            for(int64_t to:dest->offsets) {
              int64_t from;
              if(__builtin_add_overflow(to,*delta,&from) || from<0 || to<0 ||
                  !is_contained(sources->offsets,from) || uint64_t(from)>=view.bytes ||
                  uint64_t(to)>=view.bytes || layout.getPointerSize(0)>view.bytes-uint64_t(to))return std::nullopt;
              WriterField field{to,IntegerType::get(argument.getContext(),layout.getPointerSizeInBits(0)),from};
              if(!append(view.fields,field) || !append(view.writes,field,true))return std::nullopt;
            }
            continue;
          }
          if(!dest || !sourceArgument || sourceArgument->getParent()!=argument.getParent() || from<0)return std::nullopt;
          if(sourceArgument==&argument && dest->root!=&argument) {
            // The other object's view observes this complete-slot copy. This
            // input supplies only its address, never borrowed native storage.
            if(!ebpfos::argumentPointerRepresentation(*sourceValue) &&
                !ebpfos::incomingAddressCopyArgument(*sourceArgument) &&
                !ebpfos::mutableAddressCopy(*sourceValue))return std::nullopt;
            continue;
          }
          if(dest->root!=&argument)return std::nullopt;
          uint64_t sourceBytes=view.bytes;
          if(sourceArgument!=&argument) {
            auto *pointer=dyn_cast_or_null<DIDerivedType>(ebpfos::mutableStorageType(
                ebpfos::scalarArgumentSource(*sourceArgument)));
            auto *pointee=pointer ? pointer->getBaseType() : nullptr;
            if(ebpfos::incomingAddressCopyArgument(*sourceArgument))
              pointee=ebpfos::incomingReadObject(*sourceArgument);
            if((!ebpfos::argumentPointerRepresentation(*sourceValue) &&
                !ebpfos::incomingAddressCopyArgument(*sourceArgument) &&
                !ebpfos::mutableAddressCopy(*sourceValue)) || !pointee ||
                !pointee->getSizeInBits() || pointee->getSizeInBits()%8)return std::nullopt;
            sourceBytes=pointee->getSizeInBits()/8;
          }
          if(uint64_t(from)>=sourceBytes)return std::nullopt;
          // Observe topology, not relocated address bits. The original root
          // and its pointer stores remain unchanged on both sides.
          for(int64_t to:dest->offsets) {
            if(to<0 || uint64_t(to)>=view.bytes ||
                layout.getPointerSize(0)>view.bytes-uint64_t(to))return std::nullopt;
            WriterField field{to,IntegerType::get(argument.getContext(),layout.getPointerSizeInBits(0)),from};
            if(sourceArgument!=&argument)field.targetArgument=sourceArgument->getArgNo();
            int64_t fixedOffset=0;
            if(dest->offsets.size()==1 && GetPointerBaseWithConstantOffset(
                store->getPointerOperand(),fixedOffset,layout)==&argument && fixedOffset==to)
              field.addressStore=store;
            if(!append(view.fields,field) || !append(view.writes,field,true))return std::nullopt;
          }
          continue;
        }
      }
      if(auto *memory=dyn_cast<MemIntrinsic>(user)) {
        auto *length=dyn_cast<ConstantInt>(memory->getLength());
        bool write=memory->getDest()==value;
        auto *transfer=dyn_cast<MemTransferInst>(memory);
        if((!write && (!transfer || transfer->getSource()!=value)) || offset<0 || !length ||
            length->getValue().getActiveBits()>64)return std::nullopt;
        uint64_t count=length->getZExtValue();
        if(!count || uint64_t(offset)>=view.bytes || count>view.bytes-uint64_t(offset))return std::nullopt;
        // Observe the original fixed byte range in ordinary scalar chunks;
        // do not change the source transfer on either side of the comparison.
        for(uint64_t at=0;at<count;) {
          uint64_t width=count-at>=8 ? 8 : count-at>=4 ? 4 : count-at>=2 ? 2 : 1;
          WriterField field{offset+int64_t(at),IntegerType::get(argument.getContext(),width*8)};
          auto *fill=dyn_cast<MemSetInst>(memory);
          auto *byte=fill ? dyn_cast<ConstantInt>(fill->getValue()) : nullptr;
          field.zeroWrite=write && byte && byte->isZero();
          if(!append(view.fields,field) || (write && !append(view.writes,field,true)))return std::nullopt;at+=width;
        }
        continue;
      }
      if(auto *call=dyn_cast<CallBase>(user)) {
        // The compiler retains a decoded instruction's fixed footprint even
        // when its proof is an opaque inline-asm call. Observe that original
        // scalar slot; both guests still execute their unchanged source body.
        // The diagnostic description supplies neither storage nor authority
        // to the production compiler or verifier.
        bool operation = false;
        for (Use &use : call->args()) if (use.get() == value) {
          auto memory = ebpfos::protectedStoreMemoryAccess(*call, use);
          if (!memory) continue;
          if (offset < 0 || uint64_t(offset) >= view.bytes ||
              memory->bytes > view.bytes - uint64_t(offset)) return std::nullopt;
          WriterField field{offset, IntegerType::get(argument.getContext(), memory->bytes * 8)};
          if (!append(view.fields, field) ||
              (memory->writes && !append(view.writes, field, true))) return std::nullopt;
          operation = true;
        }
        if (operation) continue;
        auto *callee=call->getCalledFunction();
        if(!callee || callee->isDeclaration() || callee->isVarArg() || call->hasOperandBundles())return std::nullopt;
        bool forwarded=false;
        for(unsigned index=0;index<call->arg_size();++index)if(call->getArgOperand(index)==value) {
          if(index>=callee->arg_size() || !callee->getArg(index)->getType()->isPointerTy())return std::nullopt;
          pending.push_back({callee->getArg(index),offset});forwarded=true;
        }
        if(!forwarded)return std::nullopt;
        continue;
      }
      Value *address=nullptr;IntegerType *integer=nullptr;bool write=false;
      if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->isAtomic())return std::nullopt;
        address=load->getPointerOperand();integer=dyn_cast<IntegerType>(load->getType());
        if(!integer && (ebpfos::numericPointerRead(*load) || privatePointerLeaf(*load)))
          integer=IntegerType::get(load->getContext(),layout.getPointerSizeInBits(0));
      }
      if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->isAtomic())return std::nullopt;
        address=store->getPointerOperand();integer=dyn_cast<IntegerType>(store->getValueOperand()->getType());write=true;
        if(!integer && ebpfos::literalPointerStorage(*store->getValueOperand()))
          integer=IntegerType::get(store->getContext(),layout.getPointerSizeInBits(0));
      }
      // Atomic updates still touch one ordinary scalar slot. Observe its
      // input and final bits without changing the source atomic operation or
      // ordering. The differential owns this object privately on both sides;
      // this checks sequential results, not concurrent linearizability.
      if(auto *rmw=dyn_cast<AtomicRMWInst>(user)) {
        address=rmw->getPointerOperand();integer=dyn_cast<IntegerType>(rmw->getValOperand()->getType());write=true;
        if(rmw->getOperation()==AtomicRMWInst::Xchg && rmw->getMetadata("ebpfos.pointer.representation.exchange")) {
          auto target=exchangeTarget(rmw->getValOperand());
          if(!target || address!=value || !integer || !integer->isIntegerTy(64) ||
              offset<0 || uint64_t(offset)>=view.bytes || 8>view.bytes-uint64_t(offset))return std::nullopt;
          WriterField field{offset,integer,0};field.targetArgument=target->argument;field.tagMask=target->mask;
          if(!append(view.fields,field) || !append(view.writes,field,true))return std::nullopt;
          continue;
        }
      }
      if(auto *exchange=dyn_cast<AtomicCmpXchgInst>(user)) {
        address=exchange->getPointerOperand();integer=dyn_cast<IntegerType>(exchange->getCompareOperand()->getType());write=true;
      }
      // A readonly parameter may name the first member of a larger source
      // object (for example bpf_map inside bpf_array). Both private guests
      // allocate its actual observed scalar-read footprint. This is diagnostic
      // input construction, not an incoming-object or verifier contract.
      if(address==value && integer && integer->getBitWidth()<=64 && offset>=0 &&
          isa<LoadInst>(user) && argument.onlyReadsMemory())
        view.bytes=std::max(view.bytes,uint64_t(offset)+layout.getTypeStoreSize(integer).getFixedValue());
      if(address!=value || !integer || integer->getBitWidth()>64 || offset<0 ||
          uint64_t(offset)>=view.bytes ||
          layout.getTypeStoreSize(integer).getFixedValue()>view.bytes-uint64_t(offset))return std::nullopt;
      WriterField field{offset,integer};
      if(auto *load=dyn_cast<LoadInst>(user)) {
        field.pointerBits=load->getType()->isPointerTy();
        field.pointerLeaf=privatePointerLeaf(*load);
        if(auto *range=load->getMetadata(LLVMContext::MD_range)) {
          field.inputRange=getConstantRangeFromMetadata(*range);
          if(field.inputRange->isEmptySet())return std::nullopt;
        }
      }
      auto *store=dyn_cast<StoreInst>(user);
      auto *constant=store ? dyn_cast<Constant>(store->getValueOperand()) : nullptr;
      field.zeroWrite=write && constant && constant->isNullValue();
      field.literalPointerBits=store && store->getValueOperand()->getType()->isPointerTy() &&
          ebpfos::literalPointerStorage(*store->getValueOperand()) && !field.zeroWrite;
      if(!append(view.fields,field) || (write && !append(view.writes,field,true)))return std::nullopt;
    }
  }
  // A relocated link must not also be observed as overlapping raw bits.
  for(auto field:view.fields)if(field.selfTarget)
    for(auto other:view.fields)if(other.offset!=field.offset || other.type!=field.type) {
      uint64_t width=layout.getTypeStoreSize(field.type),size=layout.getTypeStoreSize(other.type);
      if(field.offset<other.offset+int64_t(size) && other.offset<field.offset+int64_t(width))return std::nullopt;
    }
  // Use physical field order on both sides. LLVM user iteration order can
  // change during lowering and must not permute inputs and observations.
  auto physicalOrder=[](WriterField a,WriterField b) {
    return a.offset!=b.offset ? a.offset<b.offset :
        a.type->getBitWidth()<b.type->getBitWidth();
  };
  llvm::sort(view.fields,physicalOrder);
  llvm::sort(view.writes,physicalOrder);
  return view;
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  if(PerCpuScalarStorage && (!InstructionEffects || !MemoryInput || Control!="valid"))return 2;
  if(!ScalarGlobalInputs.empty() && (!Native || !InstructionEffects))return 2;
  if(!MemoryInput || (Control!="valid" && Control!="null" && Control!="readonly" && Control!="undersized") ||
      (Native && Control!="valid"))return 2;
  LLVMContext context;SMDiagnostic error;auto source=parseIRFile(Input,error,context);
  if(!source) {error.print(argv[0],errs());return 1;}
  auto *original=source->getFunction(Entry);
  if(!original || original->isDeclaration() || original->isVarArg() || original->arg_size()>5)return 2;
  if(ShortArgument.getNumOccurrences() &&
      (Control!="undersized" || ShortArgument>=original->arg_size() ||
       !original->getArg(ShortArgument)->getType()->isPointerTy()))return 2;
  auto *resultType=original->getReturnType();
  if(!resultType->isVoidTy() &&
      (!resultType->isIntegerTy() || resultType->getIntegerBitWidth()>64))return 2;
  // A lifter's derived IR may describe the memory footprint of source asm.
  // Both guests use that observation schema; clone the original native body,
  // including its original assembly, independently and unchanged below.
  auto viewSource=ViewInput.empty() ? nullptr : parseIRFile(ViewInput,error,context);
  if(!ViewInput.empty() && !viewSource) {error.print(argv[0],errs());return 1;}
  auto *viewRoot=viewSource ? viewSource->getFunction(Entry) : original;
  if(!viewRoot || viewRoot->isDeclaration() || viewRoot->arg_size()!=original->arg_size() ||
      viewRoot->getFunctionType()!=original->getFunctionType() ||
      viewRoot->getParent()->getDataLayout().getPointerSize(0)!=source->getDataLayout().getPointerSize(0) ||
      viewRoot->getParent()->getDataLayout().isLittleEndian()!=source->getDataLayout().isLittleEndian())return 2;
  DenseMap<unsigned,WriterView> views;
  unsigned outputs=0,writes=0;
  for(Argument &arg:original->args()) {
    if(arg.getType()->isIntegerTy() && arg.getType()->getIntegerBitWidth()<=64)continue;
    if(!arg.getType()->isPointerTy() || arg.getType()->getPointerAddressSpace())return 2;
    if(ebpfos::userAddressArgument(*viewRoot->getArg(arg.getArgNo())))continue;
    auto view=writerView(*viewRoot->getArg(arg.getArgNo()));if(!view) {errs()<<"unsupported writer view: "<<arg<<'\n';return 2;}
    auto *originalType=pointeeDescription(arg);
    auto *viewType=pointeeDescription(*viewRoot->getArg(arg.getArgNo()));
    if(!originalType || !viewType || originalType->getSizeInBits()!=viewType->getSizeInBits() ||
        originalType->getSizeInBits()/8>view->bytes)return 2;
    outputs+=view->fields.size()*(view->defaultObject ? 2 : 1);
    writes+=view->writes.size();views.try_emplace(arg.getArgNo(),std::move(*view));
  }
  unsigned leafCount=0;
  for(auto &[index,view]:views)for(auto field:view.fields)leafCount+=field.pointerLeaf;
  for(auto &[index,view]:views)
    for(auto field:view.fields)outputs+=(leafCount && field.pointerBits && !field.selfTarget) || field.tagMask ||
        (field.selfTarget && field.literalPointerBits) || field.relocatedPointerBits;
  // Collect fixed in-object alternatives for relocation-aware observations.
  // Loaded bits remain raw unless they exactly equal one of these independent
  // private objects' source addresses. No original body is rewritten.
  std::set<std::pair<unsigned,int64_t>> relocationTargets;
  for(Instruction &instruction:instructions(viewRoot)) {
    if((!isa<PHINode>(instruction) && !isa<SelectInst>(instruction)) ||
        !instruction.getType()->isPointerTy() || !ebpfos::mutableAddressCopy(instruction) ||
        !ebpfos::numericPointerRead(instruction))continue;
    SmallVector<Value *,8> pending{&instruction};SmallPtrSet<Value *,16> seen;
    while(!pending.empty()) {
      Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      int64_t offset=0;
      if(auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
          value,offset,viewRoot->getParent()->getDataLayout()))) {
        auto found=views.find(argument->getArgNo());
        if(found==views.end() || offset<0 || uint64_t(offset)>=found->second.bytes)return 2;
        relocationTargets.insert({argument->getArgNo(),offset});continue;
      }
      if(auto *join=dyn_cast<PHINode>(value))
        for(Value *incoming:join->incoming_values())pending.push_back(incoming);
      if(auto *choice=dyn_cast<SelectInst>(value)) {
        pending.push_back(choice->getTrueValue());pending.push_back(choice->getFalseValue());
      }
    }
  }
  bool window=ObservationSelector || ObservationStart.getNumOccurrences()!=0;
  if(ObservationSelector && ObservationStart.getNumOccurrences())return 2;
  if(!PerCpuScalarStorage &&
      (!writes || !outputs || (!window && outputs>5) || ObservationStart>=outputs)) {
    errs()<<"writer test requires a write and a valid scalar observation window\n";return 2;
  }
  SmallVector<Function *,8> closure{original};SmallPtrSet<Function *,16> seenFunctions{original};
  for(unsigned index=0;index<closure.size();++index)
    for(Instruction &i:instructions(closure[index]))if(auto *call=dyn_cast<CallBase>(&i)) {
      if(InstructionEffects && call->isInlineAsm())continue;
      if(PerCpuScalarStorage && !Native && call->arg_empty() && call->getType()->isIntegerTy(32)) {
        // Only the ordinary stock current-CPU helper emitted by the CPU
        // storage lowering is an available non-function call here.
        auto *cast=dyn_cast<ConstantExpr>(call->getCalledOperand());
        auto *id=cast && cast->getOpcode()==Instruction::IntToPtr ?
            dyn_cast<ConstantInt>(cast->getOperand(0)) : nullptr;
        if(id && id->equalsInt(8))continue;
      }
      auto *callee=call->getCalledFunction();
      if(callee && callee->isIntrinsic())continue;
      if(!callee || callee->isDeclaration() || callee->isVarArg() || call->hasOperandBundles()) {
        errs()<<"writer diagnostic requires available direct callees: "<<i<<'\n';return 2;
      }
      if(seenFunctions.insert(callee).second)closure.push_back(callee);
    }
  if(auto *units=source->getNamedMetadata("llvm.dbg.cu"))
    for(MDNode *node:units->operands())if(auto *cu=dyn_cast<DICompileUnit>(node)) {
      cu->replaceEnumTypes(nullptr);cu->replaceRetainedTypes(nullptr);cu->replaceGlobalVariables(nullptr);
      cu->replaceImportedEntities(nullptr);cu->replaceMacros(nullptr);
    }
  auto unit=std::make_unique<Module>(source->getModuleIdentifier(),context);
  unit->setDataLayout(source->getDataLayout());unit->setTargetTriple(source->getTargetTriple());
  if(auto *flags=source->getModuleFlagsMetadata())
    for(MDNode *node:flags->operands())unit->getOrInsertNamedMetadata("llvm.module.flags")->addOperand(node);
  WriterReferences references(*unit,*original,closure);
  auto *root=cast<Function>(references.materialize(original));
  if(references.hasStorage)return 2; // No borrowed mutable kernel state.
  if(PerCpuScalarStorage && references.cpuScalars.empty())return 2;
  root->setLinkage(GlobalValue::ExternalLinkage);root->removeFnAttr(Attribute::AlwaysInline);
  root->addFnAttr(Attribute::NoInline);
  for(StringRef name:{"fentry-call","fentry-record","patchable-function-entry","patchable-function-prefix"})root->removeFnAttr(name);
  IRBuilder<> b(context);
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{PointerType::get(context,0)},false),
      GlobalValue::ExternalLinkage,"__v_scalar_driver",*unit);
  if(!Native)entry->setSection("syscall");
  entry->addFnAttr(Attribute::OptimizeNone);entry->addFnAttr(Attribute::NoInline);
  b.SetInsertPoint(BasicBlock::Create(context,"entry",entry));
  auto *request=ArrayType::get(b.getInt64Ty(),6);
  struct Observation {Value *address;IntegerType *type;Value *selfTarget;
    std::optional<unsigned> targetArgument;int64_t targetOffset;
    bool pointerBits=false,pointerDomain=false;uint64_t tagMask=0;
    bool literalPointerBits=false, relocatedPointerBits=false;};
  SmallVector<Value *,5> args;SmallVector<Observation,5> observations;
  DenseMap<unsigned,Value *> inputObjects;
  SmallVector<Value *,8> leaves;
  if(leafCount) {
    auto *storage=ArrayType::get(b.getInt64Ty(),leafCount);
    auto *data=new GlobalVariable(*unit,storage,false,GlobalValue::InternalLinkage,
        ConstantAggregateZero::get(storage),"__u_writer_leaf");
    data->setAlignment(Align(8));
    for(unsigned i=0;i<leafCount;++i) {
      auto *address=b.CreateConstInBoundsGEP2_32(storage,data,0,i);
      auto *word=b.CreateAlignedLoad(b.getInt64Ty(),b.CreateConstInBoundsGEP2_32(
          request,entry->getArg(0),0,(WriterInputWord%5+i)%5),Align(8));
      b.CreateAlignedStore(word,address,Align(8));leaves.push_back(address);
    }
    errs()<<"WRITER_PRIVATE_POINTER_LEAVES "<<leafCount<<'\n';
  }
  for(Argument &arg:root->args()) {
    if(ebpfos::userAddressArgument(*viewRoot->getArg(arg.getArgNo()))) {
      // A userspace-domain word, including NULL: never allocate a private
      // kernel object for a user pointer and never dereference these inputs.
      auto *slot=b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,arg.getArgNo()%5);
      auto *bits=b.CreateAnd(b.CreateAlignedLoad(b.getInt64Ty(),slot,Align(8)),b.getInt64(0x7fffffffffffULL));
      args.push_back(b.CreateIntToPtr(bits,arg.getType()));continue;
    }
    auto found=views.find(arg.getArgNo());
    if(found==views.end()) {
      Value *word=b.CreateAlignedLoad(b.getInt64Ty(),b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,arg.getArgNo()),Align(8));
      // Test-domain selection, equally on the two independently owned drivers.
      // The real body/prototype remains unconstrained for stock verification.
      if(ScalarInputLimit)word=b.CreateAdd(b.CreateURem(word,b.getInt64(ScalarInputLimit)),b.getInt64(1));
      args.push_back(b.CreateZExtOrTrunc(word,arg.getType()));continue;
    }
    auto &view=found->second;
    if(Control=="null") {args.push_back(ConstantPointerNull::get(cast<PointerType>(arg.getType())));continue;}
    bool shortened=Control=="undersized" &&
        (!ShortArgument.getNumOccurrences() || ShortArgument==arg.getArgNo());
    auto *bytes=ArrayType::get(b.getInt8Ty(),view.bytes-shortened);
    auto *data=new GlobalVariable(*unit,bytes,Control=="readonly",GlobalValue::InternalLinkage,ConstantAggregateZero::get(bytes),"__u_writer_input");
    inputObjects[arg.getArgNo()]=data;
    data->setAlignment(Align(view.alignment));
    // Place an isolated undersized control in its own standard libbpf data
    // map. Packing it beside another global would leave backing map bytes
    // beyond the shortened C object and fail to test the required boundary.
    if(shortened && ShortArgument.getNumOccurrences())data->setSection(".bss.u_writer_short");
    if(Control!="valid") {args.push_back(data);continue;}
    Value *defaultObject=nullptr;
    bool optionalWriter=ebpfos::optionalRecordWriter(*viewRoot->getArg(arg.getArgNo()),
        ebpfos::scalarArgumentSource(*viewRoot->getArg(arg.getArgNo())));
    if(view.defaultObject) {
      if(!llvm::all_of(view.fields,[](const WriterField &field) {
          return !field.pointerBits && !field.pointerLeaf && !field.selfTarget &&
              !field.targetArgument && !field.tagMask;
        }))return 2;
      auto *actualDefault=original->getParent()->getNamedGlobal(view.defaultObject->getName());
      if(!actualDefault)return 2;
      defaultObject=references.materialize(actualDefault);
      if(!defaultObject || references.hasStorage)return 2;
    }
    unsigned i=0;
    for(auto field:view.fields) {
      // Comparing records needs shared discriminator values as well as
      // distinct values. This changes only diagnostic input columns; each
      // argument still has a separate, independently owned backing object.
      unsigned argumentColumn=WriterSharedInputs ? 0 : arg.getArgNo();
      auto *slot=b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,(argumentColumn+WriterInputWord%5+i++)%5);
      Value *word=b.CreateAlignedLoad(b.getInt64Ty(),slot,Align(8));
      // Boolean views otherwise reused the low bit of an adjacent record's
      // integer discriminator. That made real guarded writes unreachable in
      // the equality-comparison differential. Select another request bit per
      // independently owned argument; both guests receive the same inputs.
      if(field.inputRange && field.inputRange->getLower()==APInt(field.type->getBitWidth(),0) &&
          field.inputRange->getUpper()==APInt(field.type->getBitWidth(),2))
        word=b.CreateLShr(word,b.getInt64(arg.getArgNo()+1));
      auto *address=b.CreateInBoundsGEP(bytes,data,{b.getInt64(0),b.getInt64(field.offset)});
      // A path with no store must also stay in the NULL-or-fixed-link domain.
      // Ordinary scalar observations still receive varying input words.
      Value *initial=field.selfTarget ? ConstantInt::get(field.type,0) :
          b.CreateZExtOrTrunc(word,field.type);
      if(WriterAddressInputMask.getNumOccurrences() &&
          (field.pointerBits || field.relocatedPointerBits))
        initial=b.CreateAnd(b.CreateZExtOrTrunc(word,field.type),
            ConstantInt::get(field.type,WriterAddressInputMask));
      if(field.pointerLeaf) {
        // Vary aliasing among independently owned leaf slots, always supplying
        // a valid address for the source's unconditional dereference. Each
        // leaf's contents independently vary between zero and opaque bits.
        auto *choice=b.CreateURem(word,b.getInt64(leaves.size()));
        Value *leaf=leaves.front();
        for(unsigned n=1;n<leaves.size();++n)
          leaf=b.CreateSelect(b.CreateICmpEQ(choice,b.getInt64(n)),leaves[n],leaf);
        initial=b.CreatePtrToInt(leaf,field.type);
      }
      // Source range metadata constrains defined input values (notably C
      // Boolean storage). Select that test domain equally in both guests;
      // retain the original body and give it no new assumptions or guards.
      if(field.inputRange && !field.inputRange->isFullSet()) {
        if(field.selfTarget && !field.inputRange->contains(APInt(field.type->getBitWidth(),0)))return 2;
        auto size=field.inputRange->getUpper()-field.inputRange->getLower();
        initial=b.CreateAdd(b.CreateURem(initial,ConstantInt::get(field.type,size)),
            ConstantInt::get(field.type,field.inputRange->getLower()));
      }
      // These private pointer slots have an eight-byte aligned global base
      // and complete slot offsets. Avoid decomposing an address into byte
      // shifts: the stock checker rightly rejects arithmetic on capabilities.
      if(field.pointerLeaf && field.offset%8)return 2;
      b.CreateAlignedStore(initial,address,field.pointerLeaf ? Align(8) : Align(1));
      if(defaultObject)b.CreateAlignedStore(initial,b.CreateGEP(b.getInt8Ty(),
          defaultObject,b.getInt64(field.offset)),Align(1));
    }
    for(auto field:view.fields) {
      Observation observation{
        b.CreateInBoundsGEP(bytes,data,{b.getInt64(0),b.getInt64(field.offset)}),field.type,
        field.selfTarget && !field.targetArgument ? b.CreateInBoundsGEP(bytes,data,{b.getInt64(0),b.getInt64(*field.selfTarget)}) : nullptr,
        field.targetArgument,field.selfTarget.value_or(0),field.pointerBits && leafCount && !field.selfTarget,false,field.tagMask,
        field.literalPointerBits && field.selfTarget.has_value(),field.relocatedPointerBits};
      observations.push_back(observation);
      // Separate domain and value observations distinguish a relocated leaf
      // identity from equal numeric bits; no hashing or lossy boolean output.
      if(observation.pointerBits || observation.tagMask || observation.literalPointerBits || observation.relocatedPointerBits) {
        observation.pointerDomain=true;observations.push_back(observation);
      }
    }
    // Observe both objects, including the one the source did not choose.
    // A wrong selection or extra write must differ, not merely the selected
    // object's final value. Defaults here have scalar observations only.
    if(defaultObject)for(auto field:view.fields)
      observations.push_back({b.CreateGEP(b.getInt8Ty(),defaultObject,
          b.getInt64(field.offset)),field.type,nullptr,std::nullopt,0});
    // For a direct, address-only input, exercise NULL and the independently
    // owned source-sized object. Never null a source nonnull/dereferenceable
    // promise or a derived address (inbounds arithmetic has a separate domain).
    bool nullableBits=view.fields.empty() && !arg.hasNonNullAttr() &&
        !arg.getDereferenceableBytes() && (ebpfos::exchangeAddressArgument(*viewRoot->getArg(arg.getArgNo())) || (ebpfos::argumentPointerRepresentation(arg) &&
        llvm::all_of(arg.users(),[&](User *user) {
          if(isa<DbgVariableIntrinsic>(user))return true;
          auto *store=dyn_cast<StoreInst>(user);
          return store && store->getValueOperand()==&arg;
        })));
    // A read-only source object may be optional when every original transfer
    // is dominated by its non-null branch. Exercise that branch and NULL;
    // parameter promises alone are not evidence for a NULL test domain.
    DominatorTree dominators(*root);
    bool optionalSource=view.writes.empty() && !arg.hasNonNullAttr() &&
        !arg.getDereferenceableBytes() && llvm::all_of(arg.users(),[&](User *user) {
          if(isa<DbgVariableIntrinsic>(user))return true;
          if(auto *compare=dyn_cast<ICmpInst>(user))
            return compare->isEquality() && isa<ConstantPointerNull>(
                compare->getOperand(compare->getOperand(0)==&arg ? 1 : 0));
          auto *copy=dyn_cast<MemTransferInst>(user);
          return copy && copy->getSource()==&arg && copy->getDest()!=&arg &&
              isKnownNonZero(&arg,source->getDataLayout(),0,nullptr,copy,&dominators,false);
        });
    // A closed incoming read/copy graph may also have fixed address views and
    // opaque pointer-slot loads. NULL is a diagnostic input only when every
    // such operation is under the original non-null branch.
    bool optionalReadCopy=false;
    if(view.writes.empty() && !arg.hasNonNullAttr() && !arg.getDereferenceableBytes() &&
        ebpfos::incomingAddressCopyArgument(arg)) {
      SmallVector<Value *,16> pending{&arg};SmallPtrSet<Value *,32> seen;
      optionalReadCopy=true;
      while(!pending.empty() && optionalReadCopy) {
        auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
        for(User *user:value->users()) {
          if(isa<DbgVariableIntrinsic>(user))continue;
          if(auto *compare=dyn_cast<ICmpInst>(user);
              compare && value==&arg && compare->isEquality() &&
              isa<ConstantPointerNull>(compare->getOperand(compare->getOperand(0)==value ? 1 : 0)))continue;
          auto *instruction=dyn_cast<Instruction>(user);
          if(!instruction || !isKnownNonZero(&arg,source->getDataLayout(),0,nullptr,
                  instruction,&dominators,false)) {optionalReadCopy=false;break;}
          if(isa<GetElementPtrInst>(user) || isa<BitCastInst>(user))pending.push_back(instruction);
        }
      }
    }
    if(nullableBits || optionalSource || optionalReadCopy || optionalWriter) {
      auto *slot=b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,arg.getArgNo()%5);
      Value *word=b.CreateAlignedLoad(b.getInt64Ty(),slot,Align(8));
      // Optional read/copy and representation-only atomic inputs need both
      // NULL and a private object, rather than waiting for random u64 zero.
      if(optionalWriter || optionalReadCopy || (nullableBits && ebpfos::exchangeAddressArgument(*viewRoot->getArg(arg.getArgNo()))))
        word=b.CreateAnd(word,b.getInt64(1));
      if(optionalWriter || optionalReadCopy || (nullableBits && ebpfos::exchangeAddressArgument(*viewRoot->getArg(arg.getArgNo())))) {
        // Keep this test-input choice as control flow: BPF's select combine
        // otherwise masks the address, which the stock checker rejects.
        auto *slot=b.CreateAlloca(arg.getType());slot->setAlignment(Align(8));
        auto *zero=BasicBlock::Create(context,"input.null",entry);
        auto *live=BasicBlock::Create(context,"input.object",entry);
        auto *join=BasicBlock::Create(context,"input.join",entry);
        b.CreateCondBr(b.CreateICmpEQ(word,b.getInt64(0)),zero,live);
        b.SetInsertPoint(zero);b.CreateAlignedStore(ConstantPointerNull::get(cast<PointerType>(arg.getType())),slot,Align(8),true);b.CreateBr(join);
        b.SetInsertPoint(live);b.CreateAlignedStore(data,slot,Align(8),true);b.CreateBr(join);
        b.SetInsertPoint(join);args.push_back(b.CreateAlignedLoad(arg.getType(),slot,Align(8),true));
      } else args.push_back(b.CreateSelect(b.CreateICmpEQ(word,b.getInt64(0)),
          ConstantPointerNull::get(cast<PointerType>(arg.getType())),data));
    } else args.push_back(data);
  }
  if(PerCpuScalarStorage) {
    llvm::sort(references.cpuScalars,[](const auto &a,const auto &c) {
      return a.storage->getName()<c.storage->getName();
    });
    unsigned column=0;
    for(auto scalar:references.cpuScalars) {
      Value *address=scalar.storage;
      if(!Native) {
        auto *helper=ConstantExpr::getIntToPtr(b.getInt64(8),b.getPtrTy());
        auto *cpu=b.CreateCall(FunctionType::get(b.getInt32Ty(),false),helper,{});
        address=b.CreateGEP(scalar.storage->getValueType(),address,{b.getInt32(0),cpu});
        if(scalar.padded) {
          auto *array=cast<ArrayType>(scalar.storage->getValueType());
          address=b.CreateStructGEP(array->getElementType(),address,0);
        }
      }
      auto *slot=b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,column++%5);
      Value *initial=b.CreateZExtOrTrunc(b.CreateAlignedLoad(b.getInt64Ty(),slot,Align(8)),scalar.type);
      b.CreateAlignedStore(initial,address,Align(1));
      observations.push_back({address,scalar.type,nullptr,std::nullopt,0});
      ++outputs;++writes;
    }
    if((!window && outputs>5) || ObservationStart>=outputs)return 2;
  }
  if(llvm::any_of(observations,[](const Observation &o){return o.relocatedPointerBits;}))
    for(auto [argument,offset]:relocationTargets)if(!inputObjects.count(argument))return 2;
  auto *call=b.CreateCall(root,args);call->setCallingConv(root->getCallingConv());
  auto emitObservations=[&](unsigned start) {
  for(unsigned i=0;i<5;++i) {
    if(start+i>=observations.size()) {
      b.CreateAlignedStore(b.getInt64(0),b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,i),Align(8));continue;
    }
    auto [address,type,selfTarget,targetArgument,targetOffset,pointerBits,pointerDomain,tagMask,literalPointerBits,relocatedPointerBits]=observations[start+i];
    if(targetArgument)selfTarget=b.CreateInBoundsGEP(b.getInt8Ty(),args[*targetArgument],b.getInt64(targetOffset));
    Value *word=selfTarget ? b.CreateICmpEQ(b.CreateAlignedLoad(PointerType::get(context,0),address,Align(1)),selfTarget) :
        b.CreateAlignedLoad(type,address,Align(1));
    if(pointerBits) {
      Value *bits=b.CreateAlignedLoad(b.getInt64Ty(),address,Align(1));
      Value *domain=b.getInt64(0),*value=bits;
      for(unsigned n=0;n<leaves.size();++n) {
        auto *same=b.CreateICmpEQ(bits,b.CreatePtrToInt(leaves[n],b.getInt64Ty()));
        domain=b.CreateSelect(same,b.getInt64(1),domain);
        value=b.CreateSelect(same,b.getInt64(n),value);
      }
      word=pointerDomain ? domain : value;
    }
    if(targetArgument) {
      auto *bits=b.CreateAlignedLoad(PointerType::get(context,0),address,Align(1));
      // NULL and identity must be distinct when the supplied input is NULL.
      // Unexpected non-NULL bits also stay visible instead of collapsing to 0.
      word=b.CreateSelect(b.CreateIsNull(bits),b.getInt64(0),
          b.CreateSelect(b.CreateICmpEQ(bits,selfTarget),b.getInt64(1),b.getInt64(2)));
    }
    if(tagMask && targetArgument) {
      auto *bits=b.CreateAlignedLoad(b.getInt64Ty(),address,Align(8));
      auto *untagged=b.CreateAnd(bits,b.getInt64(~tagMask));
      auto *same=b.CreateICmpEQ(untagged,b.CreatePtrToInt(selfTarget,b.getInt64Ty()));
      auto *domain=b.CreateSelect(b.CreateICmpEQ(untagged,b.getInt64(0)),b.getInt64(0),
          b.CreateSelect(same,b.getInt64(1),b.getInt64(2)));
      auto *known=b.CreateICmpNE(domain,b.getInt64(2));
      // A foreign word is reported in full, never folded to an identity bit.
      word=pointerDomain ? domain : b.CreateSelect(known,b.CreateAnd(bits,b.getInt64(tagMask)),bits);
    }
    if(literalPointerBits) {
      auto *bits=b.CreateAlignedLoad(b.getInt64Ty(),address,Align(8));
      auto *same=b.CreateICmpEQ(bits,b.CreatePtrToInt(selfTarget,b.getInt64Ty()));
      auto *domain=b.CreateSelect(b.CreateICmpEQ(bits,b.getInt64(0)),b.getInt64(0),
          b.CreateSelect(same,b.getInt64(1),b.getInt64(2)));
      word=pointerDomain ? domain : b.CreateSelect(same,b.getInt64(0),bits);
    }
    if(relocatedPointerBits) {
      Value *bits=b.CreateAlignedLoad(b.getInt64Ty(),address,Align(8));
      Value *domain=b.getInt64(0),*residual=bits;
      for(auto [argument,offset]:relocationTargets) {
        auto *base=inputObjects.lookup(argument);
        auto *target=b.CreateInBoundsGEP(b.getInt8Ty(),base,b.getInt64(offset));
        auto *same=b.CreateICmpEQ(bits,b.CreatePtrToInt(target,b.getInt64Ty()));
        domain=b.CreateSelect(same,b.getInt64(argument+1),domain);
        residual=b.CreateSelect(same,b.getInt64(offset),residual);
      }
      word=pointerDomain ? domain : residual;
    }
    b.CreateAlignedStore(b.CreateZExtOrTrunc(word,b.getInt64Ty()),b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,i),Align(8));
  }
  };
  if(ObservationSelector) {
    // One generic driver exposes every original view without dozens of guest
    // boots. Each request selects a five-field window; values are returned
    // directly, never summarized by a hash or an equality-of-whole-output bit.
    unsigned windows=(observations.size()+4)/5;
    auto *choice=b.CreateURem(b.CreateAlignedLoad(b.getInt64Ty(),
        b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,0),Align(8)),b.getInt64(windows));
    auto *done=BasicBlock::Create(context,"observed",entry);
    auto *select=b.CreateSwitch(choice,done,windows);
    for(unsigned index=0;index<windows;++index) {
      auto *block=BasicBlock::Create(context,"window",entry);
      select->addCase(b.getInt64(index),block);b.SetInsertPoint(block);
      emitObservations(index*5);b.CreateBr(done);
    }
    b.SetInsertPoint(done);
  } else emitObservations(ObservationStart);
  auto *result=resultType->isVoidTy() ? b.getInt64(0) : b.CreateZExtOrTrunc(call,b.getInt64Ty());
  b.CreateAlignedStore(result,b.CreateConstInBoundsGEP2_32(request,entry->getArg(0),0,5),Align(8));
  b.CreateRet(b.getInt32(0));
  DIBuilder debug(*unit,true);auto *file=debug.createFile("scalar-writer-differential-driver",".");
  auto *cu=debug.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM writer differential test",true,"",0);
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({debug.createBasicType("int",32,dwarf::DW_ATE_signed),debug.createPointerType(nullptr,64)}));
  auto *scope=debug.createFunction(file,entry->getName(),entry->getName(),file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  scope->replaceUnit(cu);entry->setSubprogram(scope);
  debug.createParameterVariable(scope,"ctx",1,file,1,cast<DIType>(signature->getTypeArray()[1]),true);
  for(Instruction &i:instructions(entry))i.setDebugLoc(DILocation::get(context,1,0,scope));debug.finalize();
  if(!Native) {
    auto *license=new GlobalVariable(*unit,ArrayType::get(b.getInt8Ty(),4),true,GlobalValue::ExternalLinkage,ConstantDataArray::getString(context,"GPL"),"__u_license");license->setSection("license");
  }
  if(verifyModule(*unit,&errs()))return 1;
  std::error_code ec;raw_fd_ostream out(Out,ec);if(ec)return 1;
  WriteBitcodeToFile(*unit,out);
  errs()<<"WRITER_OBSERVATIONS fields="<<outputs<<" start="<<ObservationStart
        <<" observed="<<std::min(5u,outputs-ObservationStart)
        <<" windows="<<(ObservationSelector ? (outputs+4)/5 : 1)
        <<" return_bits="<<(resultType->isVoidTy() ? 0 : resultType->getIntegerBitWidth())<<'\n';
}
