/* SPDX-License-Identifier: MIT */
#include "include/ebpfos_runtime.h"

#include <linux/ebpfos.h>
#include <sys/ioctl.h>

int ebpfos_runtime_kernel_quiesce(int control_fd, uint64_t handle,
	uint64_t expected_epoch)
{
	struct ebpfos_ioc_root_quiesce request = {
		.object_id = handle,
		.expected_epoch = expected_epoch,
	};

	return ioctl(control_fd, EBPFOS_IOC_ROOT_QUIESCE, &request);
}

int ebpfos_runtime_kernel_resume(int control_fd)
{
	return ioctl(control_fd, EBPFOS_IOC_ROOT_RESUME);
}
