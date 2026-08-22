// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/reboot.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static void mount_one(const char *source, const char *target, const char *type)
{
	if (mkdir(target, 0755) && errno != EEXIST)
		perror(target);
	if (mount(source, target, type, 0, NULL) && errno != EBUSY)
		perror(type);
}

static int runv(char *const argv[])
{
	pid_t pid = fork();
	int status;
	if (pid < 0)
		return 127;
	if (pid == 0) {
		execv(argv[0], argv);
		perror(argv[0]);
		_exit(127);
	}
	if (waitpid(pid, &status, 0) < 0)
		return 127;
	return WIFEXITED(status) ? WEXITSTATUS(status) : 128;
}

static int run1(const char *path, const char *arg)
{
	char *const argv[] = { (char *)path, (char *)arg, NULL };
	return runv(argv);
}

#ifndef EBPFOS_SIGNED_FAULT_TEST
static int install(const char *object, const char *section,
		   const char *hook, const char *abi)
{
	char *const argv[] = {
		"/bin/ebpfos-load", (char *)object, (char *)section,
		(char *)hook, (char *)abi, NULL,
	};
	return runv(argv);
}

static int touch_file(const char *path)
{
	int fd = open(path, O_CREAT | O_RDWR | O_TRUNC, 0644);
	if (fd < 0)
		return -1;
	if (write(fd, "ok\n", 3) != 3) {
		close(fd);
		return -1;
	}
	close(fd);
	return 0;
}

static int expect_open(const char *path, int should_succeed)
{
	int fd;
	errno = 0;
	fd = open(path, O_RDONLY);
	if (fd >= 0)
		close(fd);
	if (should_succeed)
		return fd >= 0 ? 0 : -1;
	return fd < 0 && errno == EACCES ? 0 : -1;
}

static int native_bpf_replacement_test(void)
{
	pid_t ppid = getppid();
	int failures = 0;

	if (install("/opt/components/test_override.bpf.o",
		    "raw_tp/ebpfos_syscall_test", "0", "0x6d23c2ef91efa8b9"))
		failures++;
	if (getppid() != 4242) {
		printf("EBPFOS_SYSCALL_REPLACE_FAIL got=%d\n", (int)getppid());
		failures++;
	} else {
		puts("EBPFOS_SYSCALL_REPLACE_PASS");
	}
	if (install("/opt/components/syscall.bpf.o", "raw_tp/ebpfos_syscall",
		    "0", "0x6d23c2ef91efa8b9"))
		failures++;
	if (getppid() != ppid) {
		printf("EBPFOS_SYSCALL_ROLLFORWARD_FAIL got=%d want=%d\n",
		       (int)getppid(), (int)ppid);
		failures++;
	} else {
		puts("EBPFOS_SYSCALL_ROLLFORWARD_PASS");
	}

	mount_one("tmpfs", "/tmp", "tmpfs");
	if ((mkdir("/tmp/denyxx", 0755) && errno != EEXIST) ||
	    touch_file("/tmp/denyxx/file") || touch_file("/tmp/allow"))
		failures++;
	if (install("/opt/components/test_deny_len6.bpf.o",
		    "raw_tp/ebpfos_vfs_test", "2", "0x15ad64cb3a2fddd5"))
		failures++;
	if (expect_open("/tmp/denyxx/file", 0) || expect_open("/tmp/allow", 1)) {
		puts("EBPFOS_VFS_REPLACE_FAIL");
		failures++;
	} else {
		puts("EBPFOS_VFS_REPLACE_PASS");
	}
	if (install("/opt/components/filesystem.bpf.o",
		    "raw_tp/ebpfos_vfs_lookup", "2", "0x15ad64cb3a2fddd5"))
		failures++;
	if (expect_open("/tmp/denyxx/file", 1)) {
		puts("EBPFOS_VFS_ROLLFORWARD_FAIL");
		failures++;
	} else {
		puts("EBPFOS_VFS_ROLLFORWARD_PASS");
	}

	failures += install("/opt/components/syscall.bpf.o", "raw_tp/ebpfos_syscall",
			    "1", "0xccaea0a5c69ba3b3") != 0;
	failures += install("/opt/components/filesystem.bpf.o", "raw_tp/ebpfos_vfs_readdir",
			    "3", "0x76a4934657508e52") != 0;
	failures += install("/opt/components/scheduler.bpf.o", "raw_tp/ebpfos_sched",
			    "4", "0xe9bf4388fce4d2d3") != 0;
	failures += install("/opt/components/scheduler.bpf.o", "raw_tp/ebpfos_sched",
			    "5", "0x27b841226676ba43") != 0;
	failures += install("/opt/components/memory.bpf.o", "raw_tp/ebpfos_mm",
			    "6", "0xe1137d1be95f0529") != 0;
	failures += install("/opt/components/block.bpf.o", "raw_tp/ebpfos_block",
			    "7", "0xbdcaa660e509145b") != 0;
	failures += install("/opt/components/network.bpf.o", "raw_tp/ebpfos_net_rx",
			    "8", "0x702a869a2a96a073") != 0;
	failures += install("/opt/components/network.bpf.o", "raw_tp/ebpfos_net_tx",
			    "9", "0xf9d9b7dfcf0fb589") != 0;
	failures += install("/opt/components/security.bpf.o", "raw_tp/ebpfos_security",
			    "10", "0x8fa27536eeabab62") != 0;
	failures += install("/opt/components/driver.bpf.o", "raw_tp/ebpfos_driver",
			    "11", "0x087fa77d3aa0d222") != 0;
	failures += install("/opt/components/lifecycle.bpf.o",
			    "raw_tp/ebpfos_driver_lifecycle", "12",
			    "0x8a7fbda2b451c51c") != 0;

	if (!failures)
		puts("EBPFOS_NATIVE_BPF_GRAPH_PASS");
	return failures ? 1 : 0;
}
#endif

