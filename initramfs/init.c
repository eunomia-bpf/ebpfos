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

int main(void)
{
	int status_result, stateful_result, file_result;
	int verifier_result, koperation_result, migration_result, streaming_result;
	int refinement_result, bulk_proof_result, mvp_root_result;
	int executor_root_result;
#ifdef EBPFOS_SOURCE_COMPONENT_FOCUSED
	int source_component_result;
	char *const source_component_test[] = {
		"/bin/ebpfos-source-component-test", NULL
	};
	char *const source_component_portal_test[] = {
#ifdef EBPFOS_SOURCE_GRAPH_FOCUSED
		"/bin/ebpfos-executor-root-test", "--source-graph-focused", NULL
#else
		"/bin/ebpfos-executor-root-test", "--source-component-focused", NULL
#endif
	};
#endif
#ifdef EBPFOS_SOURCE_STATE_FOCUSED
	char *const source_state_test[] = {
		"/bin/ebpfos-executor-root-test", "--source-state-focused", NULL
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
#ifdef EBPFOS_OBJECT_STATE_FOCUSED
	char *const object_state_test[] = {
		"/bin/ebpfos-stateful-test", NULL
	};
#endif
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
#ifdef EBPFOS_OBJECT_STATE_FOCUSED
	stateful_result = runv(object_state_test);
	if (!stateful_result) {
		puts("EBPFOS_FOCUSED_SCOPE_PASS scope=object-state-kunit "
		     "skipped=full-suite default_full_suite=UNCHANGED");
		puts("EBPFOS_TEST_PASS");
	} else {
		printf("EBPFOS_TEST_FAIL scope=object-state-kunit stateful=%d\n",
		       stateful_result);
	}
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return stateful_result;
#endif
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
	executor_root_result = runv(source_component_portal_test);
	if (!source_component_result && !executor_root_result) {
		puts("EBPFOS_FOCUSED_SCOPE_PASS scope=source-component-kunit "
		     "skipped=full-suite default_full_suite=UNCHANGED");
		puts("EBPFOS_TEST_PASS");
	} else {
		printf("EBPFOS_TEST_FAIL scope=source-component-kunit source_component=%d "
		       "source_portal=%d\n", source_component_result,
		       executor_root_result);
	}
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return source_component_result || executor_root_result;
#endif
#ifdef EBPFOS_SOURCE_STATE_FOCUSED
	executor_root_result = runv(source_state_test);
	if (!executor_root_result) {
		puts("EBPFOS_FOCUSED_SCOPE_PASS scope=source-state-kunit "
		     "skipped=full-suite default_full_suite=UNCHANGED");
		puts("EBPFOS_TEST_PASS");
	} else {
		printf("EBPFOS_TEST_FAIL scope=source-state-kunit source_state=%d\n",
		       executor_root_result);
	}
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return executor_root_result;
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
	/* Establish the signed policy before the donor transition workload. */
	streaming_result = runv(streaming_test);
	executor_root_result = runv(executor_root_test);
	status_result = run1("/bin/ebpfosctl", "status");
	stateful_result = 0;
	verifier_result = runv(verifier_test);
	koperation_result = runv(koperation_test);
	file_result = 0;
	migration_result = 0;
	refinement_result = 0;
	if (!streaming_result)
		puts("EBPFOS_SIGNED_PROFILE_ISOLATION_PASS skipped_legacy_workloads=6");
#else
	status_result = run1("/bin/ebpfosctl", "status");
	stateful_result = runv(stateful_test);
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
	if (!status_result && !stateful_result &&
	    !file_result && !verifier_result && !koperation_result && !migration_result &&
	    !streaming_result && !refinement_result && !bulk_proof_result &&
	    !mvp_root_result && !executor_root_result)
		puts("EBPFOS_TEST_PASS");
	else
		printf("EBPFOS_TEST_FAIL status=%d stateful=%d "
		       "file=%d verifier=%d koperation=%d migration=%d streaming=%d "
		       "refinement=%d bulk_proof=%d mvp_root=%d executor_root=%d\n",
		       status_result, stateful_result, file_result,
		       verifier_result, koperation_result, migration_result, streaming_result,
		       refinement_result, bulk_proof_result, mvp_root_result,
		       executor_root_result);
	fflush(NULL);
	sync();
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return status_result || stateful_result ||
	       file_result || verifier_result || koperation_result || migration_result ||
	       streaming_result || refinement_result || bulk_proof_result ||
	       mvp_root_result || executor_root_result;
}
