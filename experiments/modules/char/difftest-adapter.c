// SPDX-License-Identifier: MIT
/* Lane M3 differential adapter: drives tools/difftest's char kind against the
 * source-derived mem.c provider through the live-fd fops route.
 *
 * The route intercepts read/write/read_iter/write_iter/llseek on an attached
 * fd, so after ATTACH + publish + SWITCH the adapter's operations are plain
 * syscalls; the kernel dispatches them to the compiled component. Publication
 * is cached per device because the differential trace reopens freely. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/uio.h>
#include <unistd.h>

#include "char_adapter.h"
#include "ebpfos-elf.h"

#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>

#define NDEV 3

#ifdef M3_PACKAGE_EFFECT_NAMES
#include "effect-names.h"
#else
static const char *const effect_names[] = {
	"bpf_ebpfos_effect_current_handle",
	"bpf_ebpfos_effect_iter_advance",
	"bpf_ebpfos_effect_iter_zero",
	"bpf_ebpfos_effect_clear_user",
	"bpf_ebpfos_effect_signal_pending",
	"bpf_ebpfos_effect_task_flags",
	"bpf_ebpfos_effect_cond_resched",
};
#endif
#define EFFECT_COUNT (sizeof(effect_names) / sizeof(effect_names[0]))
static const char *const dev_path[NDEV] = { "/dev/null", "/dev/zero",
					    "/dev/full" };

static char verifier_log[256 * 1024];
static int route = -1, control = -1, activated;
static int published[NDEV];

struct mc_state {
	int fd;
	int dev;
};

static int read_exact(const char *path, void *buf, size_t size)
{
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	ssize_t got = fd < 0 ? -1 : read(fd, buf, size);

	if (fd >= 0)
		close(fd);
	return got == (ssize_t)size ? 0 : -1;
}

static int route_call(int fd, unsigned long cmd, uint32_t flags,
		      struct ebpfos_fops_route_request *req)
{
	req->fd = fd;
	req->flags = flags;
	return ioctl(route, cmd, req);
}

/* One-time: open route and admission control. */
static int mc_init(void)
{
	if (activated)
		return 0;
	route = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (route < 0 || control < 0)
		return -1;
	activated = 1;
	return 0;
}

static int mc_publish(uint64_t handle, uint64_t role)
{
	uint32_t ids[EFFECT_COUNT];
	struct ebpfos_kfunc_relocation effects[EFFECT_COUNT] = {};
	struct ebpfos_ioc_admission_seal seal = { .map_fd = -1, .admission_fd = -1 };
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = verifier_log, .log_capacity = sizeof(verifier_log),
	};
	struct ebpfos_program_load_opts options = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1, .diagnostic = &diagnostic,
		.kfuncs = effects, .kfunc_count = EFFECT_COUNT,
	};
	struct ebpfos_ioc_root_publish publish = {
		.version = 1, .object_id = handle, .target_epoch = 1,
		.role_count = 1, .roles = {{ .role_type = role }},
	};
	size_t i;

	if (read_exact("/opt/m3/effect-ids.bin", ids, sizeof(ids)))
		return -1;
	for (i = 0; i < EFFECT_COUNT; i++) {
		effects[i].symbol = effect_names[i];
		effects[i].btf_id = ids[i];
	}
	seal.prog_fd = ebpfos_load_program("/opt/m3/char-provider.bpf.o",
		"syscall/ebpfos_component_call", &options);
	if (seal.prog_fd < 0)
		return -1;
	if (read_exact("/opt/m3/provider.descriptor.bin", &seal.descriptor,
		       sizeof(seal.descriptor)) ||
	    ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal))
		return -1;
	publish.roles[0].admission_fd = seal.admission_fd;
	return ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish);
}

