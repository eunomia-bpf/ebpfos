// SPDX-License-Identifier: GPL-2.0-only
// Live Linux globals are imports, not copies in BPF data maps. Emit their
// actual source types through LLVM's BTF emitter before BPF code generation.
#include "route_btf.h"
#include "whole_kernel/native_storage_debug.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Operator.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <fstream>
using namespace llvm;
namespace {
// An ELF address symbol has no object type or allocation extent. Binding its
// value supplies a scalar address, never BTF pointer authority for a load.
// Real objects (including zero-sized STT_OBJECT symbols) remain typed imports.
static std::map<std::string,uint64_t> addressSymbols(const char *path) {
  std::map<std::string,uint64_t> result;
  auto image=object::ObjectFile::createObjectFile(path);
  if (!image) {consumeError(image.takeError());return result;}
  auto *elf=dyn_cast<object::ELFObjectFileBase>(image->getBinary());
  if (!elf || (elf->getEType()!=ELF::ET_EXEC && elf->getEType()!=ELF::ET_DYN)) return result;
  for (const auto &symbol:elf->symbols()) {
    object::ELFSymbolRef entry(symbol);
    if (entry.getELFType()!=ELF::STT_NOTYPE || entry.getSize() ||
        entry.getBinding()!=ELF::STB_GLOBAL) continue;
    auto name=symbol.getName();auto address=symbol.getAddress();auto section=symbol.getSection();
    if (!name || !address || !section) {
      if (!name) consumeError(name.takeError());
      if (!address) consumeError(address.takeError());
      if (!section) consumeError(section.takeError());
      continue;
    }
    if (*section==elf->section_end() ||
        !(object::ELFSectionRef(**section).getFlags()&ELF::SHF_ALLOC)) continue;
    result.emplace(name->str(),*address);
  }
  return result;
}
// An immutable integer table whose address is used only to load its values
// has no live storage or pointer identity contract. Retain the source table
// as ordinary verifier-visible constant data, not a missing native BTF VAR.
static bool integerStorage(Type *type) {
  if (type->isIntegerTy()) return true;
  if (auto *array=dyn_cast<ArrayType>(type)) return integerStorage(array->getElementType());
  return false;
}
static bool loadsOnly(Value *address, SmallPtrSetImpl<Value *> &seen) {
  if (!seen.insert(address).second) return true;
  for (User *user:address->users()) {
    if (auto *load=dyn_cast<LoadInst>(user)) {
      if (load->getPointerOperand()!=address || load->isVolatile() || load->isAtomic() ||
          !integerStorage(load->getType())) return false;
      continue;
    }
    if (isa<GEPOperator>(user) || isa<BitCastOperator>(user)) {
      if (!loadsOnly(user,seen)) return false;
      continue;
    }
    return false;
  }
  return true;
}
class StorageTypes {
  DIBuilder &debug;
  DIFile *file;
  const DataLayout &layout;
  ebpfos::NativeStorageDebug &source;
  DenseMap<Type *, DIType *> cache;
public:
  StorageTypes(DIBuilder &d, DIFile *f, const DataLayout &l,ebpfos::NativeStorageDebug &s)
      : debug(d), file(f), layout(l),source(s) {}
  // Only assembler/linker symbols lacking source debug information use this
  // storage description. Never invent an erased pointee for an opaque ptr.
  DIType *get(Type *type) {
    if (auto *found=cache.lookup(type)) return found;
    if (!type->isSized()) report_fatal_error("native_global_unsized_storage");
    uint64_t bits=layout.getTypeAllocSizeInBits(type).getFixedValue();
    DIType *result=nullptr;
    if (auto *integer=dyn_cast<IntegerType>(type))
      result=debug.createBasicType("unsigned i"+std::to_string(integer->getBitWidth()),
          integer->getBitWidth(),dwarf::DW_ATE_unsigned);
    else if (auto *array=dyn_cast<ArrayType>(type))
      result=debug.createArrayType(bits,0,get(array->getElementType()),
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,array->getNumElements())}));
    else if (auto *record=dyn_cast<StructType>(type)) {
      if (auto *genuine=source.get(record)) {cache[type]=genuine;return genuine;}
      StringRef name=record->hasName() ? record->getName() : "";
      name.consume_front("struct.");
      auto *shape=debug.createStructType(file,name,file,0,bits,0,DINode::FlagZero,
          nullptr,debug.getOrCreateArray({}));
      shape=MDNode::replaceWithDistinct(shape->clone());cache[type]=shape;
      SmallVector<Metadata *,8> members;
      auto *offsets=layout.getStructLayout(record);
      for (unsigned i=0;i<record->getNumElements();i++) {
        auto *element=record->getElementType(i);
        members.push_back(debug.createMemberType(shape,"field"+std::to_string(i),file,0,
            layout.getTypeAllocSizeInBits(element).getFixedValue(),0,
            offsets->getElementOffsetInBits(i),DINode::FlagZero,get(element)));
      }
      debug.replaceArrays(shape,debug.getOrCreateArray(members));result=shape;
    } else report_fatal_error("native_global_missing_source_type");
    cache[type]=result;return result;
  }
};

