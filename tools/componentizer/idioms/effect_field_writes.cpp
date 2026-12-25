// SPDX-License-Identifier: GPL-2.0-only
// Whole-image source write declarations. No instruction or BTF is rewritten.
#include "../btf_image.h"
#include "percpu_symbol_types.h"
#include "percpu_selection.h"
#include "percpu_instance_expression.h"
#include "percpu_store_footprint.h"
#include "percpu_pointer_type.h"
#include "locked_bits_footprint.h"
#include "atomic_memory_footprint.h"
#include "scalar_write_region.h"
#include "scalar_store_authority_widths.h"
#include "checked_address_identity.h"
#include "bulk_write_region.h"
#include "bitfield_writes.h"
#include "pointer_field_postconditions.h"
#include "image_field_construction.h"
#include "generated_field_hints.h"
#include "source_memory_effects.h"
#include "source_integer_bounds.h"
#include "source_stored_integer_bounds.h"
#include "source_pointer_words.h"
#include "image_integer_bounds.h"
#include "written_object_fields.h"
#include "union_representation_writes.h"
#include "image_nonnull_arguments.h"
#include "image_nonnull_assembly.h"
#include "image_global_pointer_cells.h"
#include "container_argument_contracts.h"
#include "source_argument_storage.h"
#include "source_access_storage.h"
#include "embedded_writer_fields.h"
#include "native_returned_storage.h"
#include "../plan/asm_lifter.h"
#include "../plan/mc_locked_bit_update.h"
#include "../plan/mc_bit_update.h"
#include "../plan/mc_narrow_locked_bits.h"
#include "../native_set/global_storage_views.h"
#include "../native_set/encoded_storage_values.h"
#include "../native_set/read_globals.h"
#include "../native_set/static_data_identity.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/Program.h"
#include "llvm/Support/ThreadPool.h"
#include "llvm/ADT/ScopeExit.h"
#include <atomic>
#include <chrono>
#include <map>
#include <mutex>
#include <set>
#include <tuple>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::init("")), Image("btf", cl::Required),
    Table("table", cl::init("")), Report("report", cl::init(""));
static cl::opt<std::string> NativeManifest("native-source-manifest", cl::init(""),
    cl::desc("analyze the frontend inputs recorded by the existing Native build"));
static cl::opt<std::string> BatchOutput("batch-output", cl::init(""));
static cl::opt<unsigned> BatchJobs("jobs", cl::init(0));
static cl::opt<std::string> PointerTable("pointer-table", cl::init("")),
    Nullability("nullability", cl::init("")), LoadTable("load-table", cl::init(""));
static cl::opt<std::string> Postconditions("postconditions", cl::init(""));
static cl::opt<std::string> FieldHints("field-hints", cl::init(""),
    cl::desc("generated field obligations; never unchecked read capabilities"));
static cl::opt<std::string> WriterBounds("writer-bounds", cl::init(""),
    cl::desc("per-write bound evidence; unresolved image and phase effects remain explicit"));
static cl::opt<std::string> WriterEffects("writer-effects", cl::init(""),
    cl::desc("bulk write and lifetime effects; never unchecked read capabilities"));
static cl::opt<std::string> ArgumentBounds("argument-bounds", cl::init(""),
    cl::desc("whole-source integer call/return evidence; never unchecked contracts"));
static cl::opt<std::string> ConstructionCalls("construction-calls", cl::init(""));
static cl::opt<std::string> ReturnLayouts("return-layouts", cl::init(""),
    cl::desc("diagnose source return layouts and their immediate fields; grants no capability"));
static cl::opt<std::string> WriteTypes("write-types", cl::init(""),
    cl::desc("source-written type inventory for option F; grants no field permission"));
static cl::opt<bool> CompleteImage("complete-image", cl::init(false),
    cl::desc("close argument caller graphs only within this complete source image"));

struct Leaf { std::string name, reason; unsigned id=0; };
// Source memory MOVs precede instruction lowering in the whole-image write table.
// Decode their actual memory destination, then use the ordinary source/BTF
// binding and leaf checks below. The instruction and its CPU selection stay
// unchanged; pointer values still need their independent store checks.
static bool sourceCpuTemplate(Value *address,Function &function,const ebpfos::BTF &image);
static std::optional<asm_lifter::MemoryMoveFootprint> sourceMemoryStore(
    Instruction &instruction,const ebpfos::BTF &image) {
  auto *call=dyn_cast<CallBase>(&instruction);
  auto *assembly=call ? dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
  asm_lifter::MemoryMoveFootprint result{};
  if (!assembly || !asm_lifter::liftMemoryMove(call,assembly,nullptr,&result) )
    return std::nullopt;
  if (result.gs) {
    // GS selects a CPU instance; the memory constraint is its template
    // address, not an ordinary object pointer. A formal/loaded pointer's
    // record type alone cannot identify the selected destination. Keep that
    // writer unresolved until its CPU producer/instance contract is checked.
    if (!sourceCpuTemplate(result.memory,*call->getFunction(),image))return std::nullopt;
    // Layout, offsets, source indices and stored values are still checked by
    // the existing binding/writer passes; a section declaration grants none.
  }
  return result;
}
static std::optional<asm_lifter::LockedBitWriteFootprint> sourceLockedBitStore(Instruction &instruction) {
  auto *call=dyn_cast<CallInst>(&instruction);
  auto *assembly=call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
  asm_lifter::LockedBitWriteFootprint result{};
  if(!assembly || !asm_lifter::liftLockedMemoryBitUpdate(call,assembly,&result))return {};
  return result;
}
static std::optional<asm_lifter::AtomicWriteFootprint> sourceAtomicStore(Instruction &instruction,
    const ebpfos::BTF &image,std::shared_ptr<GetElementPtrInst> &address) {
  auto *call=dyn_cast<CallInst>(&instruction);
  auto *assembly=call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
  asm_lifter::AtomicWriteFootprint result{};
  if(!assembly)return {};
  if(asm_lifter::liftCmpxchg(call,assembly,nullptr,nullptr,&result) ||
      asm_lifter::liftXadd(call,assembly,nullptr,nullptr,&result) ||
      asm_lifter::liftMemoryRmw(call,assembly,nullptr,nullptr,&result)) {
    if(result.gs && !sourceCpuTemplate(result.memory,*call->getFunction(),image))return {};
    return result;
  }
  asm_lifter::IntegerWord word;
  if(!asm_lifter::liftNarrowLockedBits(call,assembly,&word))return {};
  address.reset(GetElementPtrInst::Create(Type::getInt8Ty(call->getContext()),
      word.base,ConstantInt::get(Type::getInt64Ty(call->getContext()),word.offset)));
  return asm_lifter::AtomicWriteFootprint{address.get(),4,true};
}
// A declaration names one scalar member and precisely the source access span.
// Partial scalar accesses stay subject to the upstream BTF walker/alignment
// checks. Unions, bitfields, padding and pointer representations grant nothing.
static Leaf scalarLeaf(const ebpfos::BTF &image, unsigned id, uint64_t offset,
                       unsigned bytes, std::set<unsigned> &active, bool pointer=false) {
  id=image.strip(id);
  const auto *type=image.type(id);
  int64_t size=type?btf__resolve_size(image.data,id):-1;
  if (!type || size<=0 || offset>=uint64_t(size) || bytes>uint64_t(size)-offset)
    return {"","outside_type"};
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))
    return pointer?Leaf{"","non_pointer_field"}:Leaf{"","",id};
  if (btf_is_ptr(type)) return pointer?Leaf{"","",id}:Leaf{"","pointer_field"};
  if (btf_is_union(type)) return {"","union"};
  if (!active.insert(id).second) return {"","recursive_layout"};
  Leaf result{"","non_scalar_type"};
  if (btf_is_array(type)) {
    const auto *array=btf_array(type);
    int64_t width=btf__resolve_size(image.data,array->type);
    if (width>0 && offset/width<array->nelems && bytes<=uint64_t(width)-offset%width) {
      result=scalarLeaf(image,array->type,offset%width,bytes,active,pointer);
      if (result.reason.empty()) result.name="["+std::to_string(offset/width)+"]"+result.name;
    } else result.reason="crosses_element";
  } else if (btf_is_struct(type)) {
    result.reason="padding_or_crosses_member";
    for (unsigned i=0;i<btf_vlen(type);++i) {
      const auto &member=btf_members(type)[i];
      uint64_t bits=btf_member_bit_offset(type,i), start=bits/8;
      int64_t width=btf__resolve_size(image.data,member.type);
      if (width<=0 || offset<start || offset-start>=uint64_t(width)) continue;
      if (btf_member_bitfield_size(type,i) || bits%8) { result.reason="bitfield"; break; }
      if (bytes>uint64_t(width)-(offset-start)) break;
      result=scalarLeaf(image,member.type,offset-start,bytes,active,pointer);
      if (result.reason.empty()) {
        std::string name=btf__name_by_offset(image.data,member.name_off);
        result.name=name+(name.empty() || result.name.empty() || result.name.front()=='['?"":".")+result.name;
      }
      break;
    }
  }
  active.erase(id);
  return result;
}
static bool scalarIR(Type *type,const ebpfos::BTF &image,unsigned id) {
  if (!id) return type->isVoidTy();
  const auto *source=image.type(image.strip(id));
  if (!source) return false;
  if (btf_is_ptr(source)) return type->isPointerTy() && type->getPointerAddressSpace()==0;
  if (btf_is_int(source) || btf_is_enum(source) || btf_is_enum64(source))
    return type->isIntegerTy(source->size*8) ||
        (btf_is_int(source) && (btf_int_encoding(source)&BTF_INT_BOOL) && type->isIntegerTy(1));
  return false;
}
// Globals carry an LLVM allocation layout, so check it against the BTF VAR.
// An opaque union may remain present, but scalarLeaf grants no union access.
static bool storageLayout(Type *value,unsigned id,const ebpfos::BTF &image,const DataLayout &layout) {
  id=image.strip(id);
  auto *type=image.type(id);
  if (!type || !value->isSized() || layout.getTypeAllocSize(value).isScalable() ||
      btf__resolve_size(image.data,id)!=int64_t(layout.getTypeAllocSize(value).getFixedValue())) return false;
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type) || btf_is_ptr(type))
    return scalarIR(value,image,id);
  if (btf_is_union(type)) return value->isStructTy() || value->isArrayTy();
  if (btf_is_array(type)) {
    auto *array=dyn_cast<ArrayType>(value);
    return array && array->getNumElements()==btf_array(type)->nelems &&
        storageLayout(array->getElementType(),btf_array(type)->type,image,layout);
  }
  auto *record=dyn_cast<StructType>(value);
  if (!btf_is_struct(type) || !record || record->getNumElements()!=btf_vlen(type)) return false;
  auto *offsets=layout.getStructLayout(record);
  for (unsigned i=0;i<btf_vlen(type);++i)
    if (btf_member_bitfield_size(type,i) || btf_member_bit_offset(type,i)!=offsets->getElementOffsetInBits(i) ||
        !storageLayout(record->getElementType(i),btf_members(type)[i].type,image,layout)) return false;
  return true;
}
static const btf_type *prototype(Function &function,const ebpfos::BTF &image) {
  // Register packing can retain the native arity while moving its pointer
  // inputs. Write coordinates belong to the revised physical source formals.
  auto ids=image.find(BTF_KIND_FUNC,function.getName());
  if (ids.size()!=1 || function.isVarArg()) return nullptr;
  const auto *signature=image.type(image.type(ids.front())->type);
  if (!signature || !btf_is_func_proto(signature) || btf_vlen(signature)!=function.arg_size() ||
      !scalarIR(function.getReturnType(),image,signature->type)) return nullptr;
  for (Argument &argument:function.args())
    if (!scalarIR(argument.getType(),image,btf_params(signature)[argument.getArgNo()].type)) return nullptr;
  return signature;
}
struct Binding {
  unsigned root=0;
  // A native VAR pointer can retain its declared typedef ID. Layout analysis
  // strips aliases, but pre-load write authority must name that exact pointer
  // type; equal layout alone cannot authorize another allocation/type.
  unsigned storageRoot=0;
  unsigned loadRoot() const { return storageRoot ? storageRoot : root; }
  int argument=-1;
  int64_t offset=0;
  bool unresolvedStorage=false;
  std::string origin="unknown",reason="unknown_pointer";
};
// One matching-image view for this analysis invocation, sharing the native
// BTF and the compiler's physical storage matcher (including real padding).
static ebpfos::ImageTypes *StorageTypes;
static DenseMap<GlobalVariable *,ebpfos::Address> OriginalStorageRoots;
static std::unique_ptr<ebpfos::SourceAccessStorage> SourceAccesses;

