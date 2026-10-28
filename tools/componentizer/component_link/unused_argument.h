// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/Function.h>
#include <llvm/IR/IntrinsicInst.h>

namespace component_link {
inline bool unusedNativeArgument(const llvm::Argument &argument) {
  return llvm::all_of(argument.users(),[](const llvm::User *user) {
    return llvm::isa<llvm::DbgInfoIntrinsic>(user);
  });
}
}
