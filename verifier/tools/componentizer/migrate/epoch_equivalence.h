// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"
#include "llvm/Support/JSON.h"
namespace ebpfos::migrate {
// Standalone epoch comparison, unconnected to native preparation.
llvm::json::Object compareEpochModules(llvm::Module &original,const llvm::json::Object &originalRecords,
                                     llvm::Module &candidate,const llvm::json::Object &candidateRecords);
}
