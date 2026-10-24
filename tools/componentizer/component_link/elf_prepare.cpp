// SPDX-License-Identifier: GPL-2.0-only
// Prepare BPF objects for libbpf's ordinary ELF linker.
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "code_address_arguments.h"
#include "native_readonly_bodies.h"
#include "../idioms/constant_word_division.h"
#include "../idioms/parallel_pointer_selects.h"
#include "../idioms/finite_effect_loops.h"
#include "../idioms/binary_call_results.h"
#include "../idioms/atomic_success_branches.h"
#include "../whole_kernel/native_scalar_results.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
namespace {
// Clang can omit debug variables for external globals even when their source
// record types are retained. libbpf requires an actual BTF extern VAR to bind
// shared storage. Reuse the declaration's complete source type, after checking
// its by-value layout against the IR; never infer member names from addresses.
static llvm::DIType *unqualified(llvm::DIType *type) {
 while (auto *derived=llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
  unsigned tag=derived->getTag();
  if(tag!=llvm::dwarf::DW_TAG_typedef && tag!=llvm::dwarf::DW_TAG_const_type &&
     tag!=llvm::dwarf::DW_TAG_volatile_type && tag!=llvm::dwarf::DW_TAG_restrict_type)break;
  type=derived->getBaseType();
 }
 return type;
}
static bool matches(llvm::Type *ir,llvm::DIType *description,const llvm::DataLayout &layout) {
 auto *type=unqualified(description);
 if(!type || !ir->isSized() || type->getSizeInBits()!=layout.getTypeAllocSizeInBits(ir))return false;
 if(auto *integer=llvm::dyn_cast<llvm::IntegerType>(ir)) {
  auto *basic=llvm::dyn_cast<llvm::DIBasicType>(type);
  return basic && integer->getBitWidth()==basic->getSizeInBits() &&
   (basic->getEncoding()==llvm::dwarf::DW_ATE_signed || basic->getEncoding()==llvm::dwarf::DW_ATE_unsigned ||
    basic->getEncoding()==llvm::dwarf::DW_ATE_signed_char || basic->getEncoding()==llvm::dwarf::DW_ATE_unsigned_char);
 }
 auto *record=llvm::dyn_cast<llvm::DICompositeType>(type);if(!record || record->isForwardDecl())return false;
 if(auto *array=llvm::dyn_cast<llvm::ArrayType>(ir))
  return record->getTag()==llvm::dwarf::DW_TAG_array_type && matches(array->getElementType(),record->getBaseType(),layout);
 auto *structure=llvm::dyn_cast<llvm::StructType>(ir);
 if(!structure || record->getTag()!=llvm::dwarf::DW_TAG_structure_type)return false;
 auto *shape=layout.getStructLayout(structure);unsigned index=0;
 for(auto *node:record->getElements()) {
  auto *member=llvm::dyn_cast<llvm::DIDerivedType>(node);
  if(!member || member->getTag()!=llvm::dwarf::DW_TAG_member || index>=structure->getNumElements() ||
     member->isBitField() || member->getOffsetInBits()!=shape->getElementOffsetInBits(index) ||
     !matches(structure->getElementType(index),member->getBaseType(),layout))return false;
  ++index;
 }
 return index==structure->getNumElements();
}
static unsigned externalGlobals(llvm::Module &module) {
 llvm::DebugInfoFinder finder;finder.processModule(module);
 if(finder.compile_unit_count()==0)return 0;
 llvm::DIBuilder debug(module,true);auto *unit=*finder.compile_units().begin();unsigned count=0;
 for(auto &global:module.globals()) {
  llvm::SmallVector<llvm::DIGlobalVariableExpression *,1> descriptions;global.getDebugInfo(descriptions);
  if(!global.isDeclaration() || global.use_empty() || !descriptions.empty())continue;
  auto *storage=llvm::dyn_cast<llvm::StructType>(global.getValueType());
  if(!storage || !storage->hasName())continue;
  auto name=storage->getName();if(!name.consume_front("struct."))continue;
  llvm::DICompositeType *selected=nullptr;
  for(auto *candidate:finder.types()) {
   auto *record=llvm::dyn_cast<llvm::DICompositeType>(candidate);
   if(!record || record->getName()!=name || !matches(storage,record,module.getDataLayout()))continue;
   // Repeated CUs may describe one declaration. Do not silently choose between
   // declarations with different source member names at the same offsets.
   if(selected && selected!=record) {
    auto a=selected->getElements(),b=record->getElements();
    if(a.size()!=b.size())llvm::report_fatal_error("ambiguous external data declaration");
    for(unsigned i=0;i<a.size();++i) {
     auto *left=llvm::cast<llvm::DIDerivedType>(a[i]),*right=llvm::cast<llvm::DIDerivedType>(b[i]);
     if(left->getName()!=right->getName())llvm::report_fatal_error("ambiguous external data members");
    }
   }
   selected=record;
  }
  if(!selected)continue; // Unsupported/missing declarations still refuse linking.
  auto *variable=debug.createGlobalVariableExpression(unit,global.getName(),global.getName(),selected->getFile(),
    selected->getLine(),selected,false,false,debug.createExpression(),nullptr,nullptr,
    global.getAlign().valueOrOne().value()*8);
  global.addDebugInfo(variable);++count;
 }
 debug.finalize();return count;
}
struct ElfPrepare : llvm::PassInfoMixin<ElfPrepare> {
 llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &analyses) {
  bool changed = externalGlobals(module)!=0;
  changed |= component_link::inlineNativeReadonlyBodies(module)!=0;
  // C-exported libraries can reach ELF emission without the subprogram pass.
  // Retain literal native names through libbpf's ordinary flavor lookup here
  // too, using the previously checked native prototype and call binding.
  changed |= ebpfos::finalizeNativeImportNames(module);
  changed |= ebpfos::lowerConstantWordDivision(module)!=0;
  changed |= ebpfos::resolveParallelPointerSelections(module)!=0;
  if(llvm::Triple(module.getTargetTriple()).isBPF()) {
   auto &functions=analyses.getResult<llvm::FunctionAnalysisManagerModuleProxy>(module).getManager();
   for(auto &function:module)if(!function.isDeclaration()) {
    // Earlier module rewrites can have changed scalar operands or CFG.
    functions.invalidate(function,llvm::PreservedAnalyses::none());
    ebpfos::FiniteEffectLoops partial(true);auto preserved=partial.run(function,functions);
    functions.invalidate(function,preserved);
    if(!preserved.areAllPreserved())changed=true;
    if(partial.unrolled) {
     llvm::FunctionPassManager cleanup;
     cleanup.addPass(llvm::InstCombinePass());cleanup.addPass(llvm::SimplifyCFGPass());
     cleanup.run(function,functions);functions.invalidate(function,llvm::PreservedAnalyses::none());
    }
   }
  }
  changed |= ebpfos::lowerBinaryCallResults(module)!=0;
  changed |= ebpfos::lowerAtomicSuccessBranches(module)!=0;
  changed |= component_link::lowerCodeAddressArguments(module)!=0;
  changed |= ebpfos::normalizeNarrowScalarResults(module)!=0;
  for (auto &function : module) {
   // BPF calls have no exception-unwind ABI. New compiler-generated C
   // helpers can lack nounwind and otherwise produce native .eh_frame even
   // after uwtable is removed. Reject actual EH before retaining this target
   // contract; do not remove a source exception path or executable instruction.
   if (module.getTargetTriple().rfind("bpf", 0) == 0) {
    if(function.hasPersonalityFn())llvm::report_fatal_error("BPF component cannot preserve exception unwinding");
    for(auto &instruction:llvm::instructions(function))
     if(instruction.isEHPad() || llvm::isa<llvm::InvokeInst,llvm::ResumeInst>(instruction))
      llvm::report_fatal_error("BPF component cannot preserve exception unwinding");
    if(function.hasFnAttribute(llvm::Attribute::UWTable)) {
     function.removeFnAttr(llvm::Attribute::UWTable);changed=true;
    }
    if(!function.doesNotThrow()) {
     function.addFnAttr(llvm::Attribute::NoUnwind);changed=true;
    }
   }
   auto *scope = function.getSubprogram();
   if (function.isDeclaration() || !scope) continue;
   if (scope->getName() == function.getName() && scope->getLinkageName() == function.getName()) continue;
   auto *revised = llvm::DISubprogram::getDistinct(module.getContext(),
    scope->getScope(), function.getName(), function.getName(), scope->getFile(), scope->getLine(),
    scope->getType(), scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
    scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
    scope->getTemplateParams(), scope->getDeclaration(), nullptr, scope->getThrownTypes(),
    scope->getAnnotations(), scope->getTargetFuncName());
   ebpfos::rebaseDebugSubprogram(function, revised); changed = true;
  }
  return changed ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
 }
};
struct AtomicSuccessBranches : llvm::PassInfoMixin<AtomicSuccessBranches> {
 llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
  return ebpfos::lowerAtomicSuccessBranches(module)
      ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
 }
};
struct CodeAddressArguments : llvm::PassInfoMixin<CodeAddressArguments> {
 llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
  return component_link::lowerCodeAddressArguments(module)
      ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
 return {LLVM_PLUGIN_API_VERSION, "component-elf-preparation", LLVM_VERSION_STRING,
  [](llvm::PassBuilder &builder) {
   builder.registerPipelineParsingCallback([](llvm::StringRef name, llvm::ModulePassManager &passes,
    llvm::ArrayRef<llvm::PassBuilder::PipelineElement>) {
     if (name == "ebpfos-strong-atomic-branches") {
      passes.addPass(AtomicSuccessBranches()); return true;
     }
     if (name == "ebpfos-code-address-arguments") {
      passes.addPass(CodeAddressArguments()); return true;
     }
     if (name != "ebpfos-component-elf") return false;
     passes.addPass(ElfPrepare()); return true;
   });
  }};
}
