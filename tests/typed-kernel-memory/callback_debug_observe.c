// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
volatile uint64_t callback_debug_effects;
uint64_t callback_debug_observe(uint64_t value) {
 ++callback_debug_effects;return value*33+17;
}
