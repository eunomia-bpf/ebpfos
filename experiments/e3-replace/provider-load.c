// SPDX-License-Identifier: MIT
/* Guest verifier probe for the clean pipe provider and L1 effects. */
#include "ebpfos-elf.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include "../../components/clean/pipe/state.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static const char *const effect_symbols[] = {
	"bpf_ebpfos_effect_lock",
	"bpf_ebpfos_effect_unlock",
	"bpf_ebpfos_effect_sequence",
	"bpf_ebpfos_effect_wait",
	"bpf_ebpfos_effect_wake",
	"bpf_ebpfos_effect_copy_from_iter",
	"bpf_ebpfos_effect_copy_to_iter",
};

int main(int argc, char **argv)
{
	struct ebpfos_ioc_policy_activate activation = {};
	struct ebpfos_verifier_diagnostic diagnostic = {};
	struct ebpfos_program_load_opts options = {};
	struct ebpfos_kfunc_relocation effects[7] = {};
	static struct ebpfos_pipe_v1_state initial = {
		.magic = EBPFOS_PIPE_V1_MAGIC,
		.readers = 1, .writers = 1,
	};
	char log[256 * 1024] = {};
	uint32_t key = 0;
	int control, policy, map, program;
	ssize_t got;

	if (argc != 8)
		return 2;
	for (int i = 0; i < 7; ++i) {
		effects[i].symbol = effect_symbols[i];
		effects[i].btf_id = strtoul(argv[i + 1], NULL, 10);
		if (!effects[i].btf_id)
			return 2;
	}
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	policy = open("/opt/e3/policy.bin", O_RDONLY | O_CLOEXEC);
	if (control < 0 || policy < 0)
		return 2;
	got = read(policy, &activation.record, sizeof(activation.record));
	close(policy);
	if (got != sizeof(activation.record) ||
	    ioctl(control, EBPFOS_IOC_POLICY_ACTIVATE, &activation)) {
		perror("activate E3 test policy");
		return 1;
	}
	map = ebpfos_create_array_map(sizeof(key), sizeof(initial), 1, 0);
	if (map < 0 || ebpfos_map_update(map, &key, &initial, BPF_ANY) ||
	    ebpfos_map_freeze(map)) {
		perror("create provider state");
		return 1;
	}
	diagnostic.log = log;
	diagnostic.log_capacity = sizeof(log);
	options.prog_type = BPF_PROG_TYPE_SYSCALL;
	options.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT;
	options.map_symbol = "pipe_state";
	options.map_fd = map;
	options.kfuncs = effects;
	options.kfunc_count = 7;
	options.diagnostic = &diagnostic;
	program = ebpfos_load_program("/opt/e3/pipe-v1.bpf.o",
		"syscall/ebpfos_component_call", &options);
	if (program < 0) {
		printf("E3_PROVIDER_LOAD_FAIL errno=%d log_size=%zu\n%s\n",
		       errno, diagnostic.log_size, log);
		return 1;
	}
	printf("E3_PROVIDER_LOAD_PASS program_fd=%d state_bytes=%zu verifier=stock\n",
	       program, sizeof(initial));
	close(program);
	close(map);
	close(control);
	return 0;
}