// A flexible-array definition can occupy more bytes than sizeof its genuine
// C/BTF prefix. Accept that allocation only when the matching image records
// exactly this VAR's real DATASEC extent and a whole number of tail elements.
static bool flexibleAllocation(const ebpfos::BTF &image, unsigned variable,
                               uint64_t bytes) {
  auto *type=image.type(image.strip(image.type(variable)->type));
  if (!type || !btf_is_struct(type) || !btf_vlen(type) || bytes<=type->size)
    return false;
  unsigned last=btf_vlen(type)-1;
  if (btf_member_bitfield_size(type,last) ||
      btf_member_bit_offset(type,last)!=uint64_t(type->size)*8) return false;
  auto *tail=image.type(image.strip(btf_members(type)[last].type));
  if (!tail || !btf_is_array(tail) || btf_array(tail)->nelems) return false;
  auto element=btf__resolve_size(image.data,btf_array(tail)->type);
  if (element<=0 || (bytes-type->size)%uint64_t(element)) return false;
  unsigned allocations=0;
  for (unsigned id=1;id<btf__type_cnt(image.data);id++) {
    auto *section=image.type(id);
    if (!btf_is_datasec(section)) continue;
    auto *values=btf_var_secinfos(section);
    for (unsigned index=0;index<btf_vlen(section);index++)
      if (values[index].type==variable) {
        if (values[index].size!=bytes) return false;
        ++allocations;
      }
  }
  return allocations==1;
}

// An unsized assembly array has an element type in LLVM but no count. Its
// matching image supplies the count, backed by one exact ELF DATASEC extent.
static unsigned completeArrayCount(const ebpfos::BTF &image, unsigned variable,
                                  ArrayType *array,const DataLayout &layout) {
  if (!array || array->getNumElements() || !array->getElementType()->isSized()) return 0;
  auto *native=image.type(image.strip(image.type(variable)->type));
  if (!native || !btf_is_array(native) || !btf_array(native)->nelems) return 0;
  auto element=btf__resolve_size(image.data,btf_array(native)->type);
  auto bytes=layout.getTypeAllocSize(array->getElementType()).getFixedValue();
  if (element<=0 || uint64_t(element)!=bytes) return 0;
  uint64_t extent=bytes*btf_array(native)->nelems;
  unsigned allocations=0;
  for (unsigned id=1;id<btf__type_cnt(image.data);id++) {
    auto *section=image.type(id);
    if (!btf_is_datasec(section)) continue;
    for (unsigned index=0;index<btf_vlen(section);index++) {
      auto &value=btf_var_secinfos(section)[index];
      if (value.type!=variable) continue;
      if (value.size!=extent) return 0;
      ++allocations;
    }
  }
  return allocations==1 ? btf_array(native)->nelems : 0;
}

