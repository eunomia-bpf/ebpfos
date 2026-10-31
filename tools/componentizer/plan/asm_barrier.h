// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"

namespace ebpfos {
// An empty source template emits no machine instruction. Operand flow,
// clobbers, branches and the consumer's proof domain remain separate facts.
inline bool emptyAssemblyTemplate(llvm::StringRef text) {
 return text.trim().empty();
}
}
