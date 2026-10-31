// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"
namespace ebpfos::binding_domains {
using llvm::StringRef;
inline constexpr const char *sourceKinds[]={"task","softirq","hardirq","nmi","boot"};
inline constexpr unsigned sourceKindCount=sizeof(sourceKinds)/sizeof(*sourceKinds);
inline constexpr unsigned allSourceContextStates=(1U<<(sourceKindCount*2))-1;
inline unsigned contextKind(StringRef name) {
 for(unsigned k=0;k<sourceKindCount;k++)if(name==sourceKinds[k])return 1U<<k;
 return 0;
}
}
