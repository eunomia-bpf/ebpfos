// SPDX-License-Identifier: MIT
/* Guest check: non-consuming shmem export, frozen map, stock verifier load. */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include "export_import.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_fops_route.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static const char *const effects[] = {
	"bpf_ebpfos_effect_lock",
	"bpf_ebpfos_effect_unlock",
	"bpf_ebpfos_effect_copy_from_iter",
	"bpf_ebpfos_effect_copy_to_iter",
};

static struct ebpfos_tmpfs_state snapshot;
static struct ebpfos_tmpfs_state imported;
static char log_buffer[256 * 1024];

int main(int argc, char **argv)
{
	struct ebpfos_ioc_policy_activate activation = {};
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = log_buffer,
		.log_capacity = sizeof(log_buffer),
	};
	struct ebpfos_program_load_opts options = {};
	struct ebpfos_kfunc_relocation relocations[4] = {};
	const char contents[] = "EBPFOS\n";
	struct ebpfos_fops_route_request route = {
		.handle = 0x544d504653303031ULL,
		.role = 0x544d504653524f4cULL,
	};
	char readback[sizeof(contents)] = {};
	int control, policy, file, map, program, route_control;
	uint32_t key = 0;
	ssize_t got;

	if (argc != 5)
		return 2;
	for (int i = 0; i < 4; ++i) {
		relocations[i].symbol = effects[i];
		relocations[i].btf_id = strtoul(argv[i + 1], NULL, 10);
		if (!relocations[i].btf_id)
			return 2;
	}
	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	policy = open("/opt/tmpfs/policy.bin", O_RDONLY | O_CLOEXEC);
	if (control < 0 || policy < 0) {
		perror("open control/policy");
		return 1;
	}
	got = read(policy, &activation.record, sizeof(activation.record));
	close(policy);
	if (got != sizeof(activation.record) ||
	    ioctl(control, EBPFOS_IOC_POLICY_ACTIVATE, &activation)) {
		perror("activate policy");
		return 1;
	}
	file = open("/tmp/hello", O_CREAT | O_TRUNC | O_RDWR | O_CLOEXEC, 0600);
	if (file < 0 || write(file, contents, sizeof(contents) - 1) !=
							 sizeof(contents) - 1 ||
	    lseek(file, 3, SEEK_SET) != 3 ||
	    ebpfos_tmpfs_snapshot_linux_fd(file, &snapshot) ||
	    lseek(file, 0, SEEK_CUR) != 3 ||
	    snapshot.size != sizeof(contents) - 1 ||
	    memcmp(snapshot.bytes, contents, sizeof(contents) - 1)) {
		perror("export shmem file without consuming offset");
		return 1;
	}
	map = ebpfos_create_array_map(sizeof(key), sizeof(snapshot), 1, 0);
	if (map < 0 || ebpfos_tmpfs_import_map(map, &snapshot) ||
	    ebpfos_map_freeze(map)) {
		perror("create/import/freeze state map");
		return 1;
	}
	options.prog_type = BPF_PROG_TYPE_SYSCALL;
	options.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT;
	options.map_symbol = "tmpfs_state";
	options.map_fd = map;
	options.kfuncs = relocations;
	options.kfunc_count = 4;
	options.diagnostic = &diagnostic;
	program = ebpfos_load_program("/opt/tmpfs/tmpfs_file.bpf.o",
				      "syscall/ebpfos_component_call", &options);
	if (program < 0) {
		printf("TMPFS_VERIFIER_LOAD_FAIL errno=%d log_size=%zu\n%s\n",
		       errno, diagnostic.log_size, log_buffer);
		return 1;
	}
	if (ebpfos_tmpfs_export_map(map, &imported) ||
	    imported.size != snapshot.size ||
	    memcmp(imported.bytes, snapshot.bytes, imported.size)) {
		perror("export imported component map");
		return 1;
	}
	printf("TMPFS_VERIFIER_LOAD_PASS program_fd=%d state_bytes=%zu "
	       "file_size=%u offset=3 map_roundtrip=1\n", program,
	       sizeof(snapshot), snapshot.size);
	route_control = open("/dev/ebpfos-route", O_RDWR | O_CLOEXEC);
	route.fd = file;
	if (route_control < 0 ||
	    ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_ATTACH, &route) ||
	    pread(file, readback, sizeof(contents) - 1, 0) !=
						 sizeof(contents) - 1 ||
	    memcmp(readback, contents, sizeof(contents) - 1) ||
	    fcntl(file, F_SETFL, O_APPEND) ||
	    write(file, "!", 1) != 1 ||
	    ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_STATS, &route) ||
	    route.linux_entries != 2 ||
	    ioctl(route_control, EBPFOS_FOPS_ROUTE_IOC_DETACH, &route)) {
		perror("routed Linux tmpfs diagnostic");
		return 1;
	}
	printf("TMPFS_ROUTE_LINUX_PASS entries=%llu\n",
	       (unsigned long long)route.linux_entries);
	close(route_control);
	close(program);
	close(map);
	close(file);
	close(control);
	return 0;
}
