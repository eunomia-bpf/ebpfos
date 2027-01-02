// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
extern uint64_t callback_debug_observe(uint64_t);
__attribute__((noinline)) uint64_t callback_debug_counted(uint64_t token,uint64_t seed) {
 // Compile this control with scalar promotion only: retaining this exact
 // pointer representation round trip selects the static callback path.
 uint64_t bits=(uintptr_t)(void *)(uintptr_t)token;
 for(unsigned i=0;i<10000;++i)
  seed=callback_debug_observe(seed^bits)+i;
 return seed;
}
