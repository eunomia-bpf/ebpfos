// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "image_nonnull_assembly.h"
#include "image_global_pointer_cells.h"

namespace ebpfos {
// Run only on the complete source image, before native bodies are replaced.
// Later extraction may re-infer its smaller call graph; retain this original
// source fact separately until BTF emission checks every remaining BPF caller.
// This adds neither an LLVM nonnull promise nor trust, bounds or lifetime.
inline ImageNonnullResult retainClosedImageNonnullArguments(llvm::Module &module) {
  for(llvm::Function &function:module)
    for(llvm::Argument &argument:function.args())
      function.removeParamAttr(argument.getArgNo(),ClosedImageNonnullAttribute);
  ImageNonnullOptions options;options.completeImage=true;
  auto assembly=collectImageNonnullAssembly(module);
  options.openCallers=[&](const llvm::Function &function){return assembly.opens(function);};
  ImageGlobalCellOptions cellOptions;cellOptions.completeImage=true;
  auto cells=collectImageGlobalPointerCells(module,cellOptions);
  options.nonnullGlobalLoad=[&](const llvm::LoadInst &load){return globalCellNonnullAt(load,cells);};
  auto result=inferImageNonnullArguments(module,options);
  for(auto &record:result.arguments)if(record.inferred)
    record.function->addParamAttr(record.argument,
        llvm::Attribute::get(module.getContext(),ClosedImageNonnullAttribute));
  return result;
}
} // namespace ebpfos