// Identify a fixed stack object's actual source declaration, not the type
// spelling of an optimized GEP. This is inventory only: construction and
// publication remain unresolved, and the compiler authority table is unchanged.
static std::optional<Binding> sourceStackWriter(Value *destination,unsigned bytes,
                                               const ebpfos::BTF &image) {
  if(!StorageTypes || !bytes || destination->getType()->getPointerAddressSpace())return {};
  const auto &layout=StorageTypes->layout;
  int64_t offset=0;
  auto *allocation=dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(destination,offset,layout));
  auto *count=allocation ? dyn_cast<ConstantInt>(allocation->getArraySize()):nullptr;
  if(!allocation || !count || !count->isOne() || offset<0 ||
      !allocation->getAllocatedType()->isSized())return {};
  auto extent=layout.getTypeAllocSize(allocation->getAllocatedType());
  if(extent.isScalable() || extent.getFixedValue()>UINT64_MAX/8 || uint64_t(offset)>extent.getFixedValue() ||
      bytes>extent.getFixedValue()-uint64_t(offset))return {};
  DIType *source=nullptr;
  for(auto *declaration:findDbgDeclares(allocation)) {
    if(declaration->getFunction()!=allocation->getFunction() ||
        declaration->getExpression()->getNumElements())return {};
    auto *type=declaration->getVariable()->getType();
    if(!type)return {};
    if(source && source!=type)return {};
    source=type;
  }
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(source)) {
    unsigned tag=alias->getTag();
    if((tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type) ||
        !alias->getAnnotations().empty())return {};
    source=alias->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(source);
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
      record->getName().empty() || !record->getAnnotations().empty() ||
      record->getSizeInBits()!=extent.getFixedValue()*8 ||
      (record->getScope() && !isa<DIFile>(record->getScope())))return {};
  unsigned root=0;
  for(unsigned id:image.find(BTF_KIND_STRUCT,record->getName())) {
    if(StorageTypes->declarationTags.count(id) ||
        !storageLayout(allocation->getAllocatedType(),id,image,layout) ||
        !ebpfos::objectParameterLayout(*StorageTypes,id,record))continue;
    if(root)return {};
    root=id;
  }
  if(!root)return {};
  Binding result;result.root=root;result.offset=offset;
  result.origin="source_stack_layout";result.reason="";
  return result;
}
// A constructor may allocate untyped bytes but return one exact object through
// its original record-pointer prototype. Recover that declared storage layout
// for its writes. This is not an allocation, alias, bounds, lifetime or non-null
// proof: every write through this root remains an unresolved nullability writer.
// Direct call results can supply distinct returned object roots. NULL and
// integer-address alternatives supply no object identity; neither merging
// return edges nor sharing a nominal type closes alias/allocation/phase facts.
static DenseMap<Function *,std::pair<SmallVector<Value *,4>,unsigned>> ReturnedStorageRoots;
static unsigned returnedStorageType(CallBase &call,Function &function,
                                    const btf_type *signature,const ebpfos::BTF &image) {
  auto found=ReturnedStorageRoots.find(&function);
  if (found==ReturnedStorageRoots.end()) {
    std::pair<SmallVector<Value *,4>,unsigned> result{{},0};
    auto analyze=[&]() -> std::pair<SmallVector<Value *,4>,unsigned> {
      auto *description=function.getSubprogram();
      auto *source=description ? description->getType():nullptr;
      if (!StorageTypes || !source || !source->getTypeArray().size() ||
          !function.getReturnType()->isPointerTy() ||
          function.getReturnType()->getPointerAddressSpace())return result;
      auto *returnType=dyn_cast_or_null<DIType>(source->getTypeArray()[0]);
      unsigned record=0;
      std::set<std::pair<unsigned,DIType *>> seen;
      bool nativeDescription=signature && returnType &&
          StorageTypes->describes(signature->type,returnType,seen,true,true);
      if (!nativeDescription) {
        // Optimized private functions may lose their native FUNC signature.
        // Their complete source return still names the destination layout;
        // the return-root walk below keeps the actual call identities.
        // Embedded pointer targets need their nominal type here, not unused
        // pointee layouts; subsequent accesses check those layouts separately.
        record=ebpfos::sourceReturnStorage(function,*StorageTypes,true);
        if (signature) {
          auto *native=image.type(image.strip(signature->type));
          if (!native || !btf_is_ptr(native) || image.strip(native->type)!=record)return result;
        }
      } else {
        auto *native=image.type(image.strip(signature->type));
        record=native && btf_is_ptr(native) ? image.strip(native->type):0;
        if (!record || !btf_is_struct(image.type(record)) ||
            StorageTypes->declarationTags.count(record))return result;
        // Require a complete original declaration of the returned record, not
        // merely a forward declaration or a same-sized LLVM record.
        while (auto *qualifier=dyn_cast_or_null<DIDerivedType>(returnType)) {
          unsigned tag=qualifier->getTag();
          if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
              tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
          returnType=qualifier->getBaseType();
        }
        auto *pointer=dyn_cast_or_null<DIDerivedType>(returnType);
        if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
            StorageTypes->debugStorageRecord(pointer->getBaseType())!=record)return result;
      }
      if (!record)return result;
      SmallPtrSet<Value *,32> visited;
      SmallVector<Value *,16> pending;
      unsigned returns=0;
      for (BasicBlock &block:function)if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) {
        ++returns;pending.push_back(ret->getReturnValue());
      }
      SmallVector<Value *,4> roots;
      for (unsigned n=0;n<pending.size();++n) {
        Value *value=pending[n];
        if (!value || !value->getType()->isPointerTy() ||
            value->getType()->getPointerAddressSpace())return result;
        if (!visited.insert(value).second)continue;
        if (isa<ConstantPointerNull>(value))continue;
        if (auto *phi=dyn_cast<PHINode>(value)) {
          pending.append(phi->incoming_values().begin(),phi->incoming_values().end());continue;
        }
        if (auto *select=dyn_cast<SelectInst>(value)) {
          pending.push_back(select->getTrueValue());pending.push_back(select->getFalseValue());continue;
        }
        // Source constructors can return address bits on a failure path
        // (e.g. an inlined error-pointer conversion). These bits are not an
        // allocation root. This is layout evidence only: unresolvedStorage
        // below still prevents closing the writer/phase graph or a read.
        if(auto *conversion=dyn_cast<Operator>(value);
            conversion && conversion->getOpcode()==Instruction::IntToPtr)continue;
        auto *producer=dyn_cast<CallInst>(value);
        if (!producer || producer->getFunction()!=&function ||
            !producer->getCalledFunction() || producer->getCalledFunction()->isIntrinsic())return result;
        roots.push_back(producer);
      }
      return returns && !roots.empty() ? std::make_pair(std::move(roots),record):result;
    };
    found=ReturnedStorageRoots.insert({&function,analyze()}).first;
  }
  return llvm::is_contained(found->second.first,&call) ? found->second.second:0;
}
// Optimization can remove a pointer cell's native VAR while retaining its
// complete debug declaration. Identify its storage type from that declaration,
// including the pointee's fields and tags; an initializer is not a pointee
// contract. Forward, conflicting or same-sized different records refuse.
static unsigned debugPointerCell(GlobalVariable &global) {
  if (!StorageTypes || !global.getValueType()->isPointerTy() ||
      global.getValueType()->getPointerAddressSpace())return 0;
  SmallVector<DIGlobalVariableExpression *,2> descriptions;
  ebpfos::sourceGlobalDebug(global,descriptions);
  unsigned result=0;
  if (descriptions.empty())return 0;
  for (auto *expression:descriptions) {
    if (expression->getExpression()->getNumElements())return 0;
    auto *source=expression->getVariable()->getType();
    while (auto *qualifier=dyn_cast_or_null<DIDerivedType>(source)) {
      unsigned tag=qualifier->getTag();
      if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      source=qualifier->getBaseType();
    }
    auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
    if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type)return 0;
    unsigned record=StorageTypes->debugStorageRecord(pointer->getBaseType());
    if (!record)return 0;
    unsigned candidate=0;
    for (unsigned id:StorageTypes->recordPointers[record]) {
      std::set<std::pair<unsigned,DIType *>> seen;
      if (!StorageTypes->describes(id,source,seen,true,true))continue;
      if (candidate) {
        std::set<std::pair<unsigned,unsigned>> same;
        if (!StorageTypes->sameStorage(candidate,id,same))return 0;
      }
      candidate=id;
    }
    if (!candidate)return 0;
    if (result) {
      std::set<std::pair<unsigned,unsigned>> same;
      if (!StorageTypes->sameStorage(result,candidate,same))return 0;
    }
    result=candidate;
  }
  return result;
}
// Native optimization can remove a VAR without removing the source object.
// The shared matcher requires its complete debug declaration (including
// pointees/tags) and physical layout. This identifies storage only: no
// authority is inferred from an unverified pointer metadata attachment.
static unsigned originalGlobalType(GlobalVariable &global,const ebpfos::BTF &image,
                                   const DataLayout &layout,bool retained=false) {
  if ((!global.hasInitializer() &&
       !(retained && ebpfos::cpuSelectionInitializer(global))) || global.isThreadLocal() ||
      global.isExternallyInitialized() || global.getAddressSpace())return 0;
  auto ids=image.find(BTF_KIND_VAR,global.getName());
  if (ids.size()==1)
    return StorageTypes && x86_effects::matchesStorage(*StorageTypes,global.getValueType(),image.type(ids.front())->type) ?
        image.strip(image.type(ids.front())->type):0;
  // An ambiguous existing VAR is not a missing VAR.
  if (!ids.empty())return 0;
  auto found=OriginalStorageRoots.find(&global);
  return found==OriginalStorageRoots.end()?debugPointerCell(global):image.strip(found->second.object);
}
// Follow source pointer cells, not erased integer addresses or an assumed
// allocation. This selects only a layout; it adds no pointer trust/lifetime.
static unsigned originalCpuType(GlobalVariable &global,const ebpfos::BTF &image) {
  if (global.isConstant() || global.isThreadLocal() || global.getAddressSpace())return 0;
  if (global.getName()=="__percpu_area" && !global.hasInitializer() &&
      global.getSection()==".ksyms" && global.getMetadata("ebpfos.percpu.area.root")) {
    auto area=ebpfos::cpuAreaView(image);
    if (area)return area->type;
    return 0;
  }
  auto ids=image.find(BTF_KIND_VAR,global.getName());
  if (ids.size()!=1 || !StorageTypes || StorageTypes->declarationTags.count(ids[0]) ||
      !x86_effects::matchesStorage(*StorageTypes,global.getValueType(),image.type(ids[0])->type))return 0;
  for (auto id:image.find(BTF_KIND_DATASEC,".data..percpu")) {
    auto *section=image.type(id);
    for (unsigned n=0;n<btf_vlen(section);++n)
      if (btf_var_secinfos(section)[n].type==ids[0])return image.strip(image.type(ids[0])->type);
  }
  return 0;
}
// bindCpuSymbols recomputes this attachment from the actual source layout and
// matching native VAR. Source templates use their member coordinates; after
// lowering the verifier sees the original whole per-CPU area and its offset.
static std::optional<std::pair<unsigned,unsigned>> originalCpuArea(GlobalVariable &global,
    const ebpfos::BTF &image) {
  auto area=ebpfos::cpuAreaView(image);
  auto *symbol=global.getMetadata("ebpfos.percpu.symbol");
  if (!area || !symbol || symbol->getNumOperands()!=2)return std::nullopt;
  auto *type=mdconst::dyn_extract<ConstantInt>(symbol->getOperand(1));
  if (!type)return std::nullopt;
  auto offset=ebpfos::cpuAreaOffset(image,*area,global.getName(),type->getZExtValue());
  if (!offset)return std::nullopt;
  return std::pair{area->type,*offset};
}
// KOperations describe r0 with the native FUNC return type. A lossless LLVM
// integer spelling of that register does not erase its source object layout.
// This identifies a write destination only: the proof and verifier still
// establish the actual pointer, address space, bounds and modeled lifetime.
static unsigned instructionPointerType(Value *value,const ebpfos::BTF &image,
                                       const DataLayout &layout) {
  auto *instruction=dyn_cast<Instruction>(value);
  if (!instruction || !value->getType()->isIntegerTy(layout.getPointerSizeInBits(0)))return 0;
  unsigned id=ebpfos::koperationFunction(*instruction);
  auto *sourceCall=dyn_cast<CallInst>(instruction);
  bool sourceRead=false;
  if (!id && sourceCall) {
    auto *assembly=dyn_cast<InlineAsm>(sourceCall->getCalledOperand());
    auto read=assembly ? asm_lifter::cpuMemoryRead(sourceCall,assembly):std::nullopt;
    auto field=read && read->bits==64 ?
        x86_effects::cpuFieldAddress(read->memory,8,layout):std::nullopt;
    if (field && field->indices.empty() && field->constant.isZero()) {
      auto *record=field->global->getMetadata("ebpfos.percpu.pointer-producer");
      auto *number=record && record->getNumOperands()==1 ?
          mdconst::dyn_extract<ConstantInt>(record->getOperand(0)):nullptr;
      if (number && number->getType()->isIntegerTy(32)) {
        id=number->getZExtValue();sourceRead=true;
      }
    }
  }
  auto *native=image.type(id);
  auto *signature=native && btf_is_func(native) ? image.type(native->type):nullptr;
  auto *call=dyn_cast<CallInst>(instruction);
  if (auto *extract=dyn_cast<ExtractValueInst>(instruction))
    call=dyn_cast<CallInst>(extract->getAggregateOperand());
  if (!signature || !btf_is_func_proto(signature) || !call ||
      (sourceRead ? btf_vlen(signature)!=0 : call->arg_size()!=btf_vlen(signature)))return 0;
  for (unsigned i=0;!sourceRead && i<call->arg_size();++i)
    if (!scalarIR(call->getArgOperand(i)->getType(),image,btf_params(signature)[i].type))return 0;
  auto *result=signature && btf_is_func_proto(signature) ?
      image.type(image.strip(signature->type,false)):nullptr;
  return result && btf_is_ptr(result) ? image.strip(result->type):0;
}
static Binding pointerBinding(Value *pointer,Function &function,const btf_type *signature,
    const ebpfos::BTF &image,SmallPtrSetImpl<Value *> &active) {
  Binding result;
  if (pointer->getType()->getPointerAddressSpace()!=0) { result.reason="address_space";return result; }
  if (!active.insert(pointer).second) { result.reason="pointer_cycle";return result; }
  const auto &layout=function.getParent()->getDataLayout();
  Value *base=GetPointerBaseWithConstantOffset(pointer,result.offset,layout);
  if (result.offset>=0)if (Value *input=ebpfos::addressDependencyInput(base)) {
    auto original=pointerBinding(input,function,signature,image,active);
    // Carry only the source's existing destination and exact displacement.
    // Unknown roots remain unknown; all-writer/lifetime uncertainty survives.
    if (__builtin_add_overflow(original.offset,result.offset,&original.offset) ||
        original.offset<0) {
      original.root=0;original.reason="checked_address_offset_overflow";
    }
    active.erase(pointer);return original;
  }
  if(auto *formal=dyn_cast<Argument>(base);formal && formal->getParent()==&function)
    if(auto view=ebpfos::containerArgument(*formal)) {
      result.origin="argument";result.argument=formal->getArgNo();
      // Preparation records the source's physical member address within its
      // enclosing object. Keep that coordinate system in the write set too;
      // the native member-only prototype cannot describe these accesses.
      // This supplies no pointer/trust/lifetime or non-null writer fact.
      auto source=ebpfos::sourceEnclosingWriterView(*formal,ebpfos::containerArgumentSource(*formal));
      if(!source || source->memberOffset!=view->offset)
        result.reason="changed_container_source";
      else if(!StorageTypes || !(result.root=ebpfos::containerObject(*StorageTypes,*view)))
        result.reason="unmatched_container_object";
      else if(!ebpfos::objectParameterLayout(*StorageTypes,result.root,source->record)) {
        result.root=0;result.reason="changed_container_source";
      }
      else if(result.offset>INT64_MAX-int64_t(view->offset)) {
        result.root=0;result.reason="container_offset_overflow";
      } else {
        result.offset+=int64_t(view->offset);
        result.reason=result.offset<0?"negative_offset":"";
      }
      active.erase(pointer);return result;
    }
  if (result.offset<0) result.reason="negative_offset";
  else if (auto *formal=dyn_cast<Argument>(base)) {
    result.origin="argument";result.argument=formal->getArgNo();
    if (signature && formal->getParent()==&function) {
      auto *type=image.type(image.strip(btf_params(signature)[result.argument].type));
      if (type && btf_is_ptr(type)) result.root=image.strip(type->type);
    }
    if (!signature && StorageTypes && formal->getParent()==&function)
      // Register packing and linked definitions can erase another formal,
      // so the native FUNC no longer supplies a complete physical signature.
      // Recover only this writer's complete source storage layout; parameter
      // tags grant no pointer, lifetime, non-nullness or stored-value fact.
      if (unsigned root=ebpfos::sourceArgumentStorage(*formal,*StorageTypes,true)) {
        result.root=root;result.origin="source_argument_layout";
        // The declared layout names writes only. Preserve unknown writer
        // lifetime/nullability in the pointer-field inference table.
        result.unresolvedStorage=true;
      }
    result.reason=result.root?"":"missing_or_changed_prototype";
  } else if (auto *global=dyn_cast<GlobalVariable>(base)) {
    result.origin="global";
    if ((global->getSection()==".ksyms" || global->getSection().starts_with(".data..percpu")) &&
        global->getMetadata("ebpfos.percpu.symbol")) {
      if (auto area=originalCpuArea(*global,image)) {
        result.root=area->first;
        if (__builtin_add_overflow(result.offset,int64_t(area->second),&result.offset))result.root=0;
      } else result.root=originalCpuType(*global,image);
      result.origin="percpu_object";
      result.reason=result.root?"":"missing_or_changed_percpu_symbol";
      active.erase(pointer);return result;
    }
    if (!global->isConstant())result.root=originalGlobalType(*global,image,layout);
    result.reason=result.root?"":"missing_or_external_global";
  } else if (auto *call=dyn_cast<CallBase>(base)) {
    if(StorageTypes)if(auto root=ebpfos::nativeReturnedStorage(*call,*StorageTypes)) {
      result.root=root;result.origin="typed_native_return_layout";result.reason="";
      result.unresolvedStorage=true;
    }
    // Stock current/explicit-CPU helpers select an original BTF symbol. Fields use
    // the same source write-set declarations as other typed objects. This
    // supplies destination identity only; L1 checks the actual pointer,
    // stored value, bounds, lifetime and current-function authority.
    auto *callee=dyn_cast<ConstantExpr>(call->getCalledOperand());
    auto *number=callee && callee->getOpcode()==Instruction::IntToPtr ?
        dyn_cast<ConstantInt>(callee->getOperand(0)):nullptr;
    bool selected=number && number->getType()->isIntegerTy(64) &&
        ((number->getZExtValue()==154 && call->arg_size()==1) ||
         (number->getZExtValue()==153 && call->arg_size()==2 &&
          call->getArgOperand(1)->getType()->isIntegerTy(32)));
    auto *global=selected ? dyn_cast<GlobalVariable>(call->getArgOperand(0)):nullptr;
    if (selected && isa<CallInst>(call) && !call->hasOperandBundles() &&
        call->getCallingConv()==CallingConv::C && call->getType()->isPointerTy() &&
        !call->getType()->getPointerAddressSpace() && global &&
        !global->isConstant() && !global->isThreadLocal() &&
        !global->getAddressSpace()) {
      if (auto area=originalCpuArea(*global,image)) {
        result.root=area->first;
        if (__builtin_add_overflow(result.offset,int64_t(area->second),&result.offset))result.root=0;
        result.origin="percpu_object";result.reason=result.root?"":"percpu_offset_overflow";
      } else if (auto root=originalCpuType(*global,image)) {
        result.root=root;
        result.origin="percpu_object";result.reason="";
      }
    }
    if (!result.root)if (auto root=returnedStorageType(*call,function,signature,image)) {
      result.root=root;result.origin="returned_object_layout";result.reason="";
      result.unresolvedStorage=true;
    }
  } else if (auto *cast=dyn_cast<Operator>(base);
             cast && cast->getOpcode()==Instruction::IntToPtr &&
             !layout.isNonIntegralAddressSpace(0)) {
    result.root=instructionPointerType(cast->getOperand(0),image,layout);
    result.origin="instruction_result";
    result.reason=result.root?"":"unproved_instruction_pointer";
  } else if (auto *load=dyn_cast<LoadInst>(base)) {
    if (!load->getType()->isPointerTy()) result.reason="erased_pointer";
    else {
      auto cell=pointerBinding(load->getPointerOperand(),function,signature,image,active);
      result.origin=cell.origin=="global"?"global_indirect":cell.origin=="argument"?"argument_indirect":cell.origin;
      result.argument=cell.argument;
      result.reason=cell.reason;
      result.unresolvedStorage=cell.unresolvedStorage;
      if (cell.root) {
        std::set<unsigned> path;
        auto leaf=scalarLeaf(image,cell.root,cell.offset,layout.getPointerSize(0),path,true);
        result.reason=leaf.reason;
        if (leaf.reason.empty()) {
          result.root=image.strip(image.type(leaf.id)->type);
          if (!result.root) result.reason="void_pointer";
        }
      }
    }
  } else if (isa<Argument>(getUnderlyingObject(pointer))) result.reason="dynamic_offset";
  else if (isa<LoadInst>(getUnderlyingObject(pointer))) result.reason="dynamic_pointer_path";
  active.erase(pointer);
  return result;
}

