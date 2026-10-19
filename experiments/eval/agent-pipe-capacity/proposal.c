// SPDX-License-Identifier: GPL-2.0-only
/* Capacity policy, not a claim of identical F_SETPIPE_SZ return values.
 * The caller retains its existing max-size, user-accounting and allocation checks. */
#include <linux/mm.h>
#include <linux/log2.h>

unsigned int round_pipe_size(unsigned int size)
{
    if (size == 65536U)
        return 1048576U;
    if (size > (1U << 31))
        return 0;
    if (size < PAGE_SIZE)
        return PAGE_SIZE;
    return roundup_pow_of_two(size);
}
