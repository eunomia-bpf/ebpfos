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

static char log_buf[1 << 16];

struct probe_result {
	int found;
	int admitted;
	int not_allowed;
	int reached_args;
};

static struct probe_result probe(struct btf *btf, const char *name, const char *kind)
{
	struct bpf_insn insns[] = {
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, 0, 0, 0, 0),
		INSN(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KFUNC_CALL, 0, 0),
		INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};
	struct probe_result result = {};
	union bpf_attr attr = {};
	int id = btf__find_by_name_kind(btf, name, BTF_KIND_FUNC);
	int fd, error;

	if (id <= 0) {
		printf("%s name=%s btf=missing\n", kind, name);
		return result;
	}
	result.found = 1;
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
	printf("%s name=%s id=%d load=%d errno=%d\n", kind, name, id, fd, error);
	printf("%s_LOG_BEGIN %s\n%s\n%s_LOG_END %s\n",
	       kind, name, log_buf, kind, name);
	result.not_allowed = strstr(log_buf, "is not allowed") != NULL;
	result.reached_args = strstr(log_buf, "isn't map pointer") != NULL;
	result.admitted = fd >= 0;
	if (fd >= 0)
		close(fd);
	return result;
}

int main(int argc, char **argv)
{
	struct btf *btf;
	struct utsname uts;
	struct probe_result result;
	unsigned attempted = 0, missing = 0, admitted = 0, not_allowed = 0;
	char name[256];
	FILE *input;

	if (argc != 2 || !(input = fopen(argv[1], "r")))
		return 2;
	btf = btf__load_vmlinux_btf();

	if (!btf) {
		puts("CALLABLE_FAIL vmlinux_btf");
		return 1;
	}
	uname(&uts);
	printf("CALLABLE_GUEST kernel=%s\n", uts.release);
	while (fgets(name, sizeof(name), input)) {
		name[strcspn(name, "\r\n")] = '\0';
		if (!name[0])
			continue;
		result = probe(btf, name, "CALLABLE");
		if (!result.found)
			missing++;
		else
			attempted++;
		admitted += result.admitted;
		not_allowed += result.not_allowed;
	}
	fclose(input);
	result = probe(btf, "bpf_arena_alloc_pages", "CONTROL");
	printf("CALLABLE_SUMMARY attempted=%u missing=%u admitted=%u not_allowed=%u control_reached_args=%d\n",
	       attempted, missing, admitted, not_allowed, result.reached_args);
	btf__free(btf);
	return 0;
}