// Existing Linux per-CPU annotations describe the template role of a loaded
// pointer or formal. Retain that role without inventing an instance, bounds,
// NULL or lifetime fact. Every actual selection/store still passes L1 checks.
static bool sourceCpuTemplate(Value *address,Function &function,const ebpfos::BTF &image) {
  Value *base=getUnderlyingObject(address);
  if(auto *global=dyn_cast<GlobalVariable>(base))
    return !global->getAddressSpace() && !global->isThreadLocal() &&
        (global->getSection().starts_with(".data..percpu") || ebpfos::cpuSelectionSymbol(*global));
  const auto *signature=prototype(function,image);
  if(auto *formal=dyn_cast<Argument>(base))
    return formal->getParent()==&function && signature &&
        ebpfos::native_set::kernelCpuPointer(image,btf_params(signature)[formal->getArgNo()].type);
  auto *load=dyn_cast<LoadInst>(base);
  if(!load || !load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace())return false;
  SmallPtrSet<Value *,32> active;
  auto cell=pointerBinding(load->getPointerOperand(),function,signature,image,active);
  if(!cell.root || cell.offset<0)return false;
  std::set<unsigned> path;
  auto leaf=scalarLeaf(image,cell.root,cell.offset,
      function.getParent()->getDataLayout().getPointerSize(0),path,true);
  return leaf.reason.empty() && ebpfos::native_set::kernelCpuPointer(image,leaf.id);
}

// Match an explicit source array against its native extent at this address.
// A scalar pointer plus a stride is not evidence of an array allocation.
template<class Match>
static bool nativeArrayAt(const ebpfos::BTF &image,unsigned id,uint64_t offset,
                          Match &matches,std::set<unsigned> &active) {
  id=image.strip(id);auto *type=image.type(id);
  if(!type || !StorageTypes || !active.insert(id).second)return false;
  bool result=false;
  if(!offset && btf_is_array(type) && matches(id))result=true;
  else if(btf_is_struct(type)) {
    for(unsigned n=0;n<btf_vlen(type) && !result;++n) {
      uint64_t bits=btf_member_bit_offset(type,n);
      if(bits%8 || btf_member_bitfield_size(type,n))continue;
      auto member=btf_members(type)[n];int64_t width=btf__resolve_size(image.data,member.type);
      uint64_t start=bits/8;
      if(width>0 && offset>=start && offset-start<uint64_t(width))
        result=nativeArrayAt(image,member.type,offset-start,matches,active);
    }
  } else if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t width=btf__resolve_size(image.data,array->type);
    if(width>0 && offset/width<array->nelems)
      result=nativeArrayAt(image,array->type,offset%width,matches,active);
  }
  active.erase(id);return result;
}

// A source index into a fixed array may write any of that array's fields.
// Enumerate destinations only; keep the original index and instructions.
// LLVM may use an element-typed first GEP directly on a lowered native VAR.
// Recover the explicit array from that VAR's complete LLVM storage shape,
// following embedded records only. A scalar pointer/width is not an array.
static ArrayType *sourceArrayAt(Type *shape,uint64_t offset,Type *element,
                               const DataLayout &layout) {
  if(auto *array=dyn_cast<ArrayType>(shape)) {
    if(!offset && array->getElementType()==element && array->getNumElements())return array;
    auto size=layout.getTypeAllocSize(array->getElementType());
    if(size.isScalable() || !size.getFixedValue() || offset/size.getFixedValue()>=array->getNumElements())return nullptr;
    return sourceArrayAt(array->getElementType(),offset%size.getFixedValue(),element,layout);
  }
  if(auto *record=dyn_cast<StructType>(shape);record && !record->isOpaque()) {
    auto *description=layout.getStructLayout(record);
    if(offset>=description->getSizeInBytes())return nullptr;
    unsigned member=description->getElementContainingOffset(offset);
    return sourceArrayAt(record->getElementType(member),offset-description->getElementOffset(member),element,layout);
  }
  return nullptr;
}
// L1 still proves the runtime bounds and checks each actual store. Unknown
// extents and unknown scalar stepping grant nothing. Optimized scalar GEPs
// may also join explicit source constants in a PHI/select; retain that set.
// Bind the original source declaration to its actual allocated VAR, including
// the field-at-zero representation used for scalar/pointer global storage.
// This is used only for load-time write declarations, never writer facts.
static const ebpfos::native_set::StaticDataIdentities &sourceStorageSymbols() {
  static ebpfos::native_set::StaticDataIdentities symbols(Image.c_str());return symbols;
}
static unsigned sourceGlobalStorage(GlobalVariable &global,const ebpfos::BTF &image,
                                    unsigned *nominal=nullptr) {
  if(!StorageTypes || (!global.hasDefinitiveInitializer() &&
      !(global.isDeclaration() && global.hasExternalLinkage())) || global.isConstant() ||
      global.isThreadLocal() || global.isExternallyInitialized() || global.getAddressSpace())return 0;
  auto ids=image.find(BTF_KIND_VAR,global.getName());
  if(ids.size()!=1)return 0;
  auto *variable=image.type(ids[0]);unsigned storage=variable->type;
  unsigned value=ebpfos::native_set::globalStorageValue(image.data,storage);
  if(!value)value=storage;
  if(StorageTypes->declarationTags.count(ids[0])) {
    static ebpfos::native_set::EncodedStorageValues encoded(Image.c_str(),sourceStorageSymbols());
    if(!encoded.boundStores(global,*StorageTypes,ids[0],value))return 0;
  }
  if(btf_var(variable)->linkage==BTF_VAR_GLOBAL_EXTERN ||
      !ebpfos::native_set::persistentGlobalVariables(*StorageTypes).contains(variable))return 0;
  auto bytes=btf__resolve_size(image.data,value);
  if(bytes<=0 || (btf_var(variable)->linkage==BTF_VAR_STATIC &&
      !sourceStorageSymbols().contains(global.getName(),bytes)))return 0;
  SmallVector<DIGlobalVariableExpression *,2> descriptions;
  ebpfos::sourceGlobalDebug(global,descriptions);
  if(descriptions.empty())return 0;
  auto matchesSource=[&](unsigned candidate) {
    if(!x86_effects::matchesStorage(*StorageTypes,global.getValueType(),candidate))return false;
    for(auto *source:descriptions)
      if(source->getExpression()->getNumElements() ||
          !source->getVariable()->getAnnotations().empty() ||
          !ebpfos::objectParameterLayout(*StorageTypes,candidate,
              source->getVariable()->getType()))return false;
    return true;
  };
  // A physical array wrapper can match both its value and storage layouts.
  // Select only a candidate also described by the source debug declaration.
  if(!matchesSource(value) &&
      (global.getSection()!=".ksyms" || !matchesSource(storage)))return 0;
  if(nominal)*nominal=storage;
  return image.strip(storage);
}
static bool immutableCpuOffsets(GlobalVariable &global,const ebpfos::BTF &image) {
  if(!sourceGlobalStorage(global,image))return false;
  auto ids=image.find(BTF_KIND_VAR,global.getName());
  auto *variable=image.type(ids.front());
  for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
    auto *section=image.type(id);
    if(!btf_is_datasec(section) || !StringRef(image.name(id)).contains("ro_after_init"))continue;
    for(unsigned n=0;n<btf_vlen(section);++n)
      if(btf_var_secinfos(section)[n].type==ids.front())return true;
  }
  auto bytes=btf__resolve_size(image.data,variable->type);
  return bytes>0 && sourceStorageSymbols().readonlyAfterInit(global.getName(),bytes);
}
// The lowering and this read-only analysis share the same source CPU selector.
// Recover coordinates before lowering as well as after helper153/154 emission.
// Neither the CPU index nor a loaded pointer acquires trust, bounds or a
// non-null fact. The real selected pointer and value still need verification.
static Binding sourceStorageBinding(Value *destination,const ebpfos::BTF &image,
    const DataLayout &layout,SmallPtrSetImpl<Value *> &active) {
  Binding result;result.unresolvedStorage=true;
  if(!destination->getType()->isPointerTy() || destination->getType()->getPointerAddressSpace() ||
      !active.insert(destination).second)return result;
  Value *base=GetPointerBaseWithConstantOffset(destination,result.offset,layout);
  if(result.offset<0) {active.erase(destination);return result;}
  if(auto *global=dyn_cast<GlobalVariable>(base)) {
    result.root=sourceGlobalStorage(*global,image,&result.storageRoot);result.origin="source_global_storage";
  } else if(auto *address=dyn_cast<IntToPtrInst>(base)) {
    auto *offsets=address->getModule()->getGlobalVariable("__per_cpu_offset",true);
    auto source=ebpfos::cpuInstanceExpression(*address,offsets);
    if(source && immutableCpuOffsets(*offsets,image)) {
      auto field=x86_effects::cpuFieldAddress(source->templateAddress,1,layout);
      if(field && field->indices.empty())if(auto area=originalCpuArea(*field->global,image)) {
        int64_t offset;
        if(!__builtin_add_overflow(int64_t(area->second),int64_t(field->first),&offset) &&
            !__builtin_add_overflow(result.offset,offset,&result.offset)) {
          result.root=area->first;result.origin="source_percpu_storage";
        }
      }
    }
  } else if(auto *load=dyn_cast<LoadInst>(base);load && load->getType()->isPointerTy()) {
    auto cell=sourceStorageBinding(load->getPointerOperand(),image,layout,active);
    if(cell.root && cell.offset>=0) {
      std::set<unsigned> path;
      auto leaf=scalarLeaf(image,cell.root,cell.offset,layout.getPointerSize(0),path,true);
      if(leaf.reason.empty()) {
        result.root=image.strip(image.type(leaf.id)->type);
        result.origin="source_loaded_storage";
      }
    }
  }
  if(result.root)result.reason="";
  active.erase(destination);return result;
}
// Corroborate a layout candidate with the source of its guarded base.
// A nonzero address is not an allocation or lifetime proof. Keep this
// evidence out of loadingBindings and all writer authority tables.
static Instruction *guardedReturnLayout(Value *destination, unsigned record, int64_t offset,
                                Instruction &store, DominatorTree &dominance) {
  if (!StorageTypes || !isa<StoreInst>(store))return nullptr;
  int64_t displacement=0;
  Value *base=GetPointerBaseWithConstantOffset(destination,displacement,StorageTypes->layout);
  if (displacement!=offset || !base->getType()->isPointerTy() ||
      base->getType()->getPointerAddressSpace())return nullptr;
  // Single-input exit PHIs preserve the exact value checked inside a loop.
  SmallPtrSet<Value *,8> seen;
  while (auto *phi=dyn_cast<PHINode>(base)) {
    if (phi->getNumIncomingValues()!=1)break;
    if (!seen.insert(phi).second)return nullptr;
    base=phi->getIncomingValue(0);
  }
  SmallVector<Value *,4> alternatives;
  if (auto *phi=dyn_cast<PHINode>(base))
    alternatives.append(phi->incoming_values().begin(),phi->incoming_values().end());
  else if (auto *select=dyn_cast<SelectInst>(base))
    alternatives={select->getTrueValue(),select->getFalseValue()};
  else alternatives.push_back(base);
  bool producer=false;
  for (auto *value:alternatives) {
    if (isa<ConstantPointerNull>(value))continue;
    auto *call=dyn_cast<CallInst>(value);
    auto *callee=call ? call->getCalledFunction():nullptr;
    if (!callee || callee->isDeclaration() || call->hasOperandBundles() ||
        call->getCallingConv()!=callee->getCallingConv() ||
        call->getFunctionType()!=callee->getFunctionType() ||
        ebpfos::sourceReturnStorage(*callee,*StorageTypes,true)!=record)return nullptr;
    producer=true;
  }
  if(!producer || !ebpfos::image_nonnull_detail::sourceNonnullByBranch(base,store,dominance))
    return nullptr;
  return cast<Instruction>(base);
}

