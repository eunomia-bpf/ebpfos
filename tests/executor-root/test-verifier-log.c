// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"

#include <errno.h>
#include <stdint.h>
#include <stdio.h>

static int rejected(uint32_t true_size, size_t current, int expected)
{
	size_t retry = 123;

	errno = 0;
	if (!ebpfos_verifier_log_retry_size(true_size, current, &retry) ||
	    errno != expected || retry) {
		fprintf(stderr,
			"verifier log retry accepted invalid size true=%u current=%zu errno=%d retry=%zu\n",
			true_size, current, errno, retry);
		return 1;
	}
	return 0;
}

int main(void)
{
	size_t retry = 0;

	if (ebpfos_verifier_log_retry_size(76952417U, 16U << 20, &retry) ||
	    retry != 76955648U)
		return 1;
	if (rejected(16U << 20, 16U << 20, EINVAL) ||
	    rejected((128U << 20) + 1U, 16U << 20, E2BIG) ||
	    rejected(UINT32_MAX, 16U << 20, E2BIG))
		return 1;
	errno = 0;
	if (!ebpfos_verifier_log_retry_size(76952417U, 16U << 20, NULL) ||
	    errno != EINVAL)
		return 1;
	puts("EXECUTOR_ROOT_VERIFIER_LOG_PASS adaptive=1 exact_retry=1 cap_mib=128 overflow=REJECTED");
	return 0;
}
