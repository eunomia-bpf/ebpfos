// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <stdint.h>
// Compare the observed saving rate with paid qualification, without overflow
// or rounding a positive forecast into a false break-even decision.
static inline bool agent_cost_fits(uint64_t qualification_ns,
                                  uint64_t observed_saving_ns,
                                  uint64_t observed_units,
                                  uint64_t remaining_units) {
 return observed_units && observed_saving_ns &&
        (static_cast<unsigned __int128>(observed_saving_ns) * remaining_units >
         static_cast<unsigned __int128>(qualification_ns) * observed_units);
}
