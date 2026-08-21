// SPDX-License-Identifier: MIT
#include <errno.h>
#include <linux/ebpfos.h>

#include "ebpfos-package.h"

int main(void)
{
	struct ebpfos_ioc_admission_seal request;
	struct ebpfos_ioc_state_adapter_seal adapter;

	errno = 0;
	if (!ebpfos_prepared_component_build_seal(NULL, &request) ||
	    errno != EINVAL)
		return 1;
	errno = 0;
	if (!ebpfos_prepared_state_adapter_build_seal(NULL, &adapter) ||
	    errno != EINVAL)
		return 1;
	return 0;
}