static DIBasicType *scalarType(DIType *type) {
  while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    unsigned tag=derived->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type &&
        tag!=dwarf::DW_TAG_atomic_type) return nullptr;
    type=derived->getBaseType();
  }
  auto *basic=dyn_cast_or_null<DIBasicType>(type);
  if (!basic) return nullptr;
  unsigned encoding=basic->getEncoding();
  return encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
         encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char ||
         encoding==dwarf::DW_ATE_boolean ? basic : nullptr;
}

struct NativeGlobals : PassInfoMixin<NativeGlobals> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *addresses=std::getenv("EBPFOS_NATIVE_ADDRESSES");
    const char *path=std::getenv("EBPFOS_ROUTE_RUNTIME_BTF");
    if (!path) path=std::getenv("EBPFOS_ROUTE_BTF");
    if (!path) path=std::getenv("EBPFOS_TYPE_BTF");
    if (!addresses || !path) report_fatal_error("native_globals_require_matching_image");
    ebpfos::BTF image(path);
    if (!image.data) report_fatal_error(Twine(image.error));
    auto markers=addressSymbols(path);
    std::ifstream input(addresses);
    if (!input) report_fatal_error("native_globals_cannot_read_symbols");
    std::map<std::string,uint64_t> symbols;std::string name,hex;
    while (input>>name>>hex) {
      uint64_t value;
      if (StringRef(hex).getAsInteger(16,value)) report_fatal_error("native_globals_invalid_address");
      auto [it,inserted]=symbols.emplace(name,value);
      if (!inserted && it->second!=value) report_fatal_error("native_globals_ambiguous_symbol");
    }
    DIBuilder debug(module,true);
    auto *file=debug.createFile("native-global-storage",".");
    DICompileUnit *unit=nullptr;
    if (auto *units=module.getNamedMetadata("llvm.dbg.cu"))
      if (units->getNumOperands()) unit=dyn_cast<DICompileUnit>(units->getOperand(0));
    ebpfos::NativeStorageDebug source(module,debug);
    StorageTypes storage(debug,file,module.getDataLayout(),source);
    std::set<DIGlobalVariableExpression *> replaced;
    unsigned imports=0,recovered=0;
    SmallVector<GlobalVariable *,4> boundAddresses;
    for (GlobalVariable &global:module.globals()) {
      if (global.getName().starts_with("llvm.") || global.use_empty()) continue;
      // Keep compiler-owned maps, counters, licenses and constants. An
      // address from the matching image identifies an actual native object.
      if (!symbols.count(global.getName().str())) continue;
      SmallPtrSet<Value *,16> seen;
      if (global.isConstant() && global.hasInitializer() &&
          !global.isExternallyInitialized() && integerStorage(global.getValueType()) &&
          loadsOnly(&global,seen)) {
        global.setSection(".rodata");global.setComdat(nullptr);
        continue;
      }
      SmallVector<DIGlobalVariableExpression *,2> descriptions;
      global.getDebugInfo(descriptions);
      auto *array=dyn_cast<ArrayType>(global.getValueType());
      auto marker=markers.find(global.getName().str());
      if (global.isDeclaration() && !global.getAddressSpace() && array && !array->getNumElements() &&
          marker!=markers.end() && marker->second==symbols.at(global.getName().str()) &&
          image.find(BTF_KIND_VAR,global.getName()).empty()) {
        for (auto *expression:descriptions) replaced.insert(expression);
        auto *integer=module.getDataLayout().getIntPtrType(global.getType());
        global.replaceAllUsesWith(ConstantExpr::getIntToPtr(
            ConstantInt::get(integer,marker->second),global.getType()));
        errs()<<"native_address_symbol\t"<<global.getName()<<'\n';
        boundAddresses.push_back(&global);
        continue;
      }
      DIType *type=nullptr;DIGlobalVariable *original=nullptr;
      for (auto *expression:descriptions) {
        replaced.insert(expression);
        if (!original) original=expression->getVariable();
      }
      if (original) type=original->getType();
      if (!type) {type=storage.get(global.getValueType());++recovered;}
      auto bytes=module.getDataLayout().getTypeAllocSize(global.getValueType()).getFixedValue();
      // Assembly aliases may have no BTF VAR. Where one exists, check that
      // the source storage is the matching kernel object's real size.
      auto ids=image.find(BTF_KIND_VAR,global.getName());
      if (ids.size()==1) {
        auto size=btf__resolve_size(image.data,image.type(ids.front())->type);
        auto *array=dyn_cast<ArrayType>(global.getValueType());
        unsigned count=completeArrayCount(image,ids.front(),array,module.getDataLayout());
        if (count) {
          type=debug.createArrayType(uint64_t(size)*8,0,storage.get(array->getElementType()),
              debug.getOrCreateArray({debug.getOrCreateSubrange(0,count)}));
          ++recovered;
        }
        if (size>=0 && uint64_t(size)!=bytes && !count && !flexibleAllocation(image,ids.front(),bytes))
          report_fatal_error(Twine("native_global_btf_storage_mismatch: ")+global.getName());
        auto id=image.strip(image.type(ids.front())->type);
        auto *native=image.type(id);
        auto *source=scalarType(type);
        if (global.getValueType()->isIntegerTy() && source &&
            source->getSizeInBits()>bytes*8 && source->getSizeInBits()<=64 &&
            native && btf_is_int(native) && native->size==bytes &&
            !btf_int_offset(native) && btf_int_bits(native)==bytes*8) {
          // The matching image describes LLVM's narrowed scalar allocation.
          // Import that storage type, keeping value reconstruction in IR.
          type=debug.createBasicType(image.name(id),bytes*8,
              btf_int_encoding(native)&BTF_INT_SIGNED ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned);
          ++recovered;
        }
      }
      if (!unit) unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS native globals",true,"",0);
      // Early component-unit binding must retain the source per-CPU storage
      // convention for U's later instruction lowering. ELF placement changes
      // to .ksyms; the LLVM source fact is not a native address or a snapshot.
      if (!global.getSection().empty() && global.getSection() != ".ksyms" &&
          !global.getMetadata("ebpfos.native.section"))
        global.setMetadata("ebpfos.native.section", MDNode::get(module.getContext(),
          MDString::get(module.getContext(), global.getSection())));
      global.setInitializer(nullptr);
      global.setLinkage(GlobalValue::ExternalLinkage);
      global.setVisibility(GlobalValue::DefaultVisibility);
      global.setDSOLocal(false);global.setComdat(nullptr);global.setSection(".ksyms");
      global.eraseMetadata(LLVMContext::MD_dbg);
      global.addDebugInfo(debug.createGlobalVariableExpression(
          original ? original->getScope() : unit,global.getName(),global.getName(),
          original ? original->getFile() : file,original ? original->getLine() : 0,
          type,false,false));
      ++imports;
    }
    // Remove old definition records from compile units; otherwise their
    // stale static linkage can survive alongside the new extern record.
    if (auto *units=module.getNamedMetadata("llvm.dbg.cu"))
      for (auto *operand:units->operands()) if (auto *cu=dyn_cast<DICompileUnit>(operand)) {
        SmallVector<Metadata *,16> retained;
        for (auto *expression:cu->getGlobalVariables())
          if (!replaced.count(expression)) retained.push_back(expression);
        cu->replaceGlobalVariables(DIGlobalVariableExpressionArray(debug.getOrCreateArray(retained)));
      }
    debug.finalize();
    for (auto *global:boundAddresses) global->eraseFromParent();
    errs()<<"native_globals imports="<<imports<<" storage_types_recovered="<<recovered
          <<" address_symbols="<<boundAddresses.size()<<'\n';
    return imports || !boundAddresses.empty() ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-native-globals",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name!="ebpfos-native-globals") return false;
        passes.addPass(NativeGlobals());return true;
      });
    }};
}
