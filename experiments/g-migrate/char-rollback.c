// SPDX-License-Identifier: GPL-2.0
/* Continue M3's live stateless-provider oracle after its first publication. */
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <linux/ebpfos_root.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int route_call(int control, unsigned long command,
		      struct ebpfos_fops_route_request *request, uint32_t flags)
{
	request->flags = flags;
	return ioctl(control, command, request);
}

int main(void)
{
	struct ebpfos_fops_route_request route_request = {
		.handle = UINT64_C(0xe4000001),
		.role = UINT64_C(0xe4000101),
	};
	struct ebpfos_ioc_root_publish fault = {
		.version = 1,
		.object_id = UINT64_C(0xe4000001),
		.expected_epoch = 1,
		.target_epoch = 2,
		.role_count = 1,
		.roles = {{.admission_fd = -1,
			   .role_type = UINT64_C(0xe4000101)}},
	};
	char bytes[64] = {};
	int route = open("/dev/ebpfos-route", O_RDWR);
	int control = open("/dev/ebpfos", O_RDWR);
	int target = open("/dev/null", O_RDWR);
	int fault_errno, rc = 1;

	if (route < 0 || control < 0 || target < 0) goto out;
	route_request.fd = target;
	if (route_call(route, EBPFOS_FOPS_ROUTE_IOC_ATTACH, &route_request,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED) ||
	    route_call(route, EBPFOS_FOPS_ROUTE_IOC_QUIESCE,
		       &route_request, 0)) goto out;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &fault) != -1 ||
	    !errno) goto out;
	fault_errno = errno;
	if (route_call(route, EBPFOS_FOPS_ROUTE_IOC_SWITCH, &route_request,
		       EBPFOS_FOPS_ROUTE_F_COMPONENT) ||
	    route_call(route, EBPFOS_FOPS_ROUTE_IOC_RESUME,
		       &route_request, 0) ||
	    read(target, bytes, sizeof(bytes)) != 0 ||
	    write(target, bytes, sizeof(bytes)) != sizeof(bytes) ||
	    route_call(route, EBPFOS_FOPS_ROUTE_IOC_STATS,
		       &route_request, 0) ||
	    route_request.linux_entries) goto out;
	if (route_call(route, EBPFOS_FOPS_ROUTE_IOC_QUIESCE,
		       &route_request, 0) ||
	    route_call(route, EBPFOS_FOPS_ROUTE_IOC_SWITCH,
		       &route_request, 0) ||
	    route_call(route, EBPFOS_FOPS_ROUTE_IOC_RESUME,
		       &route_request, 0) ||
	    write(target, bytes, sizeof(bytes)) != sizeof(bytes) ||
	    route_call(route, EBPFOS_FOPS_ROUTE_IOC_STATS,
		       &route_request, 0) ||
	    !route_request.linux_entries) goto out;
	printf("G_CHAR_PUBLISH_ROLLBACK_PASS fault_errno=%d compiled_survived=1 native_return=1\n",
	       fault_errno);
	rc = 0;
out:
	if (rc) printf("G_CHAR_PUBLISH_ROLLBACK_FAIL errno=%d\n", errno);
	if (route >= 0 && target >= 0) {
		route_call(route, EBPFOS_FOPS_ROUTE_IOC_RESUME,
			   &route_request, 0);
		route_call(route, EBPFOS_FOPS_ROUTE_IOC_DETACH,
			   &route_request, 0);
	}
	if (target >= 0) close(target);
	if (control >= 0) close(control);
	if (route >= 0) close(route);
	return rc;
}
