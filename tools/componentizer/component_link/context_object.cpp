// SPDX-License-Identifier: GPL-2.0-only
// Place source members in caller context while preserving independently checked
// reader contracts. Making an untrusted reader static erases its BTF entry
// contract; an address reloaded from component storage then becomes a scalar
// at its next dereference. The reader body still verifies independently.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/IPO/Internalize.h"
#include "llvm/Passes/PassBuilder.h"
#include "../idioms/scalar_shift_counts.h"
#include "../debug_linkage.h"
#include <set>
#include <string>
static void pointerSelections(llvm::Module &module) {
 llvm::SmallVector<llvm::SelectInst *,16> selections;
 for(auto &function:module)for(auto &instruction:llvm::instructions(function))
  if(auto *select=llvm::dyn_cast<llvm::SelectInst>(&instruction))
   if(select->getType()->isPointerTy())selections.push_back(select);
 // Run after ordinary optimization: the BPF selector can implement a
 // pointer/NULL select as an integer mask, losing the pointer capability.
 // Keep the actual alternatives in branches and a PHI, with no arm moved,
 // no speculative load, and no integer representation of a pointer.
 for(auto *select:selections) {
  auto *before=select->getParent();auto *function=before->getParent();
  auto *join=before->splitBasicBlock(select,"pointer.choice.join");
  before->getTerminator()->eraseFromParent();
  auto *yes=llvm::BasicBlock::Create(module.getContext(),"pointer.choice.yes",function,join);
  auto *no=llvm::BasicBlock::Create(module.getContext(),"pointer.choice.no",function,join);
  llvm::IRBuilder<> builder(before);builder.SetCurrentDebugLocation(select->getDebugLoc());
  builder.CreateCondBr(select->getCondition(),yes,no);
  builder.SetInsertPoint(yes);builder.CreateBr(join);builder.SetInsertPoint(no);builder.CreateBr(join);
  auto *phi=llvm::PHINode::Create(select->getType(),2,"pointer.choice",select);
  phi->setDebugLoc(select->getDebugLoc());phi->addIncoming(select->getTrueValue(),yes);phi->addIncoming(select->getFalseValue(),no);
  select->replaceAllUsesWith(phi);select->eraseFromParent();
 }
 if(!selections.empty())llvm::errs()<<"context_pointer_selections "<<selections.size()<<'\n';
}
int main(int argc,char **argv) {
 if(argc<4){llvm::errs()<<"usage: context-object INPUT.bc OUTPUT.bc [--scalar-computations] EXPORT...\n";return 2;}
 llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
 auto module=llvm::parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],llvm::errs());return 1;}
 bool outline=std::string(argv[3])=="--scalar-computations";
 if(outline){llvm::ModuleAnalysisManager analyses;ebpfos::ScalarComputations().run(*module,analyses);}
 pointerSelections(*module);
 std::set<std::string> exports(argv+(outline?4:3),argv+argc);
 llvm::internalizeModule(*module,[&](const llvm::GlobalValue &value){
  auto *function=llvm::dyn_cast<llvm::Function>(&value);
  // Preserve independent checking for a public, memory-free scalar
  // computation. Giving it caller context repeats its branch tree at each
  // source loop visit. Its global entry accepts every scalar input and
  // grants no pointer or field authority.
  auto scalar=[](llvm::Type *type){return type->isIntegerTy(32)||type->isIntegerTy(64);};
  bool calculation=function && !function->hasLocalLinkage() && !function->isVarArg() &&
    function->doesNotAccessMemory() && scalar(function->getReturnType());
  if(calculation)for(auto &argument:function->args())calculation&=scalar(argument.getType());
  return exports.count(value.getName().str()) ||
    calculation || (function && function->hasFnAttribute("ebpfos.checked.read"));
 });
 // Cloning a source entry can copy its ELF section onto a generated helper.
 // Only the declared roots are programs; their callees belong to .text.
 // Keep external native declarations in .ksyms for checked relocation.
 for (llvm::Function &function : *module)
  if (!function.isDeclaration() && !exports.count(function.getName().str()) &&
      function.hasSection() && function.getSection() != ".text")
   function.setSection(".text");
 // Generated helpers can already be internal before this tool runs. LLVM's
 // internalizer then leaves their stale public debug scope untouched, and
 // libbpf drops the unmatched global FUNC while relocating .BTF.ext to ID 0.
 for (llvm::Function &function : *module)
  ebpfos::normalizeDebugLinkage(function);
 std::error_code error;llvm::raw_fd_ostream output(argv[2],error,llvm::sys::fs::OF_None);
 if(error){llvm::errs()<<error.message()<<'\n';return 1;}
 llvm::WriteBitcodeToFile(*module,output);return 0;
}
