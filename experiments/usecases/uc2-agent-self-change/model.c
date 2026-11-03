#include "native_types.h"

/* UC2_ID fast path: valid only for a single process whose credentials are invariant. */
long __x64_sys_getuid(const struct pt_regs *regs)
{
	(void)regs;
	return (long)UC2_ID;
}