static void *mc_open(int dev, int flags)
{
	static const int oflag[] = { O_RDONLY, O_WRONLY, O_RDWR };
	struct mc_state *s;
	struct ebpfos_fops_route_request req = {};
	int fd;

	if (dev < DT_DEV_NULL || dev >= NDEV)
		return NULL;
	if (mc_init())
		return NULL;
	fd = open(dev_path[dev], oflag[flags] | O_CLOEXEC);
	if (fd < 0)
		return NULL;
	req.handle = UINT64_C(0xe4000001) + (uint64_t)dev;
	req.role = UINT64_C(0xe4000101) + (uint64_t)dev;
	if (route_call(fd, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED, &req))
		goto fail;
	if (!published[dev]) {
		if (mc_publish(req.handle, req.role))
			goto fail;
		published[dev] = 1;
	}
	if (route_call(fd, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0, &req) ||
	    route_call(fd, EBPFOS_FOPS_ROUTE_IOC_SWITCH,
		       EBPFOS_FOPS_ROUTE_F_COMPONENT, &req) ||
	    route_call(fd, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0, &req))
		goto fail;
	s = malloc(sizeof(*s));
	if (!s)
		goto fail;
	s->fd = fd;
	s->dev = dev;
	return s;
fail:
	close(fd);
	return NULL;
}

static long mc_read(void *st, void *buf, size_t len, int nonblock)
{
	(void)nonblock;		/* mem.c never blocks */
	return read(((struct mc_state *)st)->fd, buf, len);
}

static long mc_write(void *st, const void *buf, size_t len, int nonblock)
{
	(void)nonblock;
	return write(((struct mc_state *)st)->fd, buf, len);
}

static long mc_lseek(void *st, long off, int whence)
{
	return (long)lseek(((struct mc_state *)st)->fd, (off_t)off, whence);
}

static int mc_iov(struct iovec *iov, const char *buf, const size_t *lens,
		  unsigned n)
{
	unsigned i;
	const char *p = buf;

	if (n > 8)
		return -1;
	for (i = 0; i < n; i++) {
		iov[i].iov_base = (void *)p;
		iov[i].iov_len = lens[i];
		p += lens[i];
	}
	return 0;
}

static long mc_readv(void *st, const char *bufs, const size_t *lens,
		     unsigned n, int nonblock)
{
	struct iovec iov[8];

	(void)nonblock;
	if (mc_iov(iov, bufs, lens, n)) {
		errno = EINVAL;
		return -1;
	}
	return readv(((struct mc_state *)st)->fd, iov, (int)n);
}

static long mc_writev(void *st, const char *data, const size_t *lens,
		      unsigned n, int nonblock)
{
	struct iovec iov[8];

	(void)nonblock;
	if (mc_iov(iov, data, lens, n)) {
		errno = EINVAL;
		return -1;
	}
	return writev(((struct mc_state *)st)->fd, iov, (int)n);
}

static void mc_close(void *st)
{
	struct mc_state *s = st;
	struct ebpfos_fops_route_request req = {};

	if (!s)
		return;
	/* stderr only: the differential compares stdout, so this proof that
	 * the route dispatched to the component does not perturb the trace.
	 * linux_entries counts native fallbacks (reset at attach); the trace's
	 * I/O is all within the component size cap, so it must be zero. */
	req.fd = s->fd;
	if (!ioctl(route, EBPFOS_FOPS_ROUTE_IOC_STATS, &req))
		fprintf(stderr, "M3_FOPS_STATS linux=%llu\n",
			(unsigned long long)req.linux_entries);
	else
		fprintf(stderr, "M3_FOPS_STATS_FAIL errno=%d\n", errno);
	route_call(s->fd, EBPFOS_FOPS_ROUTE_IOC_DETACH, 0, &req);
	close(s->fd);
	free(s);
}

const struct char_adapter *difftest_component_char_adapter(void)
{
	static const struct char_adapter a = {
		.name = "m3-component",
		.open = mc_open,
		.read = mc_read,
		.write = mc_write,
		.lseek = mc_lseek,
		.close = mc_close,
		.readv = mc_readv,
		.writev = mc_writev,
	};
	return &a;
}
