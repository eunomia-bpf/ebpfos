// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_debug_types.h"
#include "../native_set/forwarded_trusted_arguments.h"
#include <cstdlib>

namespace component_link {
// Linking can first expose a compiled consumer's checked object requirement.
// Reuse the source/layout analysis to make it a precondition of its forwarder;
// every caller still has to satisfy that requirement. Pointer loads acquire
// no lifetime or trust, and explicit source contracts remain in force.
inline unsigned reconcileObjectArguments(llvm::Module &module,const char *path) {
  ebpfos::ImageTypes types(path,module.getDataLayout());
  llvm::DIBuilder debug(module,true);
  auto *file=debug.createFile("linked-object-arguments","/");
  ebpfos::DebugTypes descriptions(types,debug,file,true);
  unsigned count=ebpfos::native_set::describeForwardedTrustedArguments(module,types,
      [&](unsigned id)->llvm::DIType * {
        auto *type=descriptions.get(id);
        return descriptions.supported ? type:nullptr;
      });
  debug.finalize();
  return count;
}
}