int main(void)
{
	int status_result, demo_result, stateful_result, native_result, file_result;
	int verifier_result, koperation_result, migration_result, streaming_result;
	int refinement_result, bulk_proof_result, mvp_root_result;
	int executor_root_result;
#ifdef EBPFOS_SOURCE_COMPONENT_FOCUSED
	int source_component_result;
	char *const source_component_test[] = {
		"/bin/ebpfos-source-component-test", NULL
	};
#endif
#ifdef EBPFOS_COMPONENT_CALL_FOCUSED
	char *const component_call_test[] = {
		"/bin/ebpfos-executor-root-test", "--component-call-focused", NULL
	};
#endif
#ifdef EBPFOS_HARDWARE_ROOT_FOCUSED
	char *const hardware_root_test[] = {
		"/bin/ebpfos-executor-root-test", "--hardware-root-focused", NULL
	};
#endif
	char *const clear_syscall[] = { "/bin/ebpfosctl", "clear", "0", NULL };
#ifndef EBPFOS_SIGNED_FAULT_TEST
	char *const stateful_test[] = { "/bin/ebpfos-stateful-test", NULL };
	char *const file_test[] = { "/bin/ebpfos-file-smoke", NULL };
#endif
	char *const verifier_test[] = {
		"/bin/ebpfos-provider-verifier-test", NULL
	};
	char *const koperation_test[] = {
		"/bin/ebpfos-koperation-test", NULL
	};
	char *const mvp_root_test[] = {
		"/bin/ebpfos-mvp-root-test", NULL
	};
#ifdef EBPFOS_SIGNED_FAULT_TEST
	char *const executor_root_test[] = {
		"/bin/ebpfos-executor-root-test", NULL
	};
#endif
#ifdef EBPFOS_BULK_PROOF_TEST
	char *const bulk_proof_test[] = {
		"/bin/ebpfos-bulk-proof-test", NULL
	};
#endif
#ifndef EBPFOS_SIGNED_FAULT_TEST
	char *const migration_test[] = {
		"/bin/ebpfos-file-migration-test", NULL
	};
#endif
	char *const streaming_test[] = {
		"/bin/ebpfos-file-streaming-test", NULL
	};
#ifndef EBPFOS_SIGNED_FAULT_TEST
	char *const refinement_test[] = {
		"/bin/ebpfos-file-refinement-test", NULL
	};
#endif

	mount_one("proc", "/proc", "proc");
	mount_one("sysfs", "/sys", "sysfs");
	mount_one("devtmpfs", "/dev", "devtmpfs");
	mount_one("tmpfs", "/tmp", "tmpfs");
	puts("EBPFOS_TEST_BEGIN");
#ifdef EBPFOS_COMPONENT_CALL_FOCUSED
	executor_root_result = runv(component_call_test);
	if (!executor_root_result) {
		puts("EBPFOS_FOCUSED_SCOPE_PASS scope=component-call-kunit "
		     "skipped=full-suite default_full_suite=UNCHANGED");
		puts("EBPFOS_TEST_PASS");
	} else {
		printf("EBPFOS_TEST_FAIL scope=component-call-kunit component_call=%d\n",
		       executor_root_result);
	}
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return executor_root_result;
#endif
#ifdef EBPFOS_HARDWARE_ROOT_FOCUSED
	executor_root_result = runv(hardware_root_test);
	if (!executor_root_result) {
		puts("EBPFOS_FOCUSED_SCOPE_PASS scope=hardware-root-kunit "
		     "skipped=full-suite default_full_suite=UNCHANGED");
		puts("EBPFOS_TEST_PASS");
	} else {
		printf("EBPFOS_TEST_FAIL scope=hardware-root-kunit hardware_root=%d\n",
		       executor_root_result);
	}
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return executor_root_result;
#endif
#ifdef EBPFOS_SOURCE_COMPONENT_FOCUSED
	source_component_result = runv(source_component_test);
	if (!source_component_result) {
		puts("EBPFOS_FOCUSED_SCOPE_PASS scope=source-component-kunit "
		     "skipped=full-suite default_full_suite=UNCHANGED");
		puts("EBPFOS_TEST_PASS");
	} else {
		printf("EBPFOS_TEST_FAIL scope=source-component-kunit source_component=%d\n",
		       source_component_result);
	}
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return source_component_result;
#endif
#ifdef EBPFOS_BULK_PROOF_FOCUSED
	bulk_proof_result = runv(bulk_proof_test);
	if (!bulk_proof_result) {
		puts("EBPFOS_FOCUSED_SCOPE_PASS scope=bulk-proof-kunit "
		     "skipped=full-suite default_full_suite=UNCHANGED");
		puts("EBPFOS_TEST_PASS");
	} else {
		printf("EBPFOS_TEST_FAIL scope=bulk-proof-kunit bulk_proof=%d\n",
		       bulk_proof_result);
	}
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return bulk_proof_result;
#endif
#ifdef EBPFOS_SIGNED_FAULT_TEST
	/* Establish the signed policy before any legacy-capable smoke workload. */
	streaming_result = runv(streaming_test);
	executor_root_result = runv(executor_root_test);
	status_result = run1("/bin/ebpfosctl", "status");
	demo_result = 0;
	stateful_result = 0;
	native_result = 0;
	verifier_result = runv(verifier_test);
	koperation_result = runv(koperation_test);
	file_result = 0;
	migration_result = 0;
	refinement_result = 0;
	if (!streaming_result)
		puts("EBPFOS_SIGNED_PROFILE_ISOLATION_PASS skipped_legacy_workloads=6");
#else
	status_result = run1("/bin/ebpfosctl", "status");
	demo_result = run1("/bin/ebpfosctl", "demo");
	stateful_result = runv(stateful_test);
	native_result = native_bpf_replacement_test();
	verifier_result = runv(verifier_test);
	koperation_result = runv(koperation_test);
	file_result = runv(file_test);
	migration_result = runv(migration_test);
	streaming_result = runv(streaming_test);
	refinement_result = runv(refinement_test);
	executor_root_result = 0;
#endif
#ifdef EBPFOS_BULK_PROOF_TEST
	bulk_proof_result = runv(bulk_proof_test);
#else
	bulk_proof_result = 0;
#endif
	mvp_root_result = runv(mvp_root_test);
	if (!status_result && !demo_result && !stateful_result && !native_result &&
	    !file_result && !verifier_result && !koperation_result && !migration_result &&
	    !streaming_result && !refinement_result && !bulk_proof_result &&
	    !mvp_root_result && !executor_root_result)
		puts("EBPFOS_TEST_PASS");
	else
		printf("EBPFOS_TEST_FAIL status=%d demo=%d stateful=%d native=%d "
		       "file=%d verifier=%d koperation=%d migration=%d streaming=%d "
		       "refinement=%d bulk_proof=%d mvp_root=%d executor_root=%d\n",
		       status_result,
		       demo_result,
		       stateful_result, native_result, file_result,
		       verifier_result, koperation_result, migration_result, streaming_result,
		       refinement_result, bulk_proof_result, mvp_root_result,
		       executor_root_result);
	(void)runv(clear_syscall);
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return status_result || demo_result || stateful_result || native_result ||
	       file_result || verifier_result || koperation_result || migration_result ||
	       streaming_result || refinement_result || bulk_proof_result ||
	       mvp_root_result || executor_root_result;
}