static std::vector<Binding> loadingBindingsImpl(Value *destination, Function &function,
    const btf_type *signature, const ebpfos::BTF &image, bool bounded,
    SmallPtrSetImpl<Value *> &joins) {
  if(!joins.insert(destination).second)return {};
  auto leave=make_scope_exit([&]{joins.erase(destination);});
  // A source store may select between several independently described
  // destinations. Retain every alternative in the writer inventory too; require
  // complete resolution, and never consume this union as an all-writer,
  // non-null or pointer-lifetime fact. Cyclic or unknown alternatives refuse.
  {
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(destination,offset,
        function.getParent()->getDataLayout());
    SmallVector<Value *,4> alternatives;
    if(auto *select=dyn_cast<SelectInst>(base))
      alternatives={select->getTrueValue(),select->getFalseValue()};
    else if(auto *phi=dyn_cast<PHINode>(base))
      alternatives.append(phi->incoming_values().begin(),phi->incoming_values().end());
    if(!alternatives.empty()) {
      std::vector<Binding> result;
      for(auto *alternative:alternatives) {
        auto bindings=loadingBindingsImpl(alternative,function,signature,image,bounded,joins);
        if(bindings.empty())return {};
        for(auto binding:bindings) {
          if(__builtin_add_overflow(binding.offset,offset,&binding.offset) ||
              binding.offset<0)return {};
          auto bytes=btf__resolve_size(image.data,binding.root);
          if(bytes<=0 || uint64_t(binding.offset)>=uint64_t(bytes))return {};
          binding.unresolvedStorage=true;
          result.push_back(std::move(binding));
        }
      }
      return result;
    }
  }
  SmallPtrSet<Value *,32> active;
  auto exact=pointerBinding(destination,function,signature,image,active);
  if(!exact.root && !bounded) {
    active.clear();exact=sourceStorageBinding(destination,image,function.getParent()->getDataLayout(),active);
  }
  if (exact.root)return {exact};
  auto *gep=dyn_cast<GEPOperator>(destination);
  if (!gep)return {};
  active.clear();
  auto base=pointerBinding(gep->getPointerOperand(),function,signature,image,active);
  if(!base.root && !bounded) {
    active.clear();base=sourceStorageBinding(gep->getPointerOperand(),image,
        function.getParent()->getDataLayout(),active);
  }
  if (!base.root || base.offset<0)return {};
  const auto &layout=function.getParent()->getDataLayout();
  Type *type=gep->getSourceElementType();
  std::vector<uint64_t> offsets{uint64_t(base.offset)};
  bool first=true;
  for (Value *index:gep->indices()) {
    auto *constant=dyn_cast<ConstantInt>(index);
    if (first) {
      first=false;
      if (constant && constant->isZero())continue;
      // LLVM can split array indexing into an array-address GEP followed by
      // element-sized pointer stepping. Recover only that explicit array,
      // agreeing with native storage; keep the original executable index.
      auto *address=dyn_cast<GEPOperator>(gep->getPointerOperand());
      auto *array=address ? dyn_cast<ArrayType>(address->getResultElementType()):nullptr;
      if(!array && base.origin=="source_global_storage")
        if(auto *global=dyn_cast<GlobalVariable>(gep->getPointerOperand()))
          array=sourceArrayAt(global->getValueType(),base.offset,type,layout);
      auto matchesArray=[&](unsigned id) {return x86_effects::matchesStorage(*StorageTypes,array,id);};
      std::set<unsigned> arrayPath;
      if(!bounded && !constant && array && array->getElementType()==type && array->getNumElements() &&
          nativeArrayAt(image,base.root,base.offset,matchesArray,arrayPath)) {
        // Destination enumeration is not an index proof for all-writer
        // pointer facts. That analysis retains its existing refusal here.
        uint64_t begin=0,end=array->getNumElements();
        auto size=layout.getTypeAllocSize(type);
        if(size.isScalable() || !size.getFixedValue())return {};
        std::vector<uint64_t> next;
        for(auto start:offsets)for(uint64_t i=begin;i<end;++i) {
          uint64_t delta,total;
          if(__builtin_mul_overflow(i,size.getFixedValue(),&delta) ||
              __builtin_add_overflow(start,delta,&total) || total>INT64_MAX)return {};
          next.push_back(total);
        }
        offsets=std::move(next);continue;
      }
      SmallVector<Value *,4> choices;
      if (constant)choices.push_back(constant);
      else if (auto *phi=dyn_cast<PHINode>(index))
        for (Value *incoming:phi->incoming_values())choices.push_back(incoming);
      else if (auto *select=dyn_cast<SelectInst>(index)) {
        choices.push_back(select->getTrueValue());choices.push_back(select->getFalseValue());
      }
      if (choices.empty() || !type->isSized() || layout.getTypeAllocSize(type).isScalable())return {};
      uint64_t stride=layout.getTypeAllocSize(type);
      if (stride>INT64_MAX)return {};
      std::set<uint64_t> joined;
      for (auto start:offsets)for (Value *choice:choices) {
        auto *number=dyn_cast<ConstantInt>(choice);int64_t step,offset;
        if (!number || number->getBitWidth()>64 || start>INT64_MAX ||
            __builtin_mul_overflow(number->getSExtValue(),int64_t(stride),&step) ||
            __builtin_add_overflow(int64_t(start),step,&offset) || offset<0)return {};
        joined.insert(uint64_t(offset));
      }
      offsets.assign(joined.begin(),joined.end());
      continue;
    }
    if (auto *record=dyn_cast<StructType>(type)) {
      if (!constant || !constant->getValue().isIntN(32) ||
          constant->getZExtValue()>=record->getNumElements())return {};
      unsigned member=constant->getZExtValue();
      uint64_t start=layout.getStructLayout(record)->getElementOffset(member);
      for (auto &offset:offsets) {
        if (__builtin_add_overflow(offset,start,&offset))return {};
      }
      type=record->getElementType(member);
    } else if (auto *array=dyn_cast<ArrayType>(type)) {
      auto width=layout.getTypeAllocSize(array->getElementType());
      if (width.isScalable() || !width.getFixedValue())return {};
      uint64_t count=array->getNumElements(), begin=0,end=count;
      if (constant) {
        if (!constant->getValue().isIntN(64) || constant->getZExtValue()>=count)return {};
        begin=constant->getZExtValue();end=begin+1;
      } else if (bounded) {
        // All-writer facts may identify a field only when the complete
        // signed GEP index range fits this source array. An inbounds GEP
        // alone supplies no range proof. Leave escaped indices unknown.
        auto range=computeConstantRange(index,true).intersectWith(
            ConstantRange::fromKnownBits(computeKnownBits(index,layout),true),
            ConstantRange::Signed);
        if (range.isEmptySet() || range.getSignedMin().isNegative() ||
            range.getSignedMax().getActiveBits()>64 ||
            range.getSignedMax().getZExtValue()>=count)return {};
        begin=range.getSignedMin().getZExtValue();
        end=range.getSignedMax().getZExtValue()+1;
      }
      std::vector<uint64_t> next;
      for (uint64_t offset:offsets)for (uint64_t i=begin;i<end;++i) {
        uint64_t delta,total;
        if (__builtin_mul_overflow(i,width.getFixedValue(),&delta) ||
            __builtin_add_overflow(offset,delta,&total) || total>INT64_MAX)return {};
        next.push_back(total);
      }
      offsets=std::move(next);type=array->getElementType();
    } else return {};
  }
  std::vector<Binding> result;
  for (uint64_t offset:offsets) {
    auto binding=base;binding.offset=offset;binding.reason="";
    result.push_back(binding);
  }
  return result;
}
// Solve the finite source address graph for load-time write declarations.
// Pointer-field loads reset the coordinate system to their actual native
// pointee. Every SSA cycle must pass through such a load; an incrementing
// address PHI is not an object-layout proof. This result is never a writer,
// non-null, trusted-pointer or lifetime fact.
static std::vector<Binding> loadedInductionBindings(Value *destination,Function &function,
    const btf_type *signature,const ebpfos::BTF &image) {
  enum Kind {Seed,Offset,Join,Read};
  using Address=std::pair<unsigned,int64_t>;
  struct Node {Kind kind=Seed;int64_t delta=0;SmallVector<Value *,4> inputs;
    std::set<Address> addresses;};
  std::map<Value *,Node> nodes;SmallVector<Value *,16> pending{destination};
  const auto &layout=function.getParent()->getDataLayout();
  auto fits=[&](Address address) {
    int64_t bytes=address.first ? btf__resolve_size(image.data,address.first):-1;
    return bytes>0 && address.second>=0 && uint64_t(address.second)<uint64_t(bytes);
  };
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(nodes.count(value))continue;
    if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return {};
    Node node;
    if(auto *phi=dyn_cast<PHINode>(value)) {
      node.kind=Join;node.inputs.append(phi->incoming_values().begin(),phi->incoming_values().end());
    } else if(auto *select=dyn_cast<SelectInst>(value)) {
      node.kind=Join;node.inputs={select->getTrueValue(),select->getFalseValue()};
    } else if(auto *freeze=dyn_cast<FreezeInst>(value)) {
      node.kind=Join;node.inputs={freeze->getOperand(0)};
    } else if(auto *load=dyn_cast<LoadInst>(value)) {
      node.kind=Read;node.inputs={load->getPointerOperand()};
    } else if(auto *gep=dyn_cast<GEPOperator>(value)) {
      APInt offset(layout.getIndexTypeSizeInBits(value->getType()),0);
      if(!gep->accumulateConstantOffset(layout,offset) || !offset.isSignedIntN(64))return {};
      node.kind=Offset;node.delta=offset.getSExtValue();node.inputs={gep->getPointerOperand()};
    } else if(auto *cast=dyn_cast<BitCastOperator>(value)) {
      node.kind=Join;node.inputs={cast->getOperand(0)};
    } else {
      SmallPtrSet<Value *,32> active;
      auto binding=pointerBinding(value,function,signature,image,active);
      if(!binding.root) {active.clear();binding=sourceStorageBinding(value,image,layout,active);}
      // Exact storage aliases retain their existing path. Do not erase a
      // native VAR's declared typedef coordinate in this fallback.
      if(!binding.root || !binding.reason.empty() || binding.storageRoot ||
          !fits({binding.root,binding.offset}))return {};
      node.addresses.insert({binding.root,binding.offset});
    }
    if(node.kind!=Seed && node.inputs.empty())return {};
    for(Value *input:node.inputs)pending.push_back(input);
    nodes.emplace(value,std::move(node));
  }
  // Removing loads must break every cycle. Otherwise address arithmetic
  // could enumerate an allocation without any source extent proof.
  std::map<Value *,unsigned> colors;
  std::function<bool(Value *)> acyclic=[&](Value *value) {
    if(colors[value]==1)return false;
    if(colors[value]==2)return true;
    colors[value]=1;auto &node=nodes.at(value);
    if(node.kind!=Read)for(Value *input:node.inputs)if(!acyclic(input))return false;
    colors[value]=2;return true;
  };
  for(auto &[value,node]:nodes)if(!acyclic(value))return {};
  bool changed=true;
  while(changed) {
    changed=false;
    for(auto &[value,node]:nodes)if(node.kind!=Seed)
      for(Value *input:node.inputs)for(auto address:nodes.at(input).addresses) {
        if(node.kind==Offset) {
          if(__builtin_add_overflow(address.second,node.delta,&address.second) || !fits(address))return {};
        } else if(node.kind==Read) {
          std::set<unsigned> active;
          auto leaf=scalarLeaf(image,address.first,address.second,layout.getPointerSize(0),active,true);
          if(!leaf.reason.empty())return {};
          auto *pointer=image.type(leaf.id);address={image.strip(pointer->type),0};
          if(!fits(address))return {};
        }
        changed |= node.addresses.insert(address).second;
      }
  }
  // No unresolved alternative, including an unseeded pointer-load cycle,
  // may disappear from the union merely because another arm was resolved.
  for(auto &[value,node]:nodes)if(node.addresses.empty())return {};
  std::vector<Binding> result;
  for(auto [root,offset]:nodes.at(destination).addresses) {
    Binding binding;binding.root=root;binding.offset=offset;
    binding.unresolvedStorage=true;binding.origin="source_loaded_induction";binding.reason="";
    result.push_back(std::move(binding));
  }
  return result;
}
static std::vector<Binding> loadingBindings(Value *destination, Function &function,
    const btf_type *signature, const ebpfos::BTF &image, bool bounded=false,
    unsigned accessBytes=0) {
  SmallPtrSet<Value *,16> joins;
  auto result=loadingBindingsImpl(destination,function,signature,image,bounded,joins);
  if(result.empty() && bounded) {
    // The all-writer ledger must retain an actual source storage write even
    // when its CPU instance or loaded destination still needs a proof. The
    // shared matcher identifies its possible field, not a bounded address:
    // unresolvedStorage keeps the existing unknown-writer obligation open.
    SmallPtrSet<Value *,32> active;
    auto source=sourceStorageBinding(destination,image,
        function.getParent()->getDataLayout(),active);
    if(source.root)result.push_back(source);
  }
  if(result.empty() && !bounded)result=loadedInductionBindings(destination,function,signature,image);
  // A source access may survive capture after its pointer's declared origin
  // has been erased. This names only this instruction's write coordinates,
  // never an all-writer fact or a capability for the captured pointer.
  if(result.empty() && !bounded && accessBytes && SourceAccesses)
    for(auto address:SourceAccesses->writes(destination,accessBytes)) {
      Binding binding;binding.root=address.object;binding.offset=address.offset;
      binding.origin="source_aggregate_access";binding.reason="";
      binding.unresolvedStorage=true;result.push_back(std::move(binding));
    }
  return result;
}

// Instantiate a helper's actual source write at a direct caller's exact
// embedded object. The verifier can retain that containing allocation across
// the local call, so its field check uses parent coordinates. Never union
// caller authority into the helper: translate only this store's own span.
static std::vector<Binding> embeddedWriterBindings(Value *destination,Function &function,
    const btf_type *signature,const ebpfos::BTF &image,unsigned bytes) {
  const auto &layout=function.getParent()->getDataLayout();
  int64_t delta=0;auto *base=GetPointerBaseWithConstantOffset(destination,delta,layout);
  auto *formal=dyn_cast<Argument>(base);
  if(!formal || formal->getParent()!=&function || delta<0 || function.isVarArg())return {};
  SmallPtrSet<Value *,32> path;
  auto source=pointerBinding(formal,function,signature,image,path);
  auto *record=image.type(source.root);
  if(!record || !btf_is_struct(record) || source.offset ||
      uint64_t(delta)>record->size || bytes>record->size-uint64_t(delta))return {};
  std::vector<Binding> result;
  for(auto &use:function.uses()) {
    auto *call=dyn_cast<CallBase>(use.getUser());
    if(!call || !call->isCallee(&use) || call->getCalledFunction()!=&function ||
        call->getFunctionType()!=function.getFunctionType() ||
        call->getCallingConv()!=function.getCallingConv() ||
        call->arg_size()!=function.arg_size())continue;
    auto &caller=*call->getFunction();path.clear();
    auto actual=pointerBinding(call->getArgOperand(formal->getArgNo()),caller,
        prototype(caller,image),image,path);
    if(!actual.root || actual.root==source.root || actual.offset<0 ||
        !ebpfos::embeddedWriterObjectAt(image,actual.root,source.root,actual.offset) ||
        __builtin_add_overflow(actual.offset,delta,&actual.offset))continue;
    result.push_back(std::move(actual));
  }
  return result;
}

// Whole-image candidates, never read-side assumptions. A nonzero integer
// representation (notably Linux's list poison) supplies no pointer proof.
// Unknown aliases and bulk/assembly writers conservatively affect every
// candidate. L1 must check each writer and object publication before a fact
// can be consumed by a reader; this report cannot promote a verifier type.
enum class PointerOrigin { Source, IntegerAddress, Unknown };
// Nonzero is an address-bit fact, not pointee provenance. Preserve integer
// origins across pointer SSA operations, including mixed joins and freezes.
// Source producers still need a use-site NULL proof and checked pointee,
// lifetime and publication obligations; optimization attributes supply none.
static PointerOrigin pointerOrigin(Value *value, SmallPtrSetImpl<Value *> &active,
                                   const DataLayout &layout) {
  if (value->getType()->isIntegerTy()) {
    SmallVector<Value *,4> operands;
    if (!ebpfos::sourcePointerWordOperands(value,layout,operands))return PointerOrigin::IntegerAddress;
    auto result=PointerOrigin::Source;
    for (Value *pointer:operands) {
      auto origin=isa<ConstantPointerNull>(pointer) ? PointerOrigin::Source :
          pointerOrigin(pointer,active,layout);
      if (origin==PointerOrigin::IntegerAddress)return origin;
      if (origin==PointerOrigin::Unknown)result=origin;
    }
    return result;
  }
  if (!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace()!=0)
    return PointerOrigin::Unknown;
  // Calls and stores share origin classification, never pointer permission.
  SmallPtrSet<Value *,16> source;
  if (ebpfos::image_nonnull_detail::sourceOrigin(value,source)) return PointerOrigin::Source;
  if (!active.insert(value).second) return PointerOrigin::Unknown;
  PointerOrigin result=PointerOrigin::Unknown;
  auto *operation=dyn_cast<Operator>(value);
  if (operation && operation->getOpcode()==Instruction::IntToPtr)
    result=PointerOrigin::IntegerAddress;
  else if (isa<Argument>(value) || isa<GlobalVariable>(value) || isa<AllocaInst>(value))
    result=PointerOrigin::Source;
  else if (auto *gep=dyn_cast<GEPOperator>(value))
    result=pointerOrigin(gep->getPointerOperand(),active,layout);
  else if (auto *cast=dyn_cast<BitCastOperator>(value))
    result=pointerOrigin(cast->getOperand(0),active,layout);
  else if (auto *freeze=dyn_cast<FreezeInst>(value))
    result=pointerOrigin(freeze->getOperand(0),active,layout);
  else {
    SmallVector<Value *,4> incoming;
    if (auto *select=dyn_cast<SelectInst>(value))
      incoming={select->getTrueValue(),select->getFalseValue()};
    else if (auto *phi=dyn_cast<PHINode>(value))
      incoming.append(phi->incoming_values().begin(),phi->incoming_values().end());
    if (!incoming.empty()) {
      result=PointerOrigin::Source;
      for (Value *input:incoming) {
        // NULL is a legal alternative of an original pointer join. The
        // shared use-site proof must exclude it before claiming nonzero;
        // literal NULL stores and NULL-based arithmetic keep their cases.
        auto origin=isa<ConstantPointerNull>(input) ? PointerOrigin::Source : pointerOrigin(input,active,layout);
        if (origin==PointerOrigin::IntegerAddress) result=origin;
        else if (origin==PointerOrigin::Unknown && result!=PointerOrigin::IntegerAddress)
          result=origin;
      }
    }
  }
  active.erase(value);
  return result;
}
struct PointerFact {
  std::string name;
  unsigned writes=0, nulls=0, maybe=0, candidates=0, initializers=0, integerAddresses=0;
};
static bool nonzeroAtStore(Value *value, Instruction &store,
                           DominatorTree &dominance,
                           const SmallPtrSetImpl<const Argument *> &arguments,
                           const ebpfos::ImageNonnullOptions &options) {
  // Stores and calls share source evidence. LLVM nonnull/dereferenceable
  // optimization attributes are not checked interface/field obligations.
  if (value->getType()->isIntegerTy()) {
    SmallVector<Value *,4> operands;
    if (!ebpfos::sourcePointerWordOperands(value,store.getModule()->getDataLayout(),operands))return false;
    // Conservatively require every transported pointer at this exact store.
    // A selector or integer-zero arm alone supplies no missing NULL proof.
    for (Value *pointer:operands)
      if (!ebpfos::sourceNonnullAt(pointer,store,dominance,arguments,options))return false;
    return true;
  }
  return ebpfos::sourceNonnullAt(value,store,dominance,arguments,options);
}
// A field has one nullability fact regardless of the enclosing view used by
// a writer. In particular, T.member and outer.embedded.member must not become
// independent facts. Array instances likewise share their element field;
// an array of pointers shares the containing member's obligation.
struct PointerField {
  unsigned root;
  uint64_t offset;
  std::string name;
};
static std::optional<PointerField> storedField(const ebpfos::BTF &image,
    unsigned id,uint64_t offset,unsigned bytes,std::set<unsigned> &active,bool pointer) {
  id=image.strip(id);
  const auto *type=image.type(id);
  int64_t size=type?btf__resolve_size(image.data,id):-1;
  if (!type || size<=0 || offset>=uint64_t(size) || bytes>uint64_t(size)-offset ||
      !active.insert(id).second)return {};
  std::optional<PointerField> result;
  if ((pointer && btf_is_ptr(type)) || (!pointer &&
      (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)))) {
    if (!offset && bytes==unsigned(size))result=PointerField{id,0,""};
  } else if (btf_is_array(type)) {
    const auto *array=btf_array(type);
    int64_t width=btf__resolve_size(image.data,array->type);
    if (width>0 && offset/width<array->nelems && bytes<=uint64_t(width)-offset%width) {
      result=storedField(image,array->type,offset%width,bytes,active,pointer);
      // A pointer array at the root has no struct member. Preserve the
      // array's type identity rather than one fact per numbered element.
      if (result && btf_is_ptr(image.type(result->root)))
        result=PointerField{id,0,"[]"};
    }
  } else if (btf_is_struct(type)) {
    for (unsigned i=0;i<btf_vlen(type);++i) {
      const auto &member=btf_members(type)[i];
      uint64_t bits=btf_member_bit_offset(type,i),start=bits/8;
      int64_t width=btf__resolve_size(image.data,member.type);
      if (width<=0 || offset<start || offset-start>=uint64_t(width))continue;
      if (btf_member_bitfield_size(type,i) || bits%8 || bytes>uint64_t(width)-(offset-start))break;
      result=storedField(image,member.type,offset-start,bytes,active,pointer);
      if (result) {
        const auto *child=image.type(result->root);
        if (btf_is_ptr(child) || btf_is_array(child) || (!pointer &&
            (btf_is_int(child) || btf_is_enum(child) || btf_is_enum64(child)))) {
          std::string name=btf__name_by_offset(image.data,member.name_off);
          result=PointerField{id,start,name+result->name};
        }
      }
      break;
    }
  }
  active.erase(id);
  return result;
}
static std::optional<PointerField> pointerField(const ebpfos::BTF &image,
    unsigned root,uint64_t offset,unsigned bytes,std::set<unsigned> &active) {
  return storedField(image,root,offset,bytes,active,true);
}
static unsigned instructionNumber(Instruction *value,
    DenseMap<const Instruction *,unsigned> &indices) {
  if(indices.empty()) {
    unsigned n=0;
    for(auto &inst:instructions(value->getFunction()))indices[&inst]=n++;
  }
  return indices.find(value)->second;
}

