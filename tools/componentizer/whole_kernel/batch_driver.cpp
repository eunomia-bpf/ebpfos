// SPDX-License-Identifier: GPL-2.0-only
// Expose native C entries with their original prototypes and contexts; retain
// the separate diagnostic load-entry interface for compiler controls.
#include "../btf_image.h"
#include "../native_set/program_storage.h"
#include "../sections/native_sections.h"
#include "btf_function_names.h"
#include "trusted_entry.h"
#include "trusted_field_inputs.h"
#include "native_storage_inputs.h"
#include "../component_link/unreachable_exits.h"
#include "../component_link/code_address_arguments.h"
#include "../component_link/native_query_scopes.h"
#include "../component_link/unused_argument.h"
#include "../component_link/native_entry_contracts.h"
#include "../btf/btf_debug_types.h"
#include "../idioms/writable_byte_arguments.h"
#include "../idioms/readonly_argument_contracts.h"
#include "../idioms/readonly_record_arguments.h"
#include "../idioms/buffer_size_arguments.h"
#include "../idioms/container_argument_contracts.h"
#include "../idioms/object_writes.h"
#include "../native_set/forwarded_trusted_arguments.h"
#include "../native_set/native_context_contracts.h"
#include <linux/bpf.h>
#include <cstdlib>
#include "../idioms/writable_source_record_arguments.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/IPO/StripSymbols.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <limits>
#include <fstream>
#include <set>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Out("out", cl::Required);
static cl::opt<std::string> Entry("entry"), Btf("btf");
static cl::opt<std::string> EntryList("entry-list");
static cl::opt<std::string> EntrySection("entry-section", cl::init("syscall"));
static cl::opt<bool> ZeroUnusedInputs("zero-unused-inputs", cl::init(false));
static cl::opt<bool> NativeFileInput("native-file-input", cl::init(false));
static cl::opt<bool> NativeEntryContracts("native-entry-contracts", cl::init(false));
static cl::opt<bool> NativeExportNames("native-export-names", cl::init(false));
static cl::opt<bool> PublishedContracts("published-contracts", cl::init(false));
static cl::opt<bool> TrustedEntry("trusted-entry", cl::init(false),
    cl::desc("Expose each source function directly with its native BTF prototype"));
