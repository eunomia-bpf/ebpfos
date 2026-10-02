// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <unistd.h>

#define INSN(C, D, S, O, I) ((struct bpf_insn){ .code = C, .dst_reg = D, .src_reg = S, .off = O, .imm = I })

static const char *const names[] = {
	"__trace_set_current_state", "capable", "kfree", "alloc_pages_noprof",
	"bio_endio", "dev_lstats_read", "ether_setup",
	"bpf_arena_alloc_pages", /* generic registered control */
};
#define PROVIDER_COUNT 7
static char log_buf[1 << 16];

int main(void)
{
	struct btf *btf = btf__load_vmlinux_btf();
	struct utsname uts;
	unsigned attempted = 0, missing = 0, admitted = 0, not_allowed = 0;
	int control_reached_args = 0;

	if (!btf) {
		puts("CALLABLE_FAIL vmlinux_btf");
		return 1;
	}
	uname(&uts);
	printf("CALLABLE_GUEST kernel=%s\n", uts.release);
	for (unsigned i = 0; i < sizeof(names) / sizeof(names[0]); i++) {
		const char *kind = i == PROVIDER_COUNT ? "CONTROL" : "CALLABLE";
		struct bpf_insn insns[] = {
			INSN(BPF_ALU64 | BPF_MOV | BPF_K, 0, 0, 0, 0),
			INSN(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KFUNC_CALL, 0, 0),
			INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
		};
		union bpf_attr attr = {};
		int id = btf__find_by_name_kind(btf, names[i], BTF_KIND_FUNC);
		int fd, error;

		if (id <= 0) {
			printf("%s name=%s btf=missing\n", kind, names[i]);
			if (i < PROVIDER_COUNT)
				missing++;
			continue;
		}
		insns[1].imm = id;
		attr.prog_type = BPF_PROG_TYPE_SYSCALL;
		attr.prog_flags = BPF_F_SLEEPABLE;
		attr.insns = (uintptr_t)insns;
		attr.insn_cnt = sizeof(insns) / sizeof(insns[0]);
		attr.license = (uintptr_t)"GPL";
		attr.log_buf = (uintptr_t)log_buf;
		attr.log_size = sizeof(log_buf);
		attr.log_level = 1;
		memset(log_buf, 0, sizeof(log_buf));
		errno = 0;
		fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attr, sizeof(attr));
		error = errno;
		printf("%s name=%s id=%d load=%d errno=%d\n", kind, names[i], id, fd, error);
		printf("%s_LOG_BEGIN %s\n%s\n%s_LOG_END %s\n",
		       kind, names[i], log_buf, kind, names[i]);
		if (i < PROVIDER_COUNT && strstr(log_buf, "is not allowed"))
			not_allowed++;
		if (i == PROVIDER_COUNT && strstr(log_buf, "isn't map pointer"))
			control_reached_args = 1;
		if (fd >= 0) {
			if (i < PROVIDER_COUNT)
				admitted++;
			close(fd);
		}
		if (i < PROVIDER_COUNT)
			attempted++;
	}
	printf("CALLABLE_SUMMARY attempted=%u missing=%u admitted=%u not_allowed=%u control_reached_args=%d\n",
	       attempted, missing, admitted, not_allowed, control_reached_args);
	btf__free(btf);
	return attempted + missing != PROVIDER_COUNT;
}