// Link an unresolved pointer store to the two loads it actually uses.
// The two records can have independent owners. Neither the loaded base nor
// the byte displacement establishes a live allocation or a valid extent.
static void recordLoadedSources(raw_ostream &out,StoreInst &store,unsigned site,
    const ebpfos::Address &address,const ebpfos::BTF &image,
    DenseMap<const Instruction *,unsigned> &indices) {
  Value *value=store.getValueOperand();
  if(!store.isSimple() || !value->getType()->isPointerTy() ||
      value->getType()->getPointerAddressSpace())return;
  const auto &layout=store.getModule()->getDataLayout();
  int64_t offset=0;
  auto *owner=dyn_cast<LoadInst>(GetPointerBaseWithConstantOffset(
      store.getPointerOperand(),offset,layout));
  if(!owner || !owner->isSimple() || offset!=address.offset)return;
  auto *index=dyn_cast<GetElementPtrInst>(value);
  if(index && (index->getNumIndices()!=1 || !index->getSourceElementType()->isIntegerTy(8)))return;
  auto *source=dyn_cast<LoadInst>(index ? index->getPointerOperand():value);
  if(!source || !source->isSimple())return;
  unsigned bytes=layout.getPointerSize(0);
  std::set<unsigned> path;
  auto target=pointerField(image,address.object,offset,bytes,path);
  if(!target || target->name.empty())return;
  auto loadedField=[&](LoadInst *load)->std::optional<PointerField> {
    auto cells=SourceAccesses->writes(load->getPointerOperand(),bytes);
    if(cells.size()!=1)return {};
    std::set<unsigned> active;
    return pointerField(image,cells[0].object,cells[0].offset,bytes,active);
  };
  auto base=loadedField(owner),input=loadedField(source);
  if(!base || base->name.empty() || !input || input->name.empty())return;
  auto field=[&](const PointerField &f) {
    out<<'\t'<<f.root<<'\t'<<image.name(f.root)<<'\t'<<f.name<<'\t'<<f.offset;
  };
  out<<store.getFunction()->getName()<<'\t'<<site;
  field(*target);
  out<<'\t'<<instructionNumber(owner,indices);
  field(*base);
  out<<'\t'<<instructionNumber(source,indices);
  field(*input);
  out<<'\t'<<(index ? "byte_gep" : "direct")<<"\t1\t0\n";
}

