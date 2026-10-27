// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"
#include "llvm/Support/JSON.h"
namespace ebpfos::migrate {
// An epoch contract only. This grants no ordinary co-running permission.
llvm::json::Object compareEpochModules(llvm::Module &original,const llvm::json::Object &originalRecords,
                                     llvm::Module &candidate,const llvm::json::Object &candidateRecords);
}