static cl::opt<bool> Inspect("inspect", cl::init(false));
static cl::opt<bool> Names("source-names", cl::init(false));
// A linked library and earlier diagnostic entries can already reference this
// same kernel allocation. Reuse only its complete, matching native declaration;
// an initialized map, incompatible source type or incomplete description is not
// a producer. Do not replace live debug/type metadata when reusing it.
static bool reusableStorage(Module &module,ebpfos::ImageTypes &image,
                            const ebpfos::NativeStorageInput &storage) {
  auto *global=module.getNamedGlobal(storage.name);
  if(!global || !global->isDeclaration() || global->getSection()!=".ksyms" ||
      global->getAddressSpace() || global->isThreadLocal() || global->isConstant() ||
      !global->getValueType()->isSized())return false;
  auto size=module.getDataLayout().getTypeAllocSize(global->getValueType());
  if(size.isScalable() || size.getFixedValue()!=storage.bytes)return false;
  SmallVector<DIGlobalVariableExpression *,2> descriptions;
  ebpfos::sourceGlobalDebug(*global,descriptions);
  if(descriptions.empty())return false;
  for(auto *description:descriptions)
    if(description->getExpression()->getNumElements() ||
        !ebpfos::objectParameterLayout(image,storage.type,description->getVariable()->getType()))return false;
  return true;
}
// The production path exposes source functions directly. Diagnostic callers
// below retain their separate, explicit test-input interface.
static int appendLoadEntry(std::unique_ptr<Module> &m, LLVMContext &c,
                          StringRef Entry, const std::string &Btf, StringRef suffix, Function **generated=nullptr) {
  auto *root = m->getFunction(Entry);
  if (!root || root->isDeclaration()) { errs() << "missing compiled root\n"; return 1; }
  // Stock checks globals in instruction order and stops at the first failure.
  // Put this root before its real callees so its independent body verdict is
  // observable even when a later callee rejects the complete load. This only
  // orders LLVM functions; every callee body and prototype remain unchanged.
  m->getFunctionList().splice(m->getFunctionList().begin(), m->getFunctionList(), root->getIterator());
  if (TrustedEntry) {
    auto *entry = wk::appendTrustedEntry(*m, *root, EntrySection, suffix);
    if (generated) *generated = entry;
    return 0;
  }
  ebpfos::BTF btf(Btf.c_str());
  if(NativeEntryContracts) {
    ebpfos::ImageTypes image(Btf.c_str(),m->getDataLayout());
    if(!image.image.data || !component_link::describeNativeEntryArguments(*root,image)) {
      errs()<<"native entry argument contract does not match complete source layout\n";return 1;
    }
  }
  if (!btf.data) { errs() << btf.error; return 1; }
  auto records = btf.find(BTF_KIND_FUNC, Entry);
  const btf_type *prototype = records.size() == 1 ? btf.type(btf.type(records[0])->type) : nullptr;
  if (prototype && btf_vlen(prototype) != root->arg_size()) prototype = nullptr;
  // Global size contracts are emitted after this diagnostic caller is made.
  // Describe them using the same image-gated source rule before choosing
  // inputs. This never grants a body extent or specializes a global body.
  SmallPtrSet<Argument *,4> sizeInputs, addressInputs;
  DenseMap<Argument *,uint32_t> scalarMaxima;
  // A global maximum is a checked precondition. Keep the volatile input and
  // return before calling when it falls outside the callee's declared domain.
  auto inspectMaximum=[&](DILocalVariable *variable) {
    if(variable->getScope()!=root->getSubprogram() || !variable->getArg() ||
        variable->getArg()>root->arg_size() || variable->getAnnotations().empty())return;
    auto *argument=root->getArg(variable->getArg()-1);
    if(!argument->getType()->isIntegerTy(32) && !argument->getType()->isIntegerTy(64))return;
    for(Metadata *metadata:variable->getAnnotations()->operands()) {
      auto *tuple=dyn_cast_or_null<MDTuple>(metadata);
      if(!tuple || tuple->getNumOperands()!=2)continue;
      auto *kind=dyn_cast_or_null<MDString>(tuple->getOperand(0));
      auto *value=dyn_cast_or_null<MDString>(tuple->getOperand(1));
      if(!kind || kind->getString()!="btf_decl_tag" || !value)continue;
      StringRef tag=value->getString();uint32_t maximum;
      if(tag.consume_front("arg:max:") && !tag.getAsInteger(10,maximum)) {
        auto found=scalarMaxima.find(argument);
        if(found==scalarMaxima.end() || maximum<found->second)scalarMaxima[argument]=maximum;
      }
    }
  };
  if(auto *scope=root->getSubprogram())
    for(DINode *node:scope->getRetainedNodes())
      if(auto *variable=dyn_cast<DILocalVariable>(node))inspectMaximum(variable);
  for(Instruction &instruction:instructions(root)) {
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspectMaximum(debug->getVariable());
    for(DPValue &debug:instruction.getDbgValueRange())inspectMaximum(debug.getVariable());
  }
  if(const char *imagePath=std::getenv("EBPFOS_TYPE_BTF")) {
    ebpfos::BTF image(imagePath);
    if(image.data && ebpfos::hasBufferSizeArguments(image)) {
      if(!PublishedContracts)ebpfos::describeBufferSizeArguments(*m);
      auto contractRecords=image.find(BTF_KIND_FUNC,Entry);
      const btf_type *contractPrototype=contractRecords.size()==1 ?
          image.type(image.type(contractRecords.front())->type) : nullptr;
      if(contractPrototype && (!btf_is_func_proto(contractPrototype) ||
          btf_vlen(contractPrototype)!=root->arg_size()))contractPrototype=nullptr;
      // BTF recovery and closed user-address word lowering run later. The
      // original native prototype can retain a user tag omitted by LLVM DI;
      // supply its address bits now, never a kernel allocation. This grants
      // no callee contract: the resulting call still passes normal checking.
      for(Argument &argument:root->args())
        if(argument.getType()->isPointerTy() &&
            !argument.getType()->getPointerAddressSpace() &&
            !argument.hasByValAttr() && !argument.hasStructRetAttr() &&
            !argument.hasInAllocaAttr() && !argument.hasPreallocatedAttr()) {
          bool user=ebpfos::userAddressType(ebpfos::scalarArgumentSource(argument));
          unsigned id=contractPrototype ? image.strip(btf_params(contractPrototype)[argument.getArgNo()].type,false) : 0;
          const auto *pointer=image.type(id);
          if(pointer && btf_is_ptr(pointer)) {
            id=pointer->type;bool tagged=false,valid=true;std::set<unsigned> seen;
            while(id) {
              if(!seen.insert(id).second){valid=false;break;}
              const auto *type=image.type(id);if(!type){valid=false;break;}
              if(btf_is_type_tag(type)) {
                if(image.name(id)!="user"){valid=false;break;}
                tagged=true;
              } else if(!btf_is_typedef(type) && !btf_is_const(type) &&
                  !btf_is_volatile(type) && !btf_is_restrict(type))break;
              id=type->type;
            }
            user|=valid && tagged;
          }
          if(user)addressInputs.insert(&argument);
        }
      // Argument promotion can change the physical arity while dbg.value
      // still identifies the original user-address parameter. Accept only
      // an exact value/empty expression in this function's parameter scope.
      auto sourceAddress=[&](DILocalVariable *variable,DIExpression *expression,Value *value) {
        auto *argument=dyn_cast_or_null<Argument>(value);
        if(argument && argument->getParent()==root && variable->getArg() &&
            variable->getScope()==root->getSubprogram() && expression &&
            expression->getElements().empty() && variable->getAnnotations().empty() &&
            argument->getType()->isPointerTy() && !argument->getType()->getPointerAddressSpace() &&
            !argument->hasByValAttr() && !argument->hasStructRetAttr() &&
            !argument->hasInAllocaAttr() && !argument->hasPreallocatedAttr() &&
            ebpfos::userAddressType(variable->getType()))addressInputs.insert(argument);
      };
      for(Instruction &instruction:instructions(root)) {
        if(auto *value=dyn_cast<DbgValueInst>(&instruction);value && value->getNumVariableLocationOps()==1)
          sourceAddress(value->getVariable(),value->getExpression(),value->getValue());
        for(DPValue &value:instruction.getDbgValueRange())
          if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
            sourceAddress(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0));
      }
      auto inspect=[&](DILocalVariable *variable) {
        if(variable->getScope()!=root->getSubprogram() || !variable->getArg() ||
            variable->getArg()>root->arg_size() || variable->getAnnotations().empty())return;
        for(Metadata *metadata:variable->getAnnotations()->operands()) {
          auto *tuple=dyn_cast_or_null<MDTuple>(metadata);
          if(!tuple || tuple->getNumOperands()!=2)continue;
          auto *kind=dyn_cast_or_null<MDString>(tuple->getOperand(0));
          auto *value=dyn_cast_or_null<MDString>(tuple->getOperand(1));
          if(!kind || kind->getString()!="btf_decl_tag" || !value)continue;
          StringRef tag=value->getString();unsigned index=0;
          if(tag=="arg:address")addressInputs.insert(root->getArg(variable->getArg()-1));
          else if(tag.consume_front("arg:sz:") && !tag.getAsInteger(10,index) &&
              index<root->arg_size())sizeInputs.insert(root->getArg(index));
        }
      };
      if(auto *scope=root->getSubprogram())
        for(DINode *node:scope->getRetainedNodes())
          if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
      for(Instruction &instruction:instructions(root)) {
        if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
        for(DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
      }
    }
  }
  // Already-emitted global contracts are input to this caller, independently
  // of whether every retained verifier type advertises inference support.
  // A user address is scalar bits, never the address of diagnostic map memory.
  // Respect only the existing exact parameter annotation; infer no new tag or
  // body capability here. Legacy/ambiguous images still check the same callee.
  auto publishedAddress=[&](DILocalVariable *variable) {
    if(!variable || variable->getScope()!=root->getSubprogram() ||
        !variable->getArg() || variable->getArg()>root->arg_size() ||
        variable->getAnnotations().empty())return;
    auto *argument=root->getArg(variable->getArg()-1);
    if(!argument->getType()->isPointerTy() || argument->getType()->getPointerAddressSpace() ||
        argument->hasByValAttr() || argument->hasStructRetAttr() ||
        argument->hasInAllocaAttr() || argument->hasPreallocatedAttr())return;
    for(Metadata *metadata:variable->getAnnotations()->operands()) {
      auto *tuple=dyn_cast_or_null<MDTuple>(metadata);
      auto *kind=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(0)) : nullptr;
      auto *value=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(1)) : nullptr;
      if(kind && kind->getString()=="btf_decl_tag" && value && value->getString()=="arg:address")
        addressInputs.insert(argument);
    }
  };
  if(auto *scope=root->getSubprogram())
    for(DINode *node:scope->getRetainedNodes())
      if(auto *variable=dyn_cast<DILocalVariable>(node))publishedAddress(variable);
  for(Instruction &instruction:instructions(root)) {
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))publishedAddress(debug->getVariable());
    for(DPValue &debug:instruction.getDbgValueRange())publishedAddress(debug.getVariable());
  }
  // A byte map cannot meet a native enclosing-object contract. Use only
  // stock typed producers whose pointee matches the validated source view.
  // These are measurement inputs, not casts or facts added to Linux bodies.
  DenseMap<Argument *,ebpfos::ContainerArgument> nativeInputs;
  DenseMap<Argument *,std::vector<ebpfos::TrustedInputField>> fieldInputs;
  DenseMap<Argument *,unsigned> embeddedInputs;
  DenseMap<Argument *,unsigned> ordinaryFieldInputs;
  struct StorageInput { ebpfos::NativeStorageInput storage; DIType *description; unsigned offset=0; };
  DenseMap<Argument *,StorageInput> storageInputs;
  std::set<std::string> selectedStorageNames;
  // A non-aliasing source contract needs distinct inputs. Otherwise a real
  // kernel allocation can supply more than one compatible formal: the global
  // body is still checked independently for its complete argument contract.
  bool distinctStorageInputs=any_of(root->args(),[](Argument &argument) {
    return argument.hasNoAliasAttr();
  });
  SmallPtrSet<Argument *,4> storageObjectArguments;
  SmallPtrSet<Argument *,4> nominalStorageOutputs;
  SmallPtrSet<Argument *,4> nullableObjectInputs;
  bool needsVma=false;
  if(const char *imagePath=std::getenv("EBPFOS_TYPE_BTF")) {
    ebpfos::ImageTypes image(imagePath,m->getDataLayout());
    ebpfos::native_set::StaticDataIdentities storageIdentities(imagePath);
    // Predict the same checked object interface that final type lowering
    // emits. A native consumer demands a live object; that demand cannot
    // establish incoming non-NULL. Unknown inputs retain their optional role
    // and the normal checked-use pass checks required uses in the global body.
    if(!PublishedContracts && image.image.data && root->getSubprogram()) {
      DIBuilder debug(*m,true);
      ebpfos::DebugTypes descriptions(image,debug,root->getSubprogram()->getFile(),true);
      ebpfos::native_set::describeForwardedTrustedArguments(*m,image,
          [&](unsigned id)->DIType * {return descriptions.get(id);});
      debug.finalize();
    }
    auto typedInput=[&](Argument &argument)->std::optional<ebpfos::ContainerArgument> {
      if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
          argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
          argument.hasPreallocatedAttr())return std::nullopt;
      auto *scope=root->getSubprogram();
      if(!scope || !scope->getUnit() || !scope->getType() || scope->getType()->getTypeArray().size()!=root->arg_size()+1)
        return std::nullopt;
      auto *source=dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[argument.getArgNo()+1]);
      bool observed=false,valid=true,trusted=false,untrusted=false,nullable=false;
      auto inspect=[&](DILocalVariable *variable) {
        if(!variable || variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)return;
        if(variable->getType()!=source){valid=false;return;}
        if(variable->getAnnotations().empty())return;
        bool typed=false;
        for(Metadata *metadata:variable->getAnnotations()->operands()) {
          auto *tuple=dyn_cast<MDTuple>(metadata);
          auto *kind=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(0)) : nullptr;
          auto *value=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(1)) : nullptr;
          if(!kind || kind->getString()!="btf_decl_tag" || !value){valid=false;continue;}
          StringRef tag=value->getString();
          typed |= tag=="arg:trusted" || tag=="arg:untrusted";
          trusted |= tag=="arg:trusted";untrusted |= tag=="arg:untrusted";
          nullable |= tag=="arg:nullable";
          if(tag!="arg:trusted" && tag!="arg:untrusted" && tag!="arg:nullable")valid=false;
        }
        observed |= typed;
      };
      for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
      for(Instruction &instruction:instructions(root)) {
        if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
        for(DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
      }
      auto unqualified=[](DIType *type)->DIType * {
        while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
          if(!derived->getAnnotations().empty())return nullptr;
          unsigned tag=derived->getTag();
          if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type)break;
          type=derived->getBaseType();
        }
        return type;
      };
      auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(source));
      auto *record=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type ?
          dyn_cast_or_null<DICompositeType>(unqualified(pointer->getBaseType())) : nullptr;
      if(!valid || !record || record->isForwardDecl() ||
          record->getTag()!=dwarf::DW_TAG_structure_type || !record->getAnnotations().empty() ||
          pointer->getSizeInBits()!=m->getDataLayout().getPointerSizeInBits(0))return std::nullopt;
      bool matched=false,hasPointers=false;
      // Pointer-graph recovery can fail while the incoming record's complete
      // physical layout matches. Compare that pointee directly; the stock
      // helper supplies its actual pointer type. Field accesses remain checked.
      for(unsigned id:image.image.find(BTF_KIND_STRUCT,record->getName()))
        if(ebpfos::objectParameterLayout(image,id,record)) {
          matched=true;
          hasPointers |= ebpfos::native_set::nativeStorageHasPointer(image,id);
        }
      if(!matched)return std::nullopt;
      // A plain native record prototype has the same checked global input
      // contract even when no explicit arg annotation was needed in source.
      // Recheck the actual image's formal and full layout; optimization-only
      // attributes, nonzero addresses and byte-map shapes supply no object.
      if(!observed) {
        // After publication lowering, only an explicit typed contract accepts
        // a kernel object. An untagged global pointer is fixed byte memory;
        // predicting a future nominal contract here erases field authority.
        if(PublishedContracts)return std::nullopt;
        // A checked enclosing-memory window uses caller memory, not the
        // embedded member's smaller nominal allocation. The callee checks
        // the complete extent; explicit object contracts still take priority.
        if(ebpfos::writableEnclosingRecordExtent(argument,source))return std::nullopt;
        auto functions=image.image.find(BTF_KIND_FUNC,root->getName());
        auto *native=functions.size()==1 ? image.image.type(image.image.type(functions[0])->type):nullptr;
        auto *formal=native && btf_is_func_proto(native) && btf_vlen(native)==root->arg_size() ?
            image.image.type(image.image.strip(btf_params(native)[argument.getArgNo()].type,false)):nullptr;
        auto target=formal && btf_is_ptr(formal) ? image.image.strip(formal->type,false):0;
        auto *pointee=image.image.type(target);
        observed=pointee && btf_is_struct(pointee) &&
            ebpfos::objectParameterLayout(image,target,record);
        trusted=observed;
        // Predict only the nominal writer's optional contract, using the same
        // source-effect classifier as type lowering. The later emitted BTF
        // interface and every actual caller still undergo normal checking.
        if(observed && hasPointers && ebpfos::writesThroughObject(argument,image.image) &&
            !ebpfos::provenNonnullObjectInput(argument))nullable=true;
      }
      if(!observed)return std::nullopt;
      if(trusted && !untrusted) {
        storageObjectArguments.insert(&argument);
        // writeonly describes effects, not an allocation's identity. A
        // pointer-bearing nominal object still needs a real typed producer;
        // a private output map cannot satisfy that checked caller contract.
        // Scalar-only output records keep their ordinary buffer inputs.
        if(hasPointers)nominalStorageOutputs.insert(&argument);
        if(nullable)nullableObjectInputs.insert(&argument);
      }
      return ebpfos::ContainerArgument{pointer,record,0};
    };
    if(image.image.data)
      for(Argument &argument:root->args()) {
        // The iterator already supplies this live file. Inferring a second
        // VMA-based producer would move its uses into another function.
        if(NativeFileInput && argument.getArgNo()==0)continue;
        auto view=ebpfos::containerArgument(argument);
        // A nominal record uses the stock typed-pointer argument contract.
        // Only an enclosing view needs the optional offset vocabulary; its
        // absence must not withhold existing native object producers.
        if(view && !ebpfos::hasContainerArgumentContracts(image.image))continue;
        // A plain typed formal has the same stock producer as an enclosing
        // view at offset zero. Its emitted contract and complete matching
        // layout remain obligations; no map becomes a kernel object.
        if(!view)if(auto input=typedInput(argument)) {
          StringRef name=input->record->getName();
          if(name=="task_struct" || name=="vm_area_struct") {
            nativeInputs.insert({&argument,*input});needsVma|=name=="vm_area_struct";
          } else {
            for(unsigned target:image.image.find(BTF_KIND_STRUCT,name)) {
              if(!ebpfos::objectParameterLayout(image,target,input->record))continue;
              for(unsigned start:image.image.find(BTF_KIND_STRUCT,"task_struct"))
                if(auto offset=ebpfos::embeddedInputOffset(image.image,start,target)) {
                  embeddedInputs.insert({&argument,*offset});break;
                }
              if(embeddedInputs.count(&argument))break;
            }
            if(embeddedInputs.count(&argument))continue;
            auto starts=image.image.find(BTF_KIND_STRUCT,"vm_area_struct");
            for(unsigned target:image.image.find(BTF_KIND_STRUCT,name)) {
              if(!ebpfos::objectParameterLayout(image,target,input->record))continue;
              for(unsigned start:starts)if(auto path=ebpfos::trustedInputPath(image.image,start,target)) {
                fieldInputs.insert({&argument,*path});needsVma=true;break;
              }
              if(fieldInputs.count(&argument))break;
            }
            // Existing public allocations retain priority over new private
            // objects, including an embedded public-object provider.
            if(!fieldInputs.count(&argument))for(bool reuse:{false,true}) {
              if(reuse && distinctStorageInputs)break;
              // Preserve every existing distinct-object choice before reusing
              // a live producer. A NULL fallback cannot meet a nonnull ABI.
              for(bool fileLocal:{false,true}) {
              for(unsigned target:image.image.find(BTF_KIND_STRUCT,name)) {
                if(!ebpfos::objectParameterLayout(image,target,input->record))continue;
                for(auto storage:ebpfos::nativeStorageInputs(image.image,target,&storageIdentities)) {
                  bool local=btf_var(image.image.type(storage.variable))->linkage==BTF_VAR_STATIC;
                  if(local!=fileLocal || (local && (!storageObjectArguments.contains(&argument) ||
                      (argument.hasAttribute(Attribute::WriteOnly) &&
                       !nominalStorageOutputs.contains(&argument)))))continue;
                  // An unused source declaration can name the same allocation;
                  // existing definitions and source uses stay untouched.
                  auto *existing=m->getNamedValue(storage.name);
                  auto *declaration=dyn_cast_or_null<GlobalVariable>(existing);
                  if((existing && !reusableStorage(*m,image,storage) &&
                      (!declaration || !declaration->isDeclaration() ||
                       !declaration->use_empty() || declaration->getAddressSpace() ||
                       declaration->isThreadLocal())) || bool(selectedStorageNames.count(storage.name))!=reuse)continue;
                  selectedStorageNames.insert(storage.name);
                  storageInputs.insert({&argument,{std::move(storage),input->record,0}});break;
                }
                if(storageInputs.count(&argument))break;
              }
            // An untrusted record may instead carry a fixed-memory ABI.
            // Only a checked object contract accepts a containing native
            // allocation; scalar-only outputs keep their caller-memory role.
            // This exclusion grants no contract from optimization attributes.
            if(!fieldInputs.count(&argument) && !storageInputs.count(&argument) &&
                storageObjectArguments.contains(&argument) &&
                (!argument.hasAttribute(Attribute::WriteOnly) || nominalStorageOutputs.contains(&argument)))
              for(unsigned target:image.image.find(BTF_KIND_STRUCT,name)) {
                if(!ebpfos::objectParameterLayout(image,target,input->record))continue;
                for(auto member:ebpfos::nativeStorageMembers(image.image,target,&storageIdentities)) {
                  auto &storage=member.storage;
                  if((btf_var(image.image.type(storage.variable))->linkage==BTF_VAR_STATIC)!=fileLocal)continue;
                  // Stock this_cpu_ptr gives typed structure capabilities.
                  // A native array alias otherwise becomes read-only memory.
                  // Address its element through the existing typed CPU area.
                  auto *allocation=image.image.type(image.image.strip(storage.type,false));
                  if(storage.perCpu && allocation && btf_is_array(allocation)) {
                    auto area=ebpfos::cpuAreaView(image.image);
                    auto offset=area ? ebpfos::cpuAreaOffset(image.image,*area,storage.name,storage.type):std::nullopt;
                    if(!offset || *offset>UINT32_MAX-member.offset)continue;
                    member.offset+=*offset;
                    storage={"__percpu_area",area->variable,area->type,area->size,true};
                  }
                  auto *existing=m->getNamedValue(storage.name);
                  auto *declaration=dyn_cast_or_null<GlobalVariable>(existing);
                  if((existing && !reusableStorage(*m,image,storage) &&
                      (!declaration || !declaration->isDeclaration() ||
                       !declaration->use_empty() || declaration->getAddressSpace() ||
                       declaration->isThreadLocal())) || bool(selectedStorageNames.count(storage.name))!=reuse)continue;
                  // Import the allocation's actual description, rather than
                  // declaring a child type at its parent's native symbol.
                  DIBuilder debug(*m,true);
                  ebpfos::DebugTypes descriptions(image,debug,root->getSubprogram()->getFile(),true);
                  auto *description=descriptions.get(storage.type);debug.finalize();
                  if(!descriptions.supported || !description ||
                      !ebpfos::objectParameterLayout(image,storage.type,description))continue;
                  selectedStorageNames.insert(storage.name);
                  storageInputs.insert({&argument,{std::move(storage),description,member.offset}});break;
                }
                if(storageInputs.count(&argument))break;
              }
              if(storageInputs.count(&argument))break;
              }
              if(storageInputs.count(&argument))break;
            }
            // An ordinary field load does not satisfy a trusted optional
            // input. Keep the already-selected NULL fallback in that case;
            // the global body is verified independently with its full type.
            if(!fieldInputs.count(&argument) && !storageInputs.count(&argument) &&
                !nullableObjectInputs.contains(&argument))
              for(unsigned target:image.image.find(BTF_KIND_STRUCT,name)) {
                if(!ebpfos::objectParameterLayout(image,target,input->record))continue;
                for(unsigned start:image.image.find(BTF_KIND_STRUCT,"task_struct"))
                  if(auto offset=ebpfos::ordinaryInputFieldOffset(image.image,start,target))
                    ordinaryFieldInputs.insert({&argument,*offset});
              }
          }
          continue;
        }
        auto *sourceType=ebpfos::containerArgumentSource(argument);
        // Type lowering replaces the physical member description with the
        // enclosing pointee and its checked offset. Its trusted/offset tags
        // deliberately exclude scalarArgumentSource. Recover the saved source
        // signature only for that exact physical contract; using the enclosing
        // signature as the original member would lose the container_of proof.
        if(!ebpfos::scalarArgumentSource(argument) && view) {
          auto *scope=root->getSubprogram();
          auto contract=root->getAttributes().getParamAttr(
              argument.getArgNo(),"ebpfos.container.contract");
          if(!(scope && scope->getType() &&
              scope->getType()->getTypeArray().size()==root->arg_size()+1 &&
              scope->getType()->getTypeArray()[argument.getArgNo()+1]==view->pointer &&
              contract.isStringAttribute() &&
              contract.getValueAsString()==std::to_string(view->offset)))continue;
        }
        auto source=ebpfos::sourceEnclosingWriterView(argument,sourceType);
        if(!view || !argument.getType()->isPointerTy() ||
            argument.getType()->getPointerAddressSpace() ||
            !source || source->memberOffset!=view->offset ||
            !ebpfos::objectParameterLayout(image,ebpfos::containerObject(image,*view),source->record) ||
            ebpfos::writableEnclosingRecordExtent(argument,sourceType) ||
            !ebpfos::containerObject(image,*view))continue;
        StringRef name=view->record->getName();
        if(name!="task_struct" && name!="vm_area_struct")continue;
        nativeInputs.insert({&argument,*view});needsVma|=name=="vm_area_struct";
      }
  }
  auto *entry = Function::Create(FunctionType::get(Type::getInt32Ty(c), {PointerType::get(c, 0)}, false),
      GlobalValue::ExternalLinkage, "__wk_load_test"+suffix, *m);
  entry->setSection(EntrySection);
  // Keep the measurement call reachable even when the original export is
  // pure/void and the test caller does not observe its result. Only this test
  // entry skips optimization; the compiled Linux bodies still receive O2.
  entry->addFnAttr(Attribute::NoInline); entry->addFnAttr(Attribute::OptimizeNone);
  IRBuilder<> builder(BasicBlock::Create(c, "entry", entry));
  Value *nativeFile=nullptr;
  if(NativeFileInput) {
    if(EntrySection!="iter/task_file" || root->arg_empty() || !root->getArg(0)->getType()->isPointerTy()) {
      errs()<<"native file input requires iter/task_file and pointer argument zero\n";return 1;
    }
    auto contexts=btf.find(BTF_KIND_STRUCT,"bpf_iter__task_file");
    if(contexts.size()!=1){errs()<<"native file iterator context missing\n";return 1;}
    unsigned matches=0,offset=0;
    std::function<void(unsigned,unsigned,unsigned)> field=[&](unsigned id,unsigned base,unsigned depth) {
     auto *layout=btf.type(btf.strip(id));
     if(depth>8 || !layout || (!btf_is_struct(layout) && !btf_is_union(layout)))return;
     for(unsigned i=0;i<btf_vlen(layout);++i) {
      auto member=btf_members(layout)[i];
      auto name=StringRef(btf__name_by_offset(btf.data,member.name_off));
      if(btf_member_bitfield_size(layout,i) || btf_member_bit_offset(layout,i)%8)continue;
      unsigned displacement=base+btf_member_bit_offset(layout,i)/8;
      if(name.empty()){field(member.type,displacement,depth+1);continue;}
      if(name!="file")continue;
      auto *pointer=btf.type(btf.strip(member.type));
      if(!pointer || !btf_is_ptr(pointer) || btf.name(btf.strip(pointer->type))!="file" ||
          btf_member_bitfield_size(layout,i) || btf_member_bit_offset(layout,i)%8)continue;
      offset=displacement;++matches;
     }
    };
    field(contexts.front(),0,0);
    if(matches!=1){errs()<<"native file iterator field missing or ambiguous\n";return 1;}
    nativeFile=builder.CreateLoad(builder.getPtrTy(),builder.CreateGEP(builder.getInt8Ty(),entry->getArg(0),builder.getInt64(offset)),"native.file");
    auto *present=BasicBlock::Create(c,"file.present",entry),*absent=BasicBlock::Create(c,"file.absent",entry);
    builder.CreateCondBr(builder.CreateICmpNE(nativeFile,ConstantPointerNull::get(builder.getPtrTy())),present,absent);
    builder.SetInsertPoint(absent);builder.CreateRet(builder.getInt32(0));builder.SetInsertPoint(present);
  }
  Function *callback=nullptr;
  Value *nativeTask=nullptr,*nativeVma=nullptr;
  auto taskProducer=[&]() {
    auto *type=FunctionType::get(builder.getPtrTy(),false);
    auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(BPF_FUNC_get_current_task_btf),builder.getPtrTy());
    return builder.CreateCall(type,helper,{},"native.task");
  };
  if(needsVma) {
    callback=Function::Create(FunctionType::get(builder.getInt32Ty(),
        {builder.getPtrTy(),builder.getPtrTy(),builder.getPtrTy()},false),
        GlobalValue::InternalLinkage,"__wk_native_object_call",*m);
    callback->setSection(".text");callback->addFnAttr(Attribute::NoInline);
    callback->addFnAttr(Attribute::OptimizeNone);
    nativeTask=callback->getArg(0);nativeVma=callback->getArg(1);
    builder.SetInsertPoint(BasicBlock::Create(c,"entry",callback));
  } else if(!nativeInputs.empty() || !embeddedInputs.empty() || !ordinaryFieldInputs.empty())nativeTask=taskProducer();
  SmallVector<Value *, 8> args;
  for (Argument &arg : root->args()) {
    Type *type = arg.getType();
    if(nativeFile && arg.getArgNo()==0){args.push_back(nativeFile);continue;}
    // An unused user address still has its native address-space contract.
    // A diagnostic kernel buffer cannot satisfy it. NULL needs no invented
    // object or lifetime; ordinary call checking still enforces nullable
    // versus nonnull/trusted declarations on the unchanged global prototype.
    // Unobserved scalar formals also need no diagnostic map. The global body
    // still receives its independent, prototype-wide verifier check.
    if (ZeroUnusedInputs && (type->isPointerTy() || type->isIntegerTy()) &&
        component_link::unusedNativeArgument(arg) && !arg.hasNonNullAttr()) {
      args.push_back(Constant::getNullValue(type));
      continue;
    }
    if(auto found=storageInputs.find(&arg);found!=storageInputs.end()) {
      auto &storage=found->second.storage;
      auto *global=m->getNamedGlobal(storage.name);
      bool retained=global && !global->use_empty();
      if(!global)global=new GlobalVariable(*m,ArrayType::get(builder.getInt8Ty(),storage.bytes),
          false,GlobalValue::ExternalLinkage,nullptr,storage.name);
      global->setSection(".ksyms");global->setDSOLocal(false);
      global->setVisibility(GlobalValue::DefaultVisibility);
      if(!retained) {
        global->setMetadata(LLVMContext::MD_dbg,nullptr);
        DIBuilder description(*m,true);
        auto *scope=root->getSubprogram();
        global->addDebugInfo(description.createGlobalVariableExpression(scope->getUnit(),
            storage.name,storage.name,scope->getFile(),scope->getLine(),
            found->second.description,false,false));
        description.finalize();
      }
      Value *address=global;
      if(storage.perCpu) {
        auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(154),builder.getPtrTy());
        address=builder.CreateCall(FunctionType::get(builder.getPtrTy(),{builder.getPtrTy()},false),
            helper,{address},"native.cpu.storage");
      }
      if(found->second.offset)
        address=builder.CreateGEP(builder.getInt8Ty(),address,builder.getInt64(found->second.offset),"native.storage.member");
      args.push_back(address);
      outs()<<"native_storage_input\t"<<arg.getArgNo()<<'\t'<<storage.name<<'\t'
          <<storage.variable<<'\t'<<storage.perCpu<<'\t'<<found->second.offset<<'\n';
    } else if(auto found=embeddedInputs.find(&arg);found!=embeddedInputs.end()) {
      args.push_back(builder.CreateGEP(builder.getInt8Ty(),nativeTask,builder.getInt64(found->second),"native.embedded"));
    } else if(auto found=ordinaryFieldInputs.find(&arg);found!=ordinaryFieldInputs.end()) {
      args.push_back(builder.CreateLoad(builder.getPtrTy(),builder.CreateGEP(builder.getInt8Ty(),
          nativeTask,builder.getInt64(found->second)),"native.input.field"));
      outs()<<"native_field_input\t"<<arg.getArgNo()<<'\t'<<found->second<<'\n';
    } else if(auto found=fieldInputs.find(&arg);found!=fieldInputs.end()) {
      Value *object=nativeVma;
      for(auto field:found->second) {
        if(field.embedded) {
          object=builder.CreateGEP(builder.getInt8Ty(),object,
              builder.getInt64(field.offset),"native.field.member");
          continue;
        }
        object=builder.CreateLoad(builder.getPtrTy(),builder.CreateGEP(builder.getInt8Ty(),object,
            builder.getInt64(field.offset)),"native.field");
        { // Callback inputs can retain legacy, nullable pointer types.
          auto *present=BasicBlock::Create(c,"field_present",callback);
          auto *absent=BasicBlock::Create(c,"field_absent",callback);
          builder.CreateCondBr(builder.CreateICmpNE(object,ConstantPointerNull::get(builder.getPtrTy())),present,absent);
          builder.SetInsertPoint(absent);builder.CreateRet(builder.getInt32(0));
          builder.SetInsertPoint(present);
        }
      }
      args.push_back(object);
    } else if (auto found=nativeInputs.find(&arg);found!=nativeInputs.end()) {
      Value *object=found->second.record->getName()=="vm_area_struct" ? nativeVma : nativeTask;
      args.push_back(builder.CreateGEP(builder.getInt8Ty(),object,
          builder.getInt64(found->second.offset),"native.member"));
    } else if (nullableObjectInputs.contains(&arg)) {
      // A NULL actual satisfies this emitted optional-object contract. The
      // global body is independently checked with its full nullable BTF type;
      // no private buffer or invented live kernel allocation supplies it.
      args.push_back(ConstantPointerNull::get(cast<PointerType>(type)));
      outs()<<"nullable_object_input\t"<<arg.getArgNo()<<'\n';
    } else if (type->isPointerTy() && addressInputs.contains(&arg)) {
      auto *word=builder.getInt64Ty();
      auto *slot=new GlobalVariable(*m,word,false,GlobalValue::InternalLinkage,
          builder.getInt64(0),"__wk_address_"+std::to_string(arg.getArgNo()));
      ebpfos::describeProgramStorage(*slot);
      slot->setAlignment(Align(8));
      // Keep small measurement inputs addressable even when a required output
      // buffer occupies most of the verifier's constant-offset range. This
      // changes only private entry storage, never a source body or contract.
      slot->setSection(".data.wkinputs");
      auto *value=builder.CreateLoad(word,slot);value->setVolatile(true);
      args.push_back(builder.CreateIntToPtr(value,type));
    } else if (type->isPointerTy()) {
      int64_t size = -1;
      // Before ABI lowering, a hidden result pointer has no logical C
      // parameter entry. Its explicit sret type owns the output extent.
      if (auto *resultType = arg.getParamStructRetType())
        if (resultType->isSized()) {
          auto extent = m->getDataLayout().getTypeAllocSize(resultType);
          if (!extent.isScalable() &&
              extent.getFixedValue() <= uint64_t(std::numeric_limits<int64_t>::max()))
            size = int64_t(extent.getFixedValue());
        }
      if (prototype) {
        auto *p = btf.type(btf.strip(btf_params(prototype)[arg.getArgNo()].type));
        if (p && btf_is_ptr(p)) size = std::max(size, int64_t(btf__resolve_size(btf.data, p->type)));
      }
      // The compiled reference may describe a larger buffer than the native
      // C pointee (for example, an output array or a container member view).
      // Supply that actual incoming extent even when an image FUNC matches.
      // This creates initialized test storage, never a callee pointer tag.
      if (root->getSubprogram() && root->getSubprogram()->getType()) {
        auto types = root->getSubprogram()->getType()->getTypeArray();
        if (types.size() == root->arg_size() + 1) {
          auto *d = dyn_cast_or_null<DIType>(types[arg.getArgNo() + 1]);
          while (auto *derived = dyn_cast_or_null<DIDerivedType>(d)) {
            if (derived->getTag() == dwarf::DW_TAG_pointer_type) {
              auto *base = derived->getBaseType();
              while(auto *qualified=dyn_cast_or_null<DIDerivedType>(base)) {
                unsigned tag=qualified->getTag();
                if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
                    tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
                base=qualified->getBaseType();
              }
              if (base && base->getSizeInBits())
                size=std::max(size,int64_t((base->getSizeInBits()+7)/8));
              break;
            }
            d = derived->getBaseType();
          }
        }
      }
      // Closed multi-member graphs are lowered after this diagnostic entry
      // is added. Use the same required-byte rules as the compiler there too;
      // optional/unknown views retain their ordinary stock diagnostics.
      auto *source=ebpfos::scalarArgumentSource(arg);
      size=std::max(size,int64_t(ebpfos::writableByteExtent(arg,source)));
      size=std::max(size,int64_t(ebpfos::instructionReaderByteExtent(arg,source)));
      size=std::max(size,int64_t(ebpfos::writableEnclosingRecordExtent(arg,source)));
      // A void/incomplete pointee still reaches the stock prototype diagnostic.
      if (size <= 0) size = 1;
      auto *storage = ArrayType::get(Type::getInt8Ty(c), size);
      auto *global = new GlobalVariable(*m, storage, false, GlobalValue::InternalLinkage,
          ConstantAggregateZero::get(storage), "__wk_arg_" + std::to_string(arg.getArgNo()));
      ebpfos::describeProgramStorage(*global);
      global->setAlignment(Align(8));
      // Independent diagnostic buffers must not inherit the offset of a
      // preceding large output. Keep each supplied extent in its own map.
      global->setSection(".bss.wkarg" + std::to_string(arg.getArgNo()));
      args.push_back(builder.CreatePointerCast(global, type));
    } else if (type->isIntegerTy()) {
      // Constant arguments can specialize or erase the measurement call
      // (memcmp(..., 0), for example). A mutable volatile slot supplies an
      // unknown scalar without changing the source function or its prototype.
      auto *slot = new GlobalVariable(*m, type, false, GlobalValue::InternalLinkage,
          ConstantInt::get(type, 0), "__wk_scalar_" + std::to_string(arg.getArgNo()));
      ebpfos::describeProgramStorage(*slot);
      slot->setAlignment(Align(8));
      slot->setSection(".data.wkinputs");
      auto *value = builder.CreateLoad(type, slot);
      value->setVolatile(true);
      // All diagnostic buffers above own at least one initialized byte.
      // Keep the count variable (0 or 1), with an extent every paired buffer
      // actually covers. Independent global verification restores the whole
      // contract range; no Linux body receives a loop cap or constant input.
      Value *input=sizeInputs.contains(&arg) ?
          builder.CreateAnd(value,ConstantInt::get(type,1)) : value;
      if(auto found=scalarMaxima.find(&arg);found!=scalarMaxima.end()) {
        auto *allowed=BasicBlock::Create(c,"scalar_allowed",entry);
        auto *outside=BasicBlock::Create(c,"scalar_outside",entry);
        builder.CreateCondBr(builder.CreateICmpULE(input,ConstantInt::get(type,found->second)),allowed,outside);
        builder.SetInsertPoint(outside);builder.CreateRet(builder.getInt32(0));
        builder.SetInsertPoint(allowed);
      }
      args.push_back(input);
    }
    else { errs() << "load test cannot construct aggregate/vector argument\n"; return 1; }
  }
  auto *call = builder.CreateCall(root, args); call->setCallingConv(root->getCallingConv());
  // Even optnone callers reach SelectionDAG's builtin-call simplifier.
  // The measurement must call the real body, including libc-named functions.
  call->addFnAttr(Attribute::NoBuiltin);
  Value *result = builder.getInt32(0);
  if (root->getReturnType()->isIntegerTy()) result = builder.CreateZExtOrTrunc(call, builder.getInt32Ty());
  else if (root->getReturnType()->isPointerTy()) result = builder.CreatePtrToInt(call, builder.getInt32Ty());
  // The iterator is only an admission caller, never the native callback's
  // error channel. Its own 0/1 return contract does not constrain the root.
  if(StringRef(EntrySection).starts_with("iter/"))result=builder.getInt32(0);
  builder.CreateRet(callback ? builder.getInt32(0) : result);
  if(callback) {
    builder.SetInsertPoint(&entry->getEntryBlock());
    auto *task=taskProducer();
    auto *slot=new GlobalVariable(*m,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
        builder.getInt64(0),"__wk_native_address");
    ebpfos::describeProgramStorage(*slot);
    slot->setAlignment(Align(8));
    auto *address=builder.CreateLoad(builder.getInt64Ty(),slot);address->setVolatile(true);
    auto *type=FunctionType::get(builder.getInt64Ty(),
        {builder.getPtrTy(),builder.getInt64Ty(),builder.getPtrTy(),builder.getPtrTy(),builder.getInt64Ty()},false);
    auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(BPF_FUNC_find_vma),builder.getPtrTy());
    builder.CreateCall(type,helper,{task,address,callback,
        ConstantPointerNull::get(builder.getPtrTy()),builder.getInt64(0)});
    builder.CreateRet(builder.getInt32(0));
  }
  auto *licenseType = ArrayType::get(builder.getInt8Ty(), 4);
  if (!m->getNamedGlobal("__wk_license")) {
    auto *license = new GlobalVariable(*m, licenseType, true, GlobalValue::ExternalLinkage,
        ConstantDataArray::getString(c, "GPL"), "__wk_license");
    license->setSection("license");
  }
  DIBuilder debug(*m, true);
  auto *file = debug.createFile("whole-image-load-test", ".");
  auto *unit = debug.createCompileUnit(dwarf::DW_LANG_C, file, "WK measurement", true, "", 0);
  auto *i32 = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
  auto *ptr = debug.createPointerType(nullptr, 64);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({i32, ptr}));
  auto *scope = debug.createFunction(file, entry->getName(), entry->getName(), file, 1, signature,
      1, DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
  scope->replaceUnit(unit); entry->setSubprogram(scope);
  debug.createParameterVariable(scope, "ctx", 1, file, 1, ptr, true);
  for (Instruction &i : instructions(entry)) i.setDebugLoc(DILocation::get(c, 1, 0, scope));
  if(callback) {
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({i32,ptr,ptr,ptr}));
    auto *callbackScope=debug.createFunction(file,callback->getName(),callback->getName(),file,1,
        signature,1,DINode::FlagPrototyped,
        DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
    callbackScope->replaceUnit(unit);callback->setSubprogram(callbackScope);
    // This entry can be appended after the type pass. LLVM otherwise emits
    // unnamed callback arguments, which BTF validation refuses before any
    // Linux body is checked. Keep the helper callback's three real parameters.
    for(unsigned i=0;i<callback->arg_size();++i)
      debug.createParameterVariable(callbackScope,
          i==0 ? "task" : i==1 ? "vma" : "data",i+1,file,1,ptr,true);
    for(Instruction &instruction:instructions(callback))
      instruction.setDebugLoc(DILocation::get(c,1,0,callbackScope));
  }
  debug.finalize();
  if (generated) *generated=entry;
  return 0;
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext c; SMDiagnostic diagnostic;
  auto m = parseIRFile(Input, diagnostic, c);
  if (!m) { diagnostic.print(argv[0], errs()); return 1; }
  if (Names) {
    for (Function &f : *m) if (!f.isDeclaration() && !f.isIntrinsic())
      outs() << f.getName() << '\t' << (f.getSubprogram() ? f.getSubprogram()->getName() : f.getName()) << '\n';
    return 0;
  }
  ebpfos::rememberNativeSections(*m);
  if (!Inspect && ((Entry.empty() && EntryList.empty()) || (!TrustedEntry && Btf.empty()))) { errs() << "entry and btf required\n"; return 1; }
  if (TrustedEntry && (NativeFileInput || NativeEntryContracts || PublishedContracts)) {
    errs() << "trusted entry does not construct verifier test contracts\n";return 1;
  }
  // A closure excludes other source functions using the same mutable state.
  // Those users must remain possible while optimizing a measurement program.
  // Driver storage is created later and retains its genuinely private scope.
  // Available-external initializers are source evidence without emitted
  // storage. Changing their linkage would create an allocation and revive
  // their otherwise unused declaration dependencies in the load object.
  for (GlobalVariable &global : m->globals())
    if (!global.isConstant() && !global.isDeclaration() &&
        !global.hasAvailableExternallyLinkage() && !global.hasAppendingLinkage()) {
      global.setLinkage(GlobalValue::ExternalLinkage);
      global.setComdat(nullptr);
    }
  // The component linker clones the image's compile-unit debug inventories.
  // Retain the loaded members' reachable types, variables and source locations
  // without making every following pass parse unrelated image debug metadata.
  if (auto *units = m->getNamedMetadata("llvm.dbg.cu"))
    for (MDNode *node : units->operands()) if (auto *cu = dyn_cast<DICompileUnit>(node)) {
      cu->replaceEnumTypes(nullptr); cu->replaceRetainedTypes(nullptr);
      cu->replaceGlobalVariables(nullptr); cu->replaceImportedEntities(nullptr);
      cu->replaceMacros(nullptr);
    }
  if (Inspect) {
    for (Function &f : *m) if (!f.isIntrinsic())
      outs() << (f.isDeclaration() ? "U" : "T") << '\t' << f.getName() << '\n';
    for (GlobalVariable &g : m->globals()) if (g.isDeclaration()) outs() << "D\t" << g.getName() << '\n';
    return 0;
  }
  // Source components retain their original addresses. Closed scalar readers
  // need the upstream fault-safe read contract, without writable memory,
  // bounds or lifetime assumptions manufactured by a diagnostic caller.
  if(TrustedEntry)
    ebpfos::readonly_arguments::retainPreparedPrimitiveReadContracts(*m,true);
  const char *readTypes=!Btf.empty() ? Btf.c_str() : std::getenv("EBPFOS_TYPE_BTF");
  if(TrustedEntry && readTypes && *readTypes) {
    ebpfos::ImageTypes types(readTypes,m->getDataLayout());
    ebpfos::readonly_arguments::retainRecordReadContracts(*m,types);
  }
  // Choose diagnostic inputs from the actual code-address register ABI, before
  // making a caller. A one-byte data map is not a function address or scalar.
  component_link::lowerCodeAddressArguments(*m);
  // Native placement labels such as .init.text/.init.data are not BPF
  // program or map sections. Keep the actual bodies and initializers, but
  // place subprograms in .text and let the BPF backend place ordinary state in
  // .data/.rodata/.bss so libbpf can resolve their relocations.
  SmallPtrSet<Function *,16> sleepableEntries;
  if(TrustedEntry)if(const char *path=std::getenv("EBPFOS_NATIVE_SET");path && *path) {
    auto registry=ebpfos::native_set::read(path);
    std::set<std::string> names;
    for(const auto &[name,row]:registry.entries)
      if(ebpfos::native_set::sleepableRegistration(row))names.insert(name);
    for(const auto &[function,requirements]:ebpfos::native_set::compiledSleepableContexts(*m,names))
      if(!requirements.empty())sleepableEntries.insert(function);
  }
  for (Function &function : *m) {
    if (function.getSection().starts_with("component.s/"))
      sleepableEntries.insert(&function);
    // Explicit .text also prevents cold exports from being emitted into an
    // unrecognized .text.unlikely section. Their cold attribute remains.
    if (!function.isDeclaration()) function.setSection(".text");
  }
  for (GlobalVariable &global : m->globals())
    if (!global.isDeclaration() && !global.hasAppendingLinkage() && global.hasSection() &&
        global.getSection() != "license" && global.getSection() != ".maps" &&
        global.getSection() != "maps" &&
        // GS lowering needs the original template's section and BTF binding.
        // Clearing it here makes a native CPU object look like BPF map state.
        !global.getSection().starts_with(".data..percpu")) global.setSection("");
  if (!EntryList.empty()) {
    if (!Entry.empty()) { errs()<<"entry and entry-list are exclusive\n";return 1; }
    std::ifstream input(EntryList);std::string name;std::set<std::string> names;
    if (!input) { errs()<<"cannot read component entries\n";return 1; }
    unsigned ordinal=0;SmallVector<Function *,16> callers;
    while (std::getline(input,name)) {
      StringRef selected=StringRef(name).trim();
      if (selected.empty() || !names.insert(selected.str()).second) {
        errs()<<"empty or duplicate component entry\n";return 1;
      }
      if(PublishedContracts) {
        ebpfos::BTF image(Btf.c_str());
        if(auto *query=m->getFunction(selected))
          if(component_link::protectNativeReadQuery(*query,image))
            errs()<<"NATIVE_QUERY_RCU "<<selected<<'\n';
      }
      Function *caller=nullptr;
      if (appendLoadEntry(m,c,selected,Btf,"_"+std::to_string(ordinal++),&caller))return 1;
      if (TrustedEntry) caller->setSection(
          (sleepableEntries.contains(caller) ? "component.s/" : "component/")+selected.str());
      else {caller->setSection(".text");caller->setLinkage(GlobalValue::InternalLinkage);}
      callers.push_back(caller);
    }
    if (names.empty()) { errs()<<"empty component entries\n";return 1; }
    if (!TrustedEntry) {
    // One component owns the diagnostic maps once. Independent program roots
    // sharing them correctly fail exclusive ownership at the third load.
    // Inline only the generated callers, preserving every Linux body and its
    // independent global contract. This root is load-only, never a call path.
    auto *root=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::get(c,0)},false),
        GlobalValue::ExternalLinkage,"__wk_load_component",*m);
    root->setSection(EntrySection);root->addFnAttr(Attribute::NoInline);root->addFnAttr(Attribute::OptimizeNone);
    IRBuilder<> builder(BasicBlock::Create(c,"entry",root));SmallVector<CallInst *,16> calls;
    for(auto *caller:callers)calls.push_back(builder.CreateCall(caller,{root->getArg(0)}));
    builder.CreateRet(builder.getInt32(0));
    DIBuilder debug(*m,true);auto *file=debug.createFile("component-load-test",".");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"component measurement",true,"",0);
    auto *i32=debug.createBasicType("int",32,dwarf::DW_ATE_signed);auto *ptr=debug.createPointerType(nullptr,64);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({i32,ptr}));
    auto *scope=debug.createFunction(file,root->getName(),root->getName(),file,1,signature,1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);scope->replaceUnit(unit);root->setSubprogram(scope);
    debug.createParameterVariable(scope,"ctx",1,file,1,ptr,true);
    for(auto &instruction:instructions(root))instruction.setDebugLoc(DILocation::get(c,1,0,scope));
    debug.finalize();
    for(auto *call:calls) {
      InlineFunctionInfo information;
      if(!InlineFunction(*call,information).isSuccess()) {
        errs()<<"cannot inline diagnostic caller\n";return 1;
      }
    }
    }
  } else {
    if(PublishedContracts) {
      ebpfos::BTF image(Btf.c_str());
      if(auto *query=m->getFunction(Entry))
        if(component_link::protectNativeReadQuery(*query,image))
          errs()<<"NATIVE_QUERY_RCU "<<Entry<<'\n';
    }
    if (appendLoadEntry(m,c,Entry,Btf,""))return 1;
  }
  ModuleAnalysisManager analyses;
  GlobalDCEPass().run(*m, analyses);
  StripDeadDebugInfoPass().run(*m, analyses);
  if(unsigned exits=component_link::materializeUnreachableExits(*m))
    errs()<<"UNREACHABLE_EXITS "<<exits<<'\n';
  wk::nameBtfFunctions(*m, NativeExportNames || TrustedEntry);
  if (NativeExportNames || TrustedEntry) for (Function &function : *m)
    if (!function.isDeclaration() && !function.hasLocalLinkage()) {
      // Native exports need independently checked global BTF. Both hidden
      // ELF visibility and a private source alias's debug scope can otherwise
      // make libbpf/BTF describe an externally callable definition as static.
      function.setVisibility(GlobalValue::DefaultVisibility);
      ebpfos::normalizeDebugLinkage(function);
    }
  ebpfos::emitNativeSections(*m);
  if (verifyModule(*m, &errs())) return 1;
  std::error_code ec; raw_fd_ostream out(Out, ec);
  if (ec) return 1;
  WriteBitcodeToFile(*m, out);
}