struct ScalarHintFact {
  uint64_t maximum=0,writes=0,guarded=0,initializers=0,byteMaximum=0;
  bool unproved=false,bytewise=false;
};
static void rememberScalarMaximum(ScalarHintFact &fact,uint64_t maximum,bool exact) {
  fact.maximum=std::max(fact.maximum,maximum);
  fact.byteMaximum=ebpfos::bytewiseMaximumJoin(fact.byteMaximum,
      exact ? maximum : ebpfos::unsignedByteMaximum(maximum));
}
static int pointerFacts(Module &module,const ebpfos::BTF &image) {
  if (PointerTable.empty() && Nullability.empty() && Postconditions.empty() && ConstructionCalls.empty() && FieldHints.empty() && WriterBounds.empty() && WriterEffects.empty() && ArgumentBounds.empty()) return 0;
  if (PointerTable.empty() || Nullability.empty()) {
    errs()<<"--pointer-table and --nullability must be supplied together\n";return 1;
  }
  // Every writer census produces its hint metadata. An explicit path only
  // relocates the output; no hand-maintained catalogue is consulted.
  if (FieldHints.empty())FieldHints=Nullability+".hints.tsv";
  if (WriterBounds.empty())WriterBounds=FieldHints+".writers.tsv";
  if (WriterEffects.empty())WriterEffects=WriterBounds+".effects.tsv";
  if (ArgumentBounds.empty())ArgumentBounds=WriterBounds+".arguments.tsv";
  ebpfos::ImageNonnullOptions nonnullOptions;
  nonnullOptions.completeImage=CompleteImage;
  auto assembly=ebpfos::collectImageNonnullAssembly(module);
  ebpfos::ImageIntegerOptions integerOptions;
  integerOptions.completeImage=CompleteImage;
  integerOptions.openCallers=[&](const Function &function) {return assembly.opens(function);};
  auto integerBounds=ebpfos::inferImageIntegerBounds(module,integerOptions);
  outs()<<"FIELD_INTEGER_SOURCE arguments="<<integerBounds.facts.arguments.size()
        <<" returns="<<integerBounds.facts.returns.size()<<" rounds="<<integerBounds.rounds<<'\n';
  std::error_code integerError;
  raw_fd_ostream argumentEvidence(ArgumentBounds,integerError);
  if(integerError){errs()<<integerError.message()<<'\n';return 1;}
  integerBounds.write(argumentEvidence);
  nonnullOptions.openCallers=[&](const Function &function) {return assembly.opens(function);};
  ebpfos::ImageGlobalCellOptions cellOptions;cellOptions.completeImage=CompleteImage;
  auto cells=ebpfos::collectImageGlobalPointerCells(module,cellOptions);
  nonnullOptions.nonnullGlobalLoad=[&](const LoadInst &load) {return ebpfos::globalCellNonnullAt(load,cells);};
  auto inferred=ebpfos::inferImageNonnullArguments(module,nonnullOptions);
  SmallPtrSet<const Argument *,32> nonnullArguments;
  for (const auto &argument:inferred.arguments)
    if (argument.inferred)nonnullArguments.insert(argument.function->getArg(argument.argument));
  outs()<<"FIELD_NONNULL_SOURCE arguments="<<inferred.inferred<<" rounds="<<inferred.rounds
        <<" complete_image="<<unsigned(CompleteImage)<<'\n';
  std::error_code ec;
  raw_fd_ostream table(PointerTable,ec);
  if (ec) { errs()<<ec.message()<<'\n';return 1; }
  raw_fd_ostream facts(Nullability,ec);
  if (ec) { errs()<<ec.message()<<'\n';return 1; }
  std::unique_ptr<raw_fd_ostream> postconditions;
  std::unique_ptr<raw_fd_ostream> constructionCalls;
  if (!Postconditions.empty()) {
    postconditions=std::make_unique<raw_fd_ostream>(Postconditions,ec);
    if (ec) {errs()<<ec.message()<<'\n';return 1;}
    *postconditions<<"function\tobject\tobject_argument\tbtf_id\toffset\tfield_btf_id\tfield_offset\tfield\tnormal_returns\treturn_value\tvalue_argument\tnonzero_address\tread_promotion\tproof_obligation\n";
  }
  if (!ConstructionCalls.empty()) {
    constructionCalls=std::make_unique<raw_fd_ostream>(ConstructionCalls,ec);
    if (ec) {errs()<<ec.message()<<'\n';return 1;}
    *constructionCalls<<"callee\tcaller\tcallsite\tbtf_id\toffset\tfield_btf_id\tfield_offset\tfield\tactual_storage\tnormal_returns\treturn_value\tread_promotion\tproof_obligation\n";
  }
  raw_fd_ostream writerBounds(WriterBounds,ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  // A conservative upper bound need not be reachable. Only an exact new
  // value can refute a proposed field bound by itself; neither kind closes
  // the remaining writer, construction or publication obligations.
  writerBounds<<"function\tinstruction\tbtf_id\ttype\tfield\toffset\tmaximum\tevidence\tread_promotion\texact_value\tbytes\n";
  auto recordIntegerBound=[&](Function &function,unsigned site,const PointerField &field,
      unsigned bytes,const std::optional<ebpfos::SourceStoredIntegerBound> &maximum,
      StringRef evidence) {
    writerBounds<<function.getName()<<'\t'<<site<<'\t'<<field.root<<'\t'
        <<image.name(field.root)<<'\t'<<field.name<<'\t'<<field.offset<<'\t';
    if(maximum)writerBounds<<maximum->maximum;
    writerBounds<<'\t'<<evidence<<"\t0\t"<<unsigned(maximum && maximum->exact)<<'\t'<<bytes<<'\n';
  };
  raw_fd_ostream pointerWrites(WriterBounds+".pointers.tsv",ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  pointerWrites<<"function\tinstruction\tbtf_id\ttype\tfield\toffset\tbytes\tvalue_obligation\tconditional\tread_promotion\n";
  raw_fd_ostream fieldReads(WriterBounds+".reads.tsv",ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  fieldReads<<"function\tinstruction\tbtf_id\ttype\tfield\toffset\tbytes\tunresolved_storage\tread_promotion\n";
  raw_fd_ostream guards(WriterBounds+".guards.tsv",ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  guards<<"function\tinstruction\tbtf_id\toffset\tbytes\tchecked_base\tphase_obligation\tread_promotion\n";
  raw_fd_ostream sources(WriterBounds+".sources.tsv",ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  sources<<"function\tinstruction\tbtf_id\ttype\tfield\toffset"
           "\tbase_load\tbase_btf_id\tbase_type\tbase_field\tbase_offset"
           "\tvalue_load\tvalue_btf_id\tvalue_type\tvalue_field\tvalue_offset"
           "\tadjustment\tphase_obligation\tread_promotion\n";
  raw_fd_ostream openWriters(WriterBounds+".unknown.tsv",ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  openWriters<<"count_domain\tfunction\tinstruction\treason\tcallee\n";
  raw_fd_ostream effects(WriterEffects,ec);
  if(ec){errs()<<ec.message()<<'\n';return 1;}
  effects<<"function\tinstruction\teffect\tbtf_id\toffset\tbytes\twhole_field\tphase_obligation\tread_promotion\n";
  table<<"function\tbtf_id\toffset\tsize\tfield\tvalue_obligation\tfield_btf_id\tfield_offset\tcanonical_field\n";
  std::map<std::pair<unsigned,uint64_t>,PointerFact> fields;
  // Module assembly can define callable writers or initialization code with
  // no LLVM instruction/operand naming their destinations. Its effects are
  // unresolved just like an opaque assembly call; no field can acquire an
  // all-writer non-null candidate while those effects remain unaccounted for.
  unsigned unknown=0,unknownScalar=0;
  auto openWriter=[&](bool scalar,StringRef function,StringRef site,StringRef reason,StringRef callee="") {
    if(scalar)++unknownScalar;else ++unknown;
    openWriters<<(scalar ? "scalar_fields" : "all_fields")<<'\t'<<function<<'\t'
        <<site<<'\t'<<reason<<'\t'<<callee<<'\n';
  };
  if(!module.getModuleInlineAsm().empty())openWriter(false,"@module","assembly","module_assembly");
  std::map<std::pair<unsigned,uint64_t>,ScalarHintFact> scalarHints;
  const auto &layout=module.getDataLayout();
  auto registerSlot=[&](unsigned root,uint64_t offset,unsigned bytes) -> PointerFact * {
    std::set<unsigned> active;
    auto slot=pointerField(image,root,offset,bytes,active);
    if (!slot || bytes!=layout.getPointerSize(0)) return nullptr;
    auto &fact=fields[{slot->root,slot->offset}];fact.name=slot->name;return &fact;
  };
  for (Function &function:module) {
    if (function.isDeclaration() || function.isIntrinsic()) continue;
    const auto *signature=prototype(function,image);
    DominatorTree dominance(function);
    std::set<std::tuple<unsigned,uint64_t,unsigned,std::string>> authority;
    std::set<std::tuple<Value *,unsigned,uint64_t>> summarized;
    DenseMap<const Instruction *,unsigned> indices;
    unsigned instructionIndex=0;
    for (Instruction &instruction:instructions(function)) {
      unsigned site=instructionIndex++;
      if(auto *load=dyn_cast<LoadInst>(&instruction)) {
        auto *type=load->getType();
        if(type->isPointerTy() || (type->isIntegerTy() && type->getIntegerBitWidth()<=64)) {
          auto width=layout.getTypeStoreSize(type);
          if(!width.isScalable() && width.getFixedValue() && width.getFixedValue()<=8) {
            std::set<std::pair<unsigned,uint64_t>> emitted;
            for(auto binding:loadingBindings(load->getPointerOperand(),function,signature,image,true,width.getFixedValue())) {
              if(!binding.root || binding.offset<0)continue;
              std::set<unsigned> path;
              auto field=storedField(image,binding.root,binding.offset,width.getFixedValue(),path,type->isPointerTy());
              if(!field || !btf_is_struct(image.type(field->root)) || field->name.empty() ||
                  !emitted.emplace(field->root,field->offset).second)continue;
              fieldReads<<function.getName()<<'\t'<<site<<'\t'<<field->root<<'\t'
                  <<image.name(field->root)<<'\t'<<field->name<<'\t'<<field->offset<<'\t'
                  <<width.getFixedValue()<<'\t'<<binding.unresolvedStorage<<"\t0\n";
            }
          }
        }
      }
      Value *destination=nullptr,*value=nullptr;
      unsigned bytes=0;
      std::shared_ptr<GetElementPtrInst> atomicAddress;
      StringRef decodedAtomic;
      bool conditionalWrite=false;
      std::optional<ebpfos::StoredIntegerOperation> storedOperation;
      // A lowered GS store still writes its original field. Its scalar
      // call result says nothing about the stored value; use the exact
      // footprint and preserved operand, including literal NULL.
      auto cpuWrite=ebpfos::percpuStoreFootprint(instruction,image);
      if (cpuWrite) {
        destination=cpuWrite->first;value=cpuWrite->second;bytes=cpuWrite->bytes;
        if(value)storedOperation=ebpfos::StoredIntegerOperation::Assign;
      } else if (auto source=sourceMemoryStore(instruction,image)) {
        destination=source->memory;value=source->value;bytes=source->bytes;
        storedOperation=ebpfos::StoredIntegerOperation::Assign;
      } else if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        destination=store->getPointerOperand();value=store->getValueOperand();
        storedOperation=ebpfos::StoredIntegerOperation::Assign;
      } else if (auto *exchange=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
        destination=exchange->getPointerOperand();value=exchange->getNewValOperand();
        storedOperation=ebpfos::StoredIntegerOperation::Assign;
      } else if (auto *rmw=dyn_cast<AtomicRMWInst>(&instruction)) {
        destination=rmw->getPointerOperand();value=rmw->getValOperand();
        storedOperation=ebpfos::sourceAtomicStoredOperation(*rmw);
      } else if (auto source=sourceAtomicStore(instruction,image,atomicAddress)) {
        // Use the same strict MC query as destination authority. The query
        // accepts one complete instruction, checks CPU templates and does not rewrite IR.
        destination=source->memory;bytes=source->bytes;
        value=source->conditionalValue;
        conditionalWrite=value!=nullptr;
        decodedAtomic=conditionalWrite ? "atomic_compare_exchange" : "atomic_read_modify_write";
        if(value)storedOperation=ebpfos::StoredIntegerOperation::Assign;
      } else if (auto source=sourceLockedBitStore(instruction)) {
        destination=source->memory;bytes=source->bytes;
        decodedAtomic="atomic_bit_update";
      } else if (auto *call=dyn_cast<CallBase>(&instruction)) {
        if(call->getIntrinsicID()==Intrinsic::assume) {
          // This intrinsic changes the optimizer's domain, not stored bytes.
          // Its condition/bundles are deliberately NOT imported as a fact.
          effects<<function.getName()<<'\t'<<site<<"\toptimizer_constraint\t\t\t\t0\t0\t0\n";
          continue;
        }
        if(auto *memory=dyn_cast<MemIntrinsic>(call)) {
          auto *length=dyn_cast<ConstantInt>(memory->getLength());
          if(!length || length->getValue().getActiveBits()>64) {
            openWriter(false,function.getName(),std::to_string(site),"bulk_unknown_extent");continue;
          }
          uint64_t extent=length->getZExtValue();
          if(!extent) {
            effects<<function.getName()<<'\t'<<site<<"\tzero_length_memory\t\t\t0\t0\t0\t0\n";continue;
          }
          auto bindings=loadingBindings(memory->getRawDest(),function,signature,image,true);
          bool unresolved=bindings.empty();
          // Fixed local records also feed later copies into shared state.
          // Recover their actual source fields, but retain the old unresolved
          // writer and a construction obligation for each observed field.
          bool stack=false;
          if(bindings.empty() && extent<=UINT_MAX &&
              isa<AllocaInst>(getUnderlyingObject(memory->getRawDest())))
            if(auto source=sourceStackWriter(memory->getRawDest(),extent,image)) {
              bindings.push_back(*source);stack=true;
            }
          std::set<std::pair<unsigned,uint64_t>> counted;
          std::set<std::tuple<unsigned,uint64_t,bool>> valueKinds;
          auto *fill=dyn_cast<MemSetInst>(memory);
          auto *byte=fill ? dyn_cast<ConstantInt>(fill->getValue()) : nullptr;
          for(auto binding:bindings) {
            if(!binding.root || binding.offset<0){unresolved=true;continue;}
            unresolved|=binding.unresolvedStorage;
            bool described=ebpfos::writtenObjectFields(image,binding.root,binding.offset,extent,
                [&](ebpfos::WrittenObjectField write) {
              std::set<unsigned> active;
              auto field=storedField(image,binding.root,write.offset,write.bytes,active,write.pointer);
              if(!field){unresolved=true;return;}
              bool whole=write.offset==write.writtenOffset && write.bytes==write.writtenBytes;
              bool first=counted.emplace(field->root,field->offset).second;
              effects<<function.getName()<<'\t'<<site<<'\t'
                  <<(fill ? "bulk_fill" : "bulk_copy")<<'\t'<<field->root<<'\t'<<field->offset
                  <<'\t'<<write.writtenBytes<<'\t'<<whole<<"\t1\t0\n";
              if(stack)effects<<function.getName()<<'\t'<<site<<"\tstack_construction_write\t"
                  <<field->root<<'\t'<<field->offset<<'\t'<<write.writtenBytes
                  <<'\t'<<whole<<"\t1\t0\n";
              // Repeated array instances share one field obligation. Keep
              // both partial and whole outcomes, without counting the same
              // outcome repeatedly as independent source writers.
              if(!valueKinds.emplace(field->root,field->offset,whole).second)return;
              if(write.pointer) {
                auto &fact=fields[{field->root,field->offset}];fact.name=field->name;
                if(first)++fact.writes;
                bool zero=whole && byte && byte->isZero();
                if(zero)++fact.nulls;else ++fact.maybe;
                std::string obligation=!whole ? "partial_bulk_pointer" : zero ? "null" :
                    byte ? "integer_address_not_pointee" : "bulk_value_requires_check";
                pointerWrites<<function.getName()<<'\t'<<site<<'\t'<<field->root<<'\t'
                    <<image.name(field->root)<<'\t'<<field->name<<'\t'<<field->offset<<'\t'
                    <<write.writtenBytes<<'\t'<<obligation<<"\t0\t0\n";
                if(whole && byte && !byte->isZero())++fact.integerAddresses;
                if(whole && !stack)authority.emplace(binding.root,write.offset,write.bytes,obligation);
              } else {
                auto &fact=scalarHints[{field->root,field->offset}];if(first)++fact.writes;
                std::optional<uint64_t> maximum;
                if(whole && byte && write.bytes<=8) {
                  uint64_t bits=0;
                  for(unsigned i=0;i<write.bytes;++i)bits=(bits<<8)|byte->getZExtValue();
                  maximum=bits;
                }
                if(!maximum)fact.unproved=true;
                else {
                  rememberScalarMaximum(fact,*maximum,true);
                  fact.bytewise|=write.bytes>1 && !byte->isZero();
                }
                writerBounds<<function.getName()<<'\t'<<site<<'\t'<<field->root<<'\t'
                    <<image.name(field->root)<<'\t'<<field->name<<'\t'<<field->offset<<'\t';
                if(maximum)writerBounds<<*maximum;
                writerBounds<<'\t'<<(maximum ? "bulk_fill_representation" : "unproved_bulk_value")
                    <<"\t0\t"<<unsigned(bool(maximum))<<'\t'<<write.writtenBytes<<'\n';
              }
            });
            unresolved|=!described;
          }
          if(unresolved)openWriter(false,function.getName(),std::to_string(site),"bulk_unresolved_destination_or_layout");
          continue;
        }
        bool lifetime=call->getIntrinsicID()==Intrinsic::lifetime_start ||
            call->getIntrinsicID()==Intrinsic::lifetime_end;
        if(lifetime)effects<<function.getName()<<'\t'<<site<<"\tlifetime_transition\t\t\t\t0\t1\t0\n";
        // Defined callees are traversed separately. A declaration or asm
        // can mutate pointer cells even if its returned value is scalar.
        if (ebpfos::sourceCallNeedsWriterProof(*call)) {
          auto *callee=call->getCalledFunction();
          openWriter(false,function.getName(),std::to_string(site),
              isa<InlineAsm>(call->getCalledOperand()) ? "unmodeled_assembly" :
              lifetime ? "lifetime_transition" : callee ? "declaration_memory_effect" : "indirect_memory_effect",
              callee ? callee->getName() : StringRef());
        } else if(call->isInlineAsm())
          effects<<function.getName()<<'\t'<<site<<"\tassembly_preserves_values\t\t\t\t0\t0\t0\n";
        continue;
      }
      if (!destination) continue;
      if (!bytes && value) {
        auto width=layout.getTypeStoreSize(value->getType());
        if (width.isScalable()) {openWriter(false,function.getName(),std::to_string(site),"scalable_write");continue;}
        bytes=width.getFixedValue();
      }
      // A stack instance can contain the same source fields as a published
      // object. Stock stack checks do not prove this field's construction or
      // publication phase. Retain the actual writer until that separation is
      // established, rather than silently dropping it from the image census.
      bool stack=isa<AllocaInst>(getUnderlyingObject(destination));
      std::vector<Binding> bindings;
      if (stack) {
        openWriter(false,function.getName(),std::to_string(site),"stack_construction_write");
        effects<<function.getName()<<'\t'<<site<<"\tstack_construction_write\t\t\t"
            <<bytes<<"\t0\t1\t0\n";
        auto source=sourceStackWriter(destination,bytes,image);
        if(!source)continue;
        std::set<unsigned> path;
        auto whole=storedField(image,source->root,source->offset,bytes,path,false);
        path.clear();
        if(!whole && !pointerField(image,source->root,source->offset,bytes,path))continue;
        bindings.push_back(*source);
      } else bindings=loadingBindings(destination,function,signature,image,true);
      // Optimization can spell an access with another struct's prefix layout.
      // Without an independent object binding, that GEP names a layout
      // candidate, not the field actually written. Keep its diagnostic span
      // and the unknown writer; never mix it into a declaring field's values.
      if(bindings.empty() && SourceAccesses)
        for(auto address:SourceAccesses->writes(destination,bytes)) {
          if(auto *store=dyn_cast<StoreInst>(&instruction))
            recordLoadedSources(sources,*store,site,address,image,indices);
          if(auto *base=guardedReturnLayout(destination,address.object,address.offset,instruction,dominance))
            guards<<function.getName()<<'\t'<<site<<'\t'<<address.object<<'\t'<<address.offset
                <<'\t'<<bytes<<'\t'<<instructionNumber(base,indices)<<"\t1\t0\n";
          effects<<function.getName()<<'\t'<<site<<"\tsource_aggregate_layout_candidate\t"
              <<address.object<<'\t'<<address.offset<<'\t'<<bytes<<"\t0\t1\t0\n";
          // The stored integer's branch bound is useful independently of
          // the still-unresolved destination. Keep this in the diagnostic
          // table only: do not update scalarHints, close the writer graph,
          // emit an access declaration or promote a read from this candidate.
          if(!FieldHints.empty() && value && value->getType()->isIntegerTy() &&
              bytes && bytes<=8 && storedOperation) {
            std::set<unsigned> path;
            if(auto field=storedField(image,address.object,address.offset,bytes,path,false)) {
              auto maximum=ebpfos::sourceStoredIntegerBound(value,bytes*8,
                  *storedOperation,instruction,dominance,&integerBounds.facts);
              recordIntegerBound(function,site,*field,bytes,maximum,
                  maximum && maximum->guarded ? "source_layout_candidate_source_branch" :
                  maximum ? "source_layout_candidate_integer_value" : "source_layout_candidate_unproved_value");
            }
          }
        }
      if (bindings.empty() || !bytes) {openWriter(false,function.getName(),std::to_string(site),"unbound_destination_or_extent");continue;}
      // Array instances share a declaring field. Count each source store
      // once per field, while retaining every possible destination span in
      // the diagnostic writer table. Neither table promotes a pointer.
      std::set<std::pair<unsigned,uint64_t>> counted;
      bool unknownSpan=false;
      for (auto binding:bindings) {
        unknownSpan |= binding.unresolvedStorage;
        if (!binding.root || binding.offset<0 || !bytes) { unknownSpan=true;continue; }
        auto *fact=registerSlot(binding.root,binding.offset,bytes);
        if (!fact) {
          // A scalar member cannot hold a pointer. Other regions, including
          // partial/overlapping pointer writes, still taint nullability.
          std::set<unsigned> active;
          if (!scalarLeaf(image,binding.root,binding.offset,bytes,active).reason.empty()) unknownSpan=true;
          if (!FieldHints.empty()) {
            active.clear();
            auto field=storedField(image,binding.root,binding.offset,bytes,active,false);
            if (!field)openWriter(true,function.getName(),std::to_string(site),"partial_or_unbound_scalar_field");
            else {
              if(!counted.emplace(field->root,field->offset).second)continue;
              if(stack)effects<<function.getName()<<'\t'<<site<<"\tstack_construction_write\t"
                  <<field->root<<'\t'<<field->offset<<'\t'<<bytes<<"\t1\t1\t0\n";
              if(!decodedAtomic.empty())effects<<function.getName()<<'\t'<<site<<'\t'
                  <<decodedAtomic<<'\t'<<field->root<<'\t'<<field->offset<<'\t'
                  <<bytes<<"\t1\t1\t0\n";
              auto &hint=scalarHints[{field->root,field->offset}];++hint.writes;
              auto maximum=storedOperation ? ebpfos::sourceStoredIntegerBound(value,bytes*8,
                  *storedOperation,instruction,dominance,&integerBounds.facts) :
                  std::optional<ebpfos::SourceStoredIntegerBound>{};
              if (!maximum)hint.unproved=true;
              else {
                rememberScalarMaximum(hint,maximum->maximum,maximum->exact);
                hint.guarded+=maximum->guarded;
              }
              recordIntegerBound(function,site,*field,bytes,maximum,
                  maximum ? (isa<AtomicRMWInst>(instruction) ? "atomic_new_value" :
                  isa<CallBase>(instruction) ? "decoded_store_new_value" :
                  maximum->interprocedural ? "source_call_graph" : maximum->guarded ? "source_branch" : "integer_representation") :
                  "unproved_new_stored_value");
            }
          }
          continue;
        }
        std::set<unsigned> canonicalPath;
        auto field=pointerField(image,binding.root,binding.offset,bytes,canonicalPath);
        assert(field && "registered pointer field lost its identity");
        if(stack)effects<<function.getName()<<'\t'<<site<<"\tstack_construction_write\t"
            <<field->root<<'\t'<<field->offset<<'\t'<<bytes<<"\t1\t1\t0\n";
        bool first=counted.emplace(field->root,field->offset).second;
        if (first) ++fact->writes;
        if(!decodedAtomic.empty())effects<<function.getName()<<'\t'<<site<<'\t'
            <<decodedAtomic<<'\t'<<field->root<<'\t'<<field->offset<<'\t'
            <<bytes<<"\t1\t1\t0\n";
        // Arithmetic on a pointer representation supplies no typed new
        // pointer. Retain both its actual field and unresolved value/phase;
        // destination authority is not enlarged by this observation.
        if (!value) {
          if(first)++fact->maybe;
          if(first)pointerWrites<<function.getName()<<'\t'<<site<<'\t'<<field->root<<'\t'
              <<image.name(field->root)<<'\t'<<field->name<<'\t'<<field->offset<<'\t'
              <<bytes<<"\tunproved_atomic_new_value\t0\t0\n";
          unknownSpan=true;continue;
        }
        if (postconditions || constructionCalls)if (auto *store=dyn_cast<StoreInst>(&instruction);
            store && value->getType()->isPointerTy()) {
          auto *object=getUnderlyingObject(destination);
          auto *objectArgument=dyn_cast<Argument>(object);
          auto *objectGlobal=dyn_cast<GlobalVariable>(object);
          auto *objectCall=dyn_cast<CallBase>(object);
          bool returnedObject=objectCall &&
              returnedStorageType(*objectCall,function,signature,image);
          // Field identity alone cannot merge distinct instances or loaded
          // objects. A returned source root is summarized only on its own
          // identity-preserving return edges, not on NULL failure returns.
          APInt offset(layout.getIndexTypeSizeInBits(destination->getType()),0);
          if ((objectArgument && objectArgument->getParent()==&function || objectGlobal || returnedObject) &&
              destination->stripAndAccumulateConstantOffsets(layout,offset,true)==object &&
              offset.isSignedIntN(64) &&
              summarized.emplace(object,binding.root,binding.offset).second) {
            if (postconditions) {
              auto result=ebpfos::pointerFieldResult(*store,dominance,returnedObject ? object : nullptr);
              std::string kind="unresolved",argument="";bool nonzero=false;
              if (result.value) {
                if (isa<ConstantPointerNull>(result.value))kind="null";
                else {
                  SmallPtrSet<Value *,32> active;
                  auto origin=pointerOrigin(result.value,active,layout);
                  kind=origin==PointerOrigin::Source ? "source" :
                      origin==PointerOrigin::IntegerAddress ? "integer_address" : "unknown_origin";
                  if (auto *formal=dyn_cast<Argument>(result.value))
                    argument=std::to_string(formal->getArgNo());
                  // A return fact must hold at every return, not only at the
                  // representative store or on one construction branch.
                  nonzero=result.returns && origin==PointerOrigin::Source;
                  for (Instruction *context:result.contexts)
                    nonzero &= nonzeroAtStore(result.value,*context,dominance,nonnullArguments,nonnullOptions);
                }
              }
              *postconditions<<function.getName()<<'\t'
                  <<(objectGlobal ? objectGlobal->getName() :
                      returnedObject ? StringRef("returned_object") : StringRef("argument"))<<'\t'
                  <<(objectArgument ? std::to_string(objectArgument->getArgNo()) : "")<<'\t'
                  <<binding.root<<'\t'<<binding.offset<<'\t'<<field->root<<'\t'
                  <<field->offset<<'\t'<<field->name<<'\t'<<result.returns<<'\t'
                  <<kind<<'\t'<<argument<<'\t'<<nonzero<<"\t0\tverify_exclusive_object_pointee_lifetime_all_writers_and_publication\n";
            }
            if (constructionCalls && !returnedObject)for (User *user:function.users()) {
              auto *call=dyn_cast<CallBase>(user);
              if (!call || call->getCalledFunction()!=&function)continue;
              auto result=ebpfos::imageFieldConstructionAtCall(*call,*store);
              std::string kind="unresolved";
              if (result.value) {
                if (isa<ConstantPointerNull>(result.value))kind="null";
                else {
                  SmallPtrSet<Value *,32> origins;
                  auto origin=pointerOrigin(result.value,origins,layout);
                  kind=origin==PointerOrigin::Source ? "source" :
                      origin==PointerOrigin::IntegerAddress ? "integer_address" : "unknown_origin";
                }
              }
              unsigned callsite=0;
              for (Instruction &site:instructions(*call->getFunction())) {
                if (&site==call)break;
                ++callsite;
              }
              *constructionCalls<<function.getName()<<'\t'<<call->getFunction()->getName()<<'\t'
                  <<callsite<<'\t'<<binding.root<<'\t'<<binding.offset<<'\t'<<field->root<<'\t'
                  <<field->offset<<'\t'<<field->name<<'\t'<<result.actualStorage<<'\t'
                  <<result.returns<<'\t'<<kind<<"\t0\tverify_exclusive_object_pointee_lifetime_all_writers_and_publication\n";
            }
          }
        }
        std::string obligation="maybe_null";
        if (isa<ConstantPointerNull>(value) ||
            (isa<ConstantInt>(value) && cast<ConstantInt>(value)->isZero())) {
          if (first) ++fact->nulls;
          obligation="null";
        } else {
          SmallPtrSet<Value *,32> origins;
          auto origin=pointerOrigin(value,origins,layout);
          if (origin==PointerOrigin::IntegerAddress) {
            if (first) { ++fact->maybe;++fact->integerAddresses; }
            obligation="integer_address_not_pointee";
          } else if (origin==PointerOrigin::Source &&
                     nonzeroAtStore(value,instruction,dominance,nonnullArguments,nonnullOptions)) {
            if (first) ++fact->candidates;
            obligation="verify_nonnull_pointee";
          } else {
            if (first) ++fact->maybe;
            if (origin==PointerOrigin::Unknown) obligation="unproved_pointer_origin";
          }
        }
        if(!stack)authority.emplace(binding.root,binding.offset,bytes,obligation);
        if(first)pointerWrites<<function.getName()<<'\t'<<site<<'\t'<<field->root<<'\t'
            <<image.name(field->root)<<'\t'<<field->name<<'\t'<<field->offset<<'\t'
            <<bytes<<'\t'<<obligation<<'\t'<<unsigned(conditionalWrite || isa<AtomicCmpXchgInst>(instruction))<<"\t0\n";
      }
      if (unknownSpan)openWriter(false,function.getName(),std::to_string(site),"unresolved_destination_span");
    }
    for (auto [root,offset,bytes,obligation]:authority) {
      std::set<unsigned> active;
      auto source=scalarLeaf(image,root,offset,bytes,active,true);
      active.clear();
      auto field=pointerField(image,root,offset,bytes,active);
      assert(field && "registered pointer field lost its identity");
      table<<function.getName()<<'\t'<<root<<'\t'<<offset<<'\t'<<bytes<<'\t'
           <<source.name<<'\t'<<obligation<<'\t'<<field->root<<'\t'<<field->offset
           <<'\t'<<field->name<<'\n';
    }
  }
  // Account for original global initializers, including implicit aggregate
  // zeros. Fresh allocations need separate construction/publication proof;
  // an initializer is not such a proof and never promotes a field.
  for (GlobalVariable &global:module.globals()) {
    Constant *initial=global.hasInitializer()?global.getInitializer():
        ebpfos::cpuSelectionInitializer(global);
    if (!initial) {
      // Read-only storage still needs its actual initial field values.
      openWriter(false,global.getName(),"initializer","missing_initializer");
      continue;
    }
    // A local initializer is only a possible observation when the binding
    // can be replaced or initialized externally. It cannot close the image's
    // construction proof, including when the declared storage is read-only.
    bool openBinding=global.isDeclarationForLinker() || global.isWeakForLinker() ||
        global.isInterposable() || global.isExternallyInitialized();
    if(openBinding)openWriter(false,global.getName(),"initializer","open_initializer_binding");
    unsigned root=originalGlobalType(global,image,layout,true);
    if (!root) {
      if (!global.isConstant() && !openBinding)openWriter(false,global.getName(),"initializer","unbound_initializer_type");continue;
    }
    // GS stores name the original section root and member offset. Account
    // template initializers under that same field, including initializers
    // retained when exposing the symbol; neither form promotes a read.
    uint64_t base=0;
    if (global.getSection().starts_with(".data..percpu") ||
        ebpfos::cpuSelectionSymbol(global)) {
      auto area=ebpfos::cpuAreaView(image);
      auto vars=image.find(BTF_KIND_VAR,global.getName());
      if (area && vars.size()==1) {
        auto offset=ebpfos::cpuAreaOffset(image,*area,global.getName(),
            image.type(vars[0])->type);
        if (offset) { root=area->type;base=*offset; }
      }
    }
    auto visit=[&](auto &&self,Constant *value,Type *type,uint64_t offset) -> void {
      if (type->isPointerTy()) {
        if (auto *fact=registerSlot(root,offset,layout.getPointerSize(0))) {
          ++fact->initializers;
          std::set<unsigned> path;
          auto field=pointerField(image,root,offset,layout.getPointerSize(0),path);
          assert(field);
          pointerWrites<<'@'<<global.getName()<<"\tinitializer\t"<<field->root<<'\t'
              <<image.name(field->root)<<'\t'<<field->name<<'\t'<<field->offset<<'\t'
              <<layout.getPointerSize(0)<<'\t'<<(value->isNullValue() ? "null" : "initializer_pointee_and_publication_unproved")
              <<"\t0\t0\n";
          if (value->isNullValue()) ++fact->nulls;
          else {
            ++fact->maybe; // Initializer pointee/publication proof is an L1 obligation.
            SmallPtrSet<Value *,32> origins;
            if (pointerOrigin(value,origins,layout)==PointerOrigin::IntegerAddress)
              ++fact->integerAddresses;
          }
        }
      } else if(type->isIntegerTy() && type->getIntegerBitWidth()<=64) {
        std::set<unsigned> active;
        auto bytes=layout.getTypeStoreSize(type);
        auto field=storedField(image,root,offset,bytes.getFixedValue(),active,false);
        if(!field) {
          // The source representation can contain explicit LLVM padding
          // elements. Reuse the complete object write partition: an empty
          // field set names padding only, not a partial field or union.
          bool overlapsField=false;
          bool described=ebpfos::writtenObjectFields(image,root,offset,bytes.getFixedValue(),
              [&](ebpfos::WrittenObjectField){overlapsField=true;});
          if(described && !overlapsField) {
            effects<<'@'<<global.getName()<<"\tinitializer\tpadding_initializer\t"
                   <<root<<'\t'<<offset<<'\t'<<bytes.getFixedValue()<<"\t0\t0\t0\n";
            return;
          }
          effects<<'@'<<global.getName()<<"\tinitializer\tunresolved_scalar_initializer\t"
                 <<root<<'\t'<<offset<<'\t'<<bytes.getFixedValue()<<"\t0\t1\t0\n";
          openWriter(true,global.getName(),"initializer","partial_or_unbound_scalar_initializer");return;
        }
        auto &hint=scalarHints[{field->root,field->offset}];++hint.initializers;
        auto *integer=dyn_cast<ConstantInt>(value);
        if(integer)rememberScalarMaximum(hint,integer->getZExtValue(),true);
        else hint.unproved=true;
        writerBounds<<'@'<<global.getName()<<"\tinitializer\t"<<field->root<<'\t'
            <<image.name(field->root)<<'\t'<<field->name<<'\t'<<field->offset<<'\t';
        if(integer)writerBounds<<integer->getZExtValue();
        writerBounds<<'\t'<<(integer ? "integer_initializer" : "unproved_initializer")
            <<"\t0\t"<<unsigned(integer!=nullptr)<<'\t'<<bytes.getFixedValue()<<'\n';
      } else if (auto *record=dyn_cast<StructType>(type)) {
        if (record->isOpaque()) return;
        const auto *positions=layout.getStructLayout(record);
        for (unsigned i=0;i<record->getNumElements();++i)
          if (auto *element=value->getAggregateElement(i))
            self(self,element,record->getElementType(i),offset+positions->getElementOffset(i));
      } else if (auto *array=dyn_cast<ArrayType>(type)) {
        auto bytes=layout.getTypeAllocSize(array->getElementType());
        if (bytes.isScalable()) {openWriter(false,global.getName(),"initializer","scalable_initializer");return;}
        for (unsigned i=0;i<array->getNumElements();++i)
          if (auto *element=value->getAggregateElement(i))
            self(self,element,array->getElementType(),offset+i*bytes.getFixedValue());
      }
    };
    visit(visit,initial,global.getValueType(),base);
  }
  facts<<"btf_id\ttype\tfield\toffset\twrites\tnulls\tmaybe\tnonnull_candidates\tinitializers\tunknown_writers\tcandidate_nonnull\teffective_nullable\tproof_obligation\tinteger_addresses\n";
  for (const auto &[key,fact]:fields) {
    auto [root,offset]=key;
    bool candidate=fact.writes && !fact.nulls && !fact.maybe && !unknown;
    facts<<root<<'\t'<<image.name(root)<<'\t'<<fact.name<<'\t'<<offset<<'\t'
         <<fact.writes<<'\t'<<fact.nulls<<'\t'<<fact.maybe<<'\t'<<fact.candidates<<'\t'
         <<fact.initializers<<'\t'<<unknown<<'\t'<<candidate
         <<"\t1\tverify_all_writers_and_construction_publication\t"<<fact.integerAddresses<<'\n';
  }
  if (!FieldHints.empty()) {
    for(auto &[key,fact]:scalarHints)if(fact.bytewise)fact.maximum=fact.byteMaximum;
    raw_fd_ostream bounds(WriterBounds+".fields.tsv",ec);
    if(ec){errs()<<ec.message()<<'\n';return 1;}
    bounds<<"btf_id\ttype\toffset\twrites\tinitializers\tsource_guarded_writes\tmaximum\tunproved_value\tunknown_writers\tunknown_scalar_spans\twriter_graph_closed\tread_promotion\tbytewise_bound\n";
    for(const auto &[key,fact]:scalarHints) {
      auto [root,offset]=key;
      bounds<<root<<'\t'<<image.name(root)<<'\t'<<offset<<'\t'<<fact.writes<<'\t'
          <<fact.initializers<<'\t'<<fact.guarded<<'\t';
      if(!fact.unproved)bounds<<fact.maximum;
      bounds<<'\t'<<fact.unproved<<'\t'<<unknown<<'\t'<<unknownScalar<<'\t'
          <<(CompleteImage && !unknown && !unknownScalar)<<"\t0\t"<<fact.bytewise<<'\n';
    }
    raw_fd_ostream output(FieldHints,ec);
    if (ec) {errs()<<ec.message()<<'\n';return 1;}
    ebpfos::GeneratedFieldHints hints;
    for (const auto &[key,fact]:fields) {
      auto [root,offset]=key;
      // A scoped slice cannot close a whole-image field writer graph. Even a
      // closed nonzero-address candidate still needs pointee/lifetime and
      // phase checks; the generated record never promotes a read itself.
      if (CompleteImage && fact.writes && !fact.nulls && !fact.maybe && !unknown)
        hints.add(root,offset,"nonnull",1,fact.writes,unknown,true,
            "all_source_writers_nonzero_address_pending_typed_store_and_phase_checks");
    }
    // Record source qualifiers on all fields, including scalar-qualified
    // storage not selected by the pointer-writer census. Do not walk through
    // nested records here: their own field identities are emitted separately.
    for (unsigned id=1;id<btf__type_cnt(image.data);++id) {
      const auto *record=image.type(id);
      if (!btf_is_struct(record))continue;
      for (unsigned i=0;i<btf_vlen(record);++i) {
        if (btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8)continue;
        auto offset=btf_member_bit_offset(record,i)/8;
        auto fact=fields.find({id,offset});
        hints.annotations(image,id,offset,btf_members(record)[i].type,
            fact==fields.end()?0:fact->second.writes,unknown);
      }
    }
    if (CompleteImage && !unknown && !unknownScalar)
      for (const auto &[key,fact]:scalarHints) {
        if (fact.unproved || !fact.writes)continue;
        auto [root,offset]=key;
        // Initializers and phase transitions remain explicit obligations:
        // this is a proposed bound on every observed post-init source write.
        hints.add(root,offset,"unsigned_max="+std::to_string(fact.maximum),1,
            fact.writes,0,true,fact.bytewise ?
                "all_source_byte_writes_pending_initialization_and_store_checks" : fact.guarded ?
                "all_source_integer_writers_with_branch_guards_pending_initialization_and_store_checks" :
                "all_source_integer_writers_pending_initialization_and_store_checks");
      }
    hints.write(output,image);
  }
  outs()<<"POINTER_FIELD_FACTS fields="<<fields.size()<<" unknown_writers="<<unknown
        <<" read_promotions=0\n";
  return 0;
}
// Batch the same diagnostic, not a second analysis implementation. Each
// child owns one LLVM context; all source units come from the build's active
// frontend manifest rather than a directory walk over stale cached units.
static int sourceBatch(StringRef executable) {
  auto buffer=MemoryBuffer::getFile(NativeManifest);
  if(!buffer){errs()<<buffer.getError().message()<<'\n';return 1;}
  auto document=json::parse((*buffer)->getBuffer());
  if(!document){errs()<<toString(document.takeError())<<'\n';return 1;}
  auto *root=document->getAsObject();
  auto *capture=root ? root->getObject("native_inline_inputs"):nullptr;
  auto *frontend=capture ? capture->getArray("frontend"):nullptr;
  if(!frontend){errs()<<"Native build has no frontend input records\n";return 1;}
  std::error_code error=sys::fs::create_directories(BatchOutput);
  if(error){errs()<<error.message()<<'\n';return 1;}
  auto optimizer=sys::findProgramByName("opt-18");
  if(!optimizer){errs()<<optimizer.getError().message()<<'\n';return 1;}
  SmallString<256> statusPath(BatchOutput);sys::path::append(statusPath,"status.tsv");
  raw_fd_ostream status(statusPath,error);
  if(error){errs()<<error.message()<<'\n';return 1;}
  status<<"object\tsymbol_prefix\tinput\toptimizer_rc\tanalysis_rc\tseconds\terror\n";
  std::mutex outputMutex;std::atomic<unsigned> failures{0};
  ThreadPool pool(hardware_concurrency(BatchJobs));
  for(const auto &record:*frontend) {
    auto *entry=record.getAsObject();
    std::string object=entry ? entry->getString("object").value_or("").str():"";
    std::string input=entry ? entry->getString("input").value_or("").str():"";
    std::string prefix=entry ? entry->getString("symbol_prefix").value_or("").str():"";
    pool.async([&,object,input,prefix] {
      auto begin=std::chrono::steady_clock::now();
      SmallString<256> folder(BatchOutput);sys::path::append(folder,object);
      sys::path::replace_extension(folder,"");
      std::error_code ec=sys::fs::create_directories(folder);
      std::string message=ec ? ec.message():"";
      int optimized=-1,analyzed=-1;
      auto path=[&](StringRef name) {SmallString<256> value(folder);sys::path::append(value,name);return value.str().str();};
      auto execute=[&](const std::vector<std::string> &command,StringRef out,StringRef err) {
        SmallVector<StringRef,32> arguments;
        for(const auto &argument:command)arguments.push_back(argument);
        std::optional<StringRef> redirects[]={StringRef(""),out,err};
        return sys::ExecuteAndWait(arguments.front(),arguments,std::nullopt,redirects,
                                  0,0,&message);
      };
      if(!ec && !input.empty()) {
        optimized=execute({*optimizer,"-passes=function(mem2reg)",input,"-o",path("source.bc")},
                          path("optimizer.stdout"),path("optimizer.stderr"));
        if(!optimized) {
          std::vector<std::string> command={executable.str(),"--input",path("source.bc"),"--btf",Image,
              "--table",path("writes.tsv"),"--report",path("report.tsv"),
              "--pointer-table",path("pointer-writes.tsv"),"--nullability",path("nullability.tsv"),
              "--field-hints",path("field-hints.tsv"),"--writer-bounds",path("writer-bounds.tsv"),
              "--writer-effects",path("writer-effects.tsv"),"--argument-bounds",path("argument-bounds.tsv")};
          analyzed=execute(command,path("stdout.txt"),path("stderr.txt"));
        }
      }
      if(optimized || analyzed)++failures;
      double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
      std::lock_guard<std::mutex> lock(outputMutex);
      status<<object<<'\t'<<prefix<<'\t'<<input<<'\t'<<optimized<<'\t'<<analyzed<<'\t'
            <<seconds<<'\t'<<json::Value(message)<<'\n';status.flush();
    });
  }
  pool.wait();
  outs()<<"SOURCE_WRITER_BATCH inputs="<<frontend->size()<<" failed="<<failures.load()
        <<" complete_image=0 read_promotions=0\n";
  return failures ? 1:0;
}

int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  if(!NativeManifest.empty())
    return sourceBatch(sys::fs::getMainExecutable(argv[0],reinterpret_cast<void *>(&sourceBatch)));
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(Input,error,context);
  if (!module) { error.print(argv[0],errs()); return 1; }
  ebpfos::ImageTypes storage(Image.c_str(),module->getDataLayout());
  StorageTypes=&storage;
  const auto &image=storage.image;
  SourceAccesses=std::make_unique<ebpfos::SourceAccessStorage>(*module,storage,
      [&](Type *type,unsigned id){return x86_effects::matchesStorage(storage,type,id);});
  if (!image.data) { errs()<<image.error<<'\n'; return 1; }
  // Keep original IDs: deduplication would renumber the kernel's types.
  if (btf__pointer_size(image.data)!=module->getDataLayout().getPointerSize(0)) {
    errs()<<"source BTF/IR pointer sizes differ\n"; return 1;
  }
  if(!ReturnLayouts.empty()) {
    std::error_code error;
    raw_fd_ostream diagnostic(ReturnLayouts,error);
    if(error){errs()<<error.message()<<'\n';return 1;}
    diagnostic<<"function\trecord\tbtf_id\tmember\treturn_storage\tobject_layout\t"
                "source_offset_bits\tnative_offset_bits\tsource_size_bits\tnative_size_bits\t"
                "member_name_equal\tmember_type_layout\tnative_declaration_tags\n";
    for(Function &function:*module) {
      if(!function.getReturnType()->isPointerTy())continue;
      auto *scope=function.getSubprogram();
      auto *signature=scope ? scope->getType():nullptr;
      if(!signature || !signature->getTypeArray().size())continue;
      auto *pointer=dyn_cast_or_null<DIDerivedType>(signature->getTypeArray()[0]);
      if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type)continue;
      DIType *pointee=pointer->getBaseType();
      SmallPtrSet<DIType *,8> aliases;
      while(auto *alias=dyn_cast_or_null<DIDerivedType>(pointee)) {
        if(!aliases.insert(alias).second)break;
        pointee=alias->getBaseType();
      }
      auto *record=dyn_cast_or_null<DICompositeType>(pointee);
      if(!record || record->getTag()!=dwarf::DW_TAG_structure_type)continue;
      unsigned result=ebpfos::sourceReturnStorage(function,storage,true);
      for(unsigned id:image.find(BTF_KIND_STRUCT,record->getName())) {
        bool complete=ebpfos::objectParameterLayout(storage,id,record);
        diagnostic<<function.getName()<<'\t'<<record->getName()<<'\t'<<id
                  <<"\t<record>\t"<<result<<'\t'<<complete
                  <<"\t\t\t"<<record->getSizeInBits()<<'\t'<<uint64_t(image.type(id)->size)*8
                  <<"\t\t\t"<<storage.declarationTags.count(id)<<'\n';
        unsigned index=0;
        for(auto *element:record->getElements()) {
          auto *member=dyn_cast<DIDerivedType>(element);
          if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember())continue;
          if(index>=btf_vlen(image.type(id)))break;
          auto field=btf_members(image.type(id))[index];
          unsigned bits=btf_member_bitfield_size(image.type(id),index);
          int64_t bytes=btf__resolve_size(image.data,field.type);
          bool layout=ebpfos::objectParameterLayout(storage,field.type,member->getBaseType(),
              btf_is_ptr(image.type(image.strip(field.type,false))),false);
          diagnostic<<function.getName()<<'\t'<<record->getName()<<'\t'<<id<<'\t'
                    <<member->getName()<<'\t'<<result<<'\t'<<complete<<'\t'
                    <<member->getOffsetInBits()<<'\t'<<btf_member_bit_offset(image.type(id),index)<<'\t'
                    <<member->getSizeInBits()<<'\t'<<(bits ? int64_t(bits):bytes<0 ? -1:bytes*8)<<'\t'
                    <<(member->getName()==btf__name_by_offset(image.data,field.name_off))<<'\t'
                    <<layout<<'\t'<<storage.declarationTags.count(id)<<'\n';
          ++index;
        }
      }
    }
  }
  x86_effects::sourceStorageRoots(*module,storage,OriginalStorageRoots,true);
  // Source tables precede lowering. Reuse the same checked symbol/initializer
  // binding that permits a native typed producer, without changing operations.
  x86_effects::bindCpuSymbols(*module,Image.c_str());
  if (int result=pointerFacts(*module,image)) return result;
  std::error_code ec;
  raw_fd_ostream table(Table,ec);
  if (ec) { errs()<<ec.message()<<'\n'; return 1; }
  raw_fd_ostream report(Report,ec);
  if (ec) { errs()<<ec.message()<<'\n'; return 1; }
  std::unique_ptr<raw_fd_ostream> loadTable;
  if (!LoadTable.empty()) {
    loadTable=std::make_unique<raw_fd_ostream>(LoadTable,ec);
    if (ec) { errs()<<ec.message()<<'\n';return 1; }
    *loadTable<<"function\tbtf_id\toffset\tsize\n";
  }
  std::unique_ptr<raw_fd_ostream> writeTypes;
  if(!WriteTypes.empty()) {
    writeTypes=std::make_unique<raw_fd_ostream>(WriteTypes,ec);
    if(ec) {errs()<<ec.message()<<'\n';return 1;}
    *writeTypes<<"function\tinstruction\tbtf_id\ttype\tsource\n";
  }
  table<<"function\tbtf_id\toffset\tsize\n";
  report<<"id\tfunction\tsite\torigin\targument\tbtf_id\ttype\toffset\tsize\tvolatile\tatomic\tstatus\tfield_or_reason\n";
  unsigned functions=0,sites=0,fields=0,globals=0,stack=0,unresolved=0;
  std::set<std::string> fieldFunctions;
  for (Function &function:*module) {
    if (function.isDeclaration() || function.isIntrinsic()) continue;
    unsigned id=functions++,site=0,instructionIndex=0;
    auto *signature=prototype(function,image);
    std::set<std::tuple<unsigned,uint64_t,unsigned>> declarations;
    std::set<std::tuple<unsigned,uint64_t,unsigned>> loadDeclarations;
    for (Instruction &instruction:instructions(function)) {
      ++instructionIndex;
      // The existing MC decoder describes a source BTS/BTR/BTC without
      // lowering it. Register indices address signed bit strings; immediate
      // indices wrap inside one word. Name only scalar native word slots,
      // leaving actual indices and effects to the unchanged verifier.
      if(loadTable)if(auto *call=dyn_cast<CallInst>(&instruction))
        if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand()))
          if(auto bit=asm_lifter::decodeBitUpdate(call,assembly,false)) {
            bool scalarOperand=false;
            for(unsigned n=0;n<call->arg_size();++n)
              if(call->getArgOperand(n)==bit->memory) {
                auto *element=call->getParamElementType(n);
                scalarOperand|=element && element->isIntegerTy(bit->bits);
              }
            if(scalarOperand)for(auto binding:loadingBindings(bit->memory,function,signature,image)) {
              if(!binding.root || binding.offset<0 || !btf_is_struct(image.type(binding.root)))continue;
              unsigned bytes=bit->bits/8;uint64_t words=0;
              auto matchesWords=[&](unsigned id) {
                auto *array=btf_array(image.type(id));auto *element=image.type(image.strip(array->type));
                if(!element || !btf_is_int(element) || element->size!=bytes ||
                    btf_int_offset(element) || btf_int_bits(element)!=bit->bits || !array->nelems)return false;
                words=array->nelems;return true;
              };
              std::set<unsigned> path;
              nativeArrayAt(image,binding.root,binding.offset,matchesWords,path);
              uint64_t begin=0,end=words ? words:1;
              if(auto *index=dyn_cast_or_null<ConstantInt>(bit->index)) {
                auto word=index->getValue().ashr(bit->bits==64?6:5);
                if(word.isNegative() || word.getZExtValue()>=end)continue;
                begin=word.getZExtValue();end=begin+1;
              } else if(!bit->index)end=1;
              for(uint64_t word=begin;word<end;++word) {
                uint64_t delta,offset;
                if(__builtin_mul_overflow(word,uint64_t(bytes),&delta) ||
                    __builtin_add_overflow(uint64_t(binding.offset),delta,&offset))continue;
                path.clear();auto leaf=scalarLeaf(image,binding.root,offset,bytes,path);
                if(leaf.reason.empty())loadDeclarations.emplace(binding.loadRoot(),offset,bytes);
              }
            }
          }
      Value *destination=nullptr,*value=nullptr;
      std::shared_ptr<GetElementPtrInst> cpuAddress,atomicAddress;
      bool atomic=false,isVolatile=false;unsigned sourceBytes=0;
      if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        destination=store->getPointerOperand();value=store->getValueOperand();
        atomic=store->isAtomic();isVolatile=store->isVolatile();
      } else if (auto *rmw=dyn_cast<AtomicRMWInst>(&instruction)) {
        destination=rmw->getPointerOperand();value=rmw->getValOperand();atomic=true;isVolatile=rmw->isVolatile();
      } else if (auto *exchange=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
        destination=exchange->getPointerOperand();value=exchange->getNewValOperand();atomic=true;isVolatile=exchange->isVolatile();
      } else if (auto *transfer=dyn_cast<MemIntrinsic>(&instruction)) destination=transfer->getRawDest();
      else if (auto store=ebpfos::percpuStoreFootprint(instruction,image)) {
        destination=store->first;value=store->second;sourceBytes=store->bytes;isVolatile=true;
        cpuAddress=store->address;
      } else if (auto source=sourceMemoryStore(instruction,image)) {
        destination=source->memory;value=source->value;sourceBytes=source->bytes;isVolatile=true;
      } else if(auto source=sourceLockedBitStore(instruction)) {
        destination=source->memory;sourceBytes=source->bytes;atomic=true;isVolatile=true;
      } else if(auto source=sourceAtomicStore(instruction,image,atomicAddress)) {
        destination=source->memory;sourceBytes=source->bytes;
        atomic=source->locked;
        auto *assembly=cast<InlineAsm>(cast<CallInst>(&instruction)->getCalledOperand());
        isVolatile=assembly->hasSideEffects();
      } else if (auto bits=ebpfos::lockedBitsFootprint(instruction,image)) {
        destination=bits->address;value=bits->mask;sourceBytes=bits->bytes;
        atomic=true;isVolatile=true;
      } else if (auto operation=ebpfos::atomicMemoryFootprint(instruction,image)) {
        destination=operation->address;value=operation->value;sourceBytes=operation->bytes;
        atomic=true;isVolatile=true;
      }
      if (!destination) {
        if(writeTypes && instruction.mayWriteToMemory())
          *writeTypes<<function.getName()<<'\t'<<instructionIndex
              <<"\t0\t\tcallee_or_opaque_effect\n";
        continue;
      }
      if(writeTypes) {
        std::map<unsigned,std::string> roots;
        // Source GEP/debug layouts do not require a fixed offset or a BPF
        // word-sized store. Existing bindings add declared argument/global,
        // loaded-pointee and per-CPU views. Neither analysis supplies pointer
        // trust, index bounds, stored-value facts or field permissions.
        for(unsigned root:SourceAccesses->writeTypes(destination))
          roots.emplace(root,"source_layout");
        uint64_t writeBytes=sourceBytes;
        if(!writeBytes && value) {
          TypeSize width=module->getDataLayout().getTypeStoreSize(value->getType());
          if(!width.isScalable())writeBytes=width.getFixedValue();
        }
        if(auto *memory=dyn_cast<MemIntrinsic>(&instruction))
          if(auto *length=dyn_cast<ConstantInt>(memory->getLength());length && length->getValue().isIntN(64))
            writeBytes=length->getZExtValue();
        for(auto binding:loadingBindings(destination,function,signature,image,true))
          if(binding.root && binding.offset>=0) {
            auto *type=image.type(binding.root);
            // A pointer to an embedded member is not the enclosing write
            // type. Fixed byte offsets outside that leading object do not
            // establish authority over either type; retain them unresolved.
            if(type && btf_is_struct(type) && uint64_t(binding.offset)<type->size &&
                writeBytes<=type->size-uint64_t(binding.offset))
              roots.emplace(binding.loadRoot(),binding.origin);
          }
        if(roots.empty())
          *writeTypes<<function.getName()<<'\t'<<instructionIndex<<"\t0\t\tunresolved\n";
        for(const auto &[root,source]:roots)
          *writeTypes<<function.getName()<<'\t'<<instructionIndex<<'\t'<<root<<'\t'
              <<image.name(root)<<'\t'<<source<<'\n';
      }
      // A fixed source zero-fill writes its complete span. Name only the
      // scalar bytes and whole pointer cells in that span; L1 still checks
      // the actual store's value, nullability, type and lifetime. Padding and
      // pointer overlays receive no ordinary scalar authority. No memset IR changes.
      if(loadTable)if(auto *set=dyn_cast<MemSetInst>(&instruction)) {
        auto *fill=dyn_cast<ConstantInt>(set->getValue());
        auto *length=dyn_cast<ConstantInt>(set->getLength());
        if(fill && fill->isZero() && length && length->getValue().isIntN(32))
          for(auto binding:loadingBindings(destination,function,signature,image)) {
            auto *object=image.type(binding.root);uint64_t count=length->getZExtValue();
            if(!object || !btf_is_struct(object) || binding.offset<0 ||
                uint64_t(binding.offset)>object->size || count>object->size-binding.offset)continue;
            uint64_t offset=0;
            while(offset<count) {
              unsigned accepted=0;
              for(unsigned width:{8U,4U,2U,1U}) {
                if(width>count-offset)continue;
                std::set<unsigned> active;
                bool scalar=ebpfos::scalarWriteRegion(image,binding.root,binding.offset+offset,width,active);
                active.clear();
                auto pointer=scalarLeaf(image,binding.root,binding.offset+offset,width,active,true);
                if(scalar || (width==module->getDataLayout().getPointerSize(0) && pointer.reason.empty())) {
                  accepted=width;break;
                }
              }
              if(accepted)loadDeclarations.emplace(binding.loadRoot(),binding.offset+offset,accepted);
              offset+=accepted ? accepted : 1;
            }
          }
      }
      // Both fixed copies and literal-zero fills write the complete source
      // representation. Preserve each possible BPF-width partition of that
      // exact span, including source-written padding. No value fact follows;
      // partial pointer slots in any union alternative still refuse, and
      // every actual store keeps the verifier's type/lifetime checks.
      if(loadTable)if(auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
        auto *set=dyn_cast<MemSetInst>(memory);
        auto *fill=set ? dyn_cast<ConstantInt>(set->getValue()) : nullptr;
        auto *length=dyn_cast<ConstantInt>(memory->getLength());
        bool representation=isa<MemTransferInst>(memory) || (fill && fill->isZero());
        if(representation && length && length->getValue().isIntN(32))
          for(auto binding:loadingBindings(destination,function,signature,image)) {
            auto *object=image.type(binding.root);uint64_t count=length->getZExtValue();
            if(!object || !btf_is_struct(object) || binding.offset<0 ||
                uint64_t(binding.offset)>object->size || count>object->size-binding.offset)continue;
            for(unsigned width:{8U,4U,2U,1U})
              for(uint64_t at=0;at+width<=count;at+=width) {
                std::set<unsigned> active;
                if(ebpfos::bulkWriteRegion(image,binding.root,binding.offset+at,width,active))
                  loadDeclarations.emplace(binding.loadRoot(),binding.offset+at,width);
              }
          }
      }
      // LLVM can combine adjacent source u64 stores into one fixed vector.
      // BPF emits its lanes as ordinary 64-bit stores. Preserve every lane's
      // destination authority without inventing stored-value facts.
      auto *vector=value ? dyn_cast<FixedVectorType>(value->getType()):nullptr;
      if (!vector || !vector->getElementType()->isIntegerTy(64) || atomic)vector=nullptr;
      Value *originalDestination=destination;
      for (unsigned lane=0,lanes=vector?vector->getNumElements():1;lane<lanes;++lane) {
      std::unique_ptr<GetElementPtrInst> laneAddress;
      if (vector) {
        laneAddress.reset(GetElementPtrInst::Create(Type::getInt8Ty(module->getContext()),
            originalDestination,ConstantInt::get(Type::getInt64Ty(module->getContext()),uint64_t(lane)*8)));
        destination=laneAddress.get();value=nullptr;sourceBytes=8;
      }
      unsigned bytes=0,root=0;int argument=-1;int64_t offset=0;
      std::string origin="unknown",status="unresolved",detail="unknown_pointer",typeName;
      TypeSize width=value?module->getDataLayout().getTypeStoreSize(value->getType()):TypeSize::getFixed(0);
      if (!width.isScalable() && width.getFixedValue()<=8) bytes=width.getFixedValue();
      if (sourceBytes) bytes=sourceBytes;
      // The loading table describes destinations, not stored-value facts.
      // A pointer-typed or integer-representation store may name a pointer
      // field, but L1 still checks its actual value, lifetime and nullability.
      // Partial pointers and pointer overlays retain their refusals. Scalar
      // overlays and bitfield RMWs use their separate checked source views.
      if (loadTable && bytes && (sourceBytes || (value &&
          (value->getType()->isIntegerTy() || value->getType()->isPointerTy()))) &&
          !isa<AllocaInst>(getUnderlyingObject(destination))) {
        auto bindings=loadingBindings(destination,function,signature,image,false,bytes);
        auto embedded=embeddedWriterBindings(destination,function,signature,image,bytes);
        bindings.insert(bindings.end(),embedded.begin(),embedded.end());
        for (auto binding:bindings) {
          if (binding.root && binding.offset>=0 && btf_is_struct(image.type(binding.root))) {
          std::set<unsigned> active;
          auto scalar=scalarLeaf(image,binding.root,binding.offset,bytes,active);
          active.clear();
          auto pointer=scalarLeaf(image,binding.root,binding.offset,bytes,active,true);
          active.clear();
          // Source stores can span scalar array cells or a scalar window
          // common to every union alternative.
          // Keep this extension in the load-time destination table only:
          // ordinary writer facts and instruction-width lowering stay exact.
          bool storage=ebpfos::scalarWriteRegion(image,binding.root,binding.offset,bytes,active,true,true);
          auto *sourceStore=dyn_cast<StoreInst>(&instruction);
          if(sourceStore && !sourceStore->isAtomic()) {
            if(value->getType()->isIntegerTy()) {
              active.clear();
              storage |= ebpfos::scalarTailWriteRegion(image,binding.root,binding.offset,bytes,active);
            }
            // A union representation is not a field-value/phase proof. Name
            // only this original store; preserve the kernel's exact
            // union walk and all typed-store checks, including refusals.
            if(value->getType()->isIntegerTy() ||
                (value->getType()->isPointerTy() &&
                 value->getType()->getPointerAddressSpace()==0 &&
                 bytes==module->getDataLayout().getPointerSize(0)))
              storage |= ebpfos::unionRepresentationWrite(image,binding.root,binding.offset,bytes);
          }
          bool preserved=sourceStore && source_writes::maskedBitFields(
              image.data,binding.root,binding.offset,*sourceStore).has_value();
          if (scalar.reason.empty() || storage || preserved || (pointer.reason.empty() && bytes==module->getDataLayout().getPointerSize(0)))
            loadDeclarations.emplace(binding.loadRoot(),binding.offset,bytes);
          }
        }
      }
      if (isa<AllocaInst>(getUnderlyingObject(destination))) {
        origin="stack";status="stack";detail="upstream_allocation_checks";++stack;
      } else if (destination->getType()->getPointerAddressSpace()!=0) detail="address_space";
      else if ((!sourceBytes && (!value || !value->getType()->isIntegerTy())) || !bytes)
        detail="non_scalar_or_intrinsic";
      else {
        SmallPtrSet<Value *,32> path;
        auto binding=pointerBinding(destination,function,signature,image,path);
        // One report row can describe several instances of the same field.
        // Require all incoming addresses to agree on the source coordinate.
        // Keep the load declarations and pointer facts independent of this report.
        if (!binding.root && binding.reason=="unknown_pointer" &&
            isa<SelectInst,PHINode>(getUnderlyingObject(destination))) {
          auto choices=loadingBindingsImpl(destination,function,signature,image,true,path);
          if (!choices.empty()) {
            const auto &first=choices.front();
            // A shared layout alone cannot identify a returned allocation,
            // indirect pointer or global. Keep those joins unresolved.
            if ((first.origin=="argument" || first.origin=="percpu_object") &&
                llvm::all_of(choices,[&](const Binding &other) {
                  return other.root==first.root && other.loadRoot()==first.loadRoot() &&
                         other.offset==first.offset && other.origin==first.origin &&
                         other.argument==first.argument;
                }))
              binding=first;
          }
        }
        root=binding.root;origin=binding.origin;argument=binding.argument;
        offset=binding.offset;detail=binding.reason;
        if (root) {
          typeName=image.name(root);
          std::set<unsigned> active;
          auto leaf=scalarLeaf(image,root,uint64_t(offset),bytes,active);
          detail=leaf.reason.empty()?leaf.name:leaf.reason;
          // The L1 hook grants only fields of typed struct pointers. Global
          // map storage is kept distinct and still checked by the stock checker.
          if (leaf.reason.empty() && (origin=="global" || btf_is_struct(image.type(root)))) {
            status=origin=="global"?"global":"field";
            if (status=="field") { declarations.emplace(root,offset,bytes);++fields; }
            else ++globals;
          } else if (leaf.reason.empty()) detail="non_struct_argument";
        }
      }
      if (status=="unresolved") ++unresolved;
      report<<id<<'\t'<<function.getName()<<'\t'<<site++<<'\t'<<origin<<'\t'<<argument
            <<'\t'<<root<<'\t'<<typeName<<'\t'<<offset<<'\t'<<bytes<<'\t'
            <<isVolatile<<'\t'<<atomic<<'\t'<<status<<'\t'<<detail<<'\n';
      ++sites;
      }
    }
    if (!declarations.empty()) fieldFunctions.insert(function.getName().str());
    for (auto [root,offset,bytes]:declarations)
      table<<function.getName()<<'\t'<<root<<'\t'<<offset<<'\t'<<bytes<<'\n';
    if (loadTable) {
      ebpfos::scalarStoreAuthorityWidths(image,loadDeclarations);
      for (auto [root,offset,bytes]:loadDeclarations)
        *loadTable<<function.getName()<<'\t'<<root<<'\t'<<offset<<'\t'<<bytes<<'\n';
    }
  }
  outs()<<"FIELD_WRITE_TABLE functions="<<functions<<" sites="<<sites<<" field_sites="<<fields
        <<" global_sites="<<globals<<" stack_sites="<<stack<<" unresolved="<<unresolved
        <<" functions_with_fields="<<fieldFunctions.size()<<'\n';
}
