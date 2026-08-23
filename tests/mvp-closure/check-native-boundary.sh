#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
executor="$root/kernel/kernel/ebpfos/executor_root.c"
header="$root/kernel/include/linux/ebpfos.h"
expected_transitions="$root/tests/mvp-closure/manual-transition-paths.expected"
forbidden='(^|[^[:alnum:]_])(getrandom|rng|virtio|pci|mmio|dma|iommu|irq|apic)([^[:alnum:]_]|$)'

# Retired raw-hook graph and per-subsystem callsites must never return.  This
# scan is deliberately limited to eBPFOS additions rather than upstream Linux
# tracing/LSM infrastructure.
legacy_hook_pattern='ebpfos_component_run_hook|ebpfos_run_hook|ebpfos_hook_enabled|CONFIG_EBPFOS_(SYSCALL|VFS|MM|BLOCK|NET|DRIVER)_HOOK|linux/ebpfos_ops\.h|EBPFOS_(MAX_ARGS|MAX_STATE_SLOTS|STATE_F_MIGRATED)|EBPFOS_HOOK_|EBPFOS_ABI_(SYSCALL|VFS|SCHED|MM|BLOCK|NET|SECURITY|DRIVER)|EBPFOS_(VERDICT|ACTION)|ebpfos_ioc_(set_hook|set_state|commit|status|run)|EBPFOS_IOC_(BEGIN|SET_HOOK|COMMIT|ABORT|STATUS|RUN|SET_STATE)|ebpfos_action_|hook_count'
if rg -n "$legacy_hook_pattern" "$root/kernel" "$root/cmd" \
	"$root/components/include" "$root/kernel-module" \
	--glob '*.[ch]' --glob Kconfig --glob Makefile; then
	echo "retired eBPFOS per-subsystem hook returned" >&2
	exit 1
fi
for retired in \
	"$root/kernel/kernel/ebpfos/ops.c" \
	"$root/kernel/kernel/ebpfos/dispatch.c" \
	"$root/kernel/include/linux/ebpfos_ops.h"; do
	if [ -e "$retired" ]; then
		echo "retired native hook registry still exists: $retired" >&2
		exit 1
	fi
done

# Truthful incomplete inventory: these are the remaining native FILE/object
# transition adapters.  They are not generated roots and are not counted as
# closed MVP roles.  A new file or a silently removed witness fails until this
# exact inventory is reviewed and updated with the implementing change.
transition_pattern='ebpfos_file_(read_iter|write_iter)|ebpfos_inode_(route_init|route_destroy|reject_managed|visible_size)|EBPFOS_FILE_(BPF_CTX|PROVIDER|SCHEMA)|EBPFOS_PROVIDER_NATIVE|case EBPFOS_IOC_FILE_|ebpfos_file_graph|ebpfos_file_route'
actual_transitions=$(rg -l "$transition_pattern" \
	"$root/kernel/include" "$root/kernel/kernel" "$root/kernel/fs" \
	"$root/kernel/mm" --glob '*.[ch]' |
	sed "s#^$root/##" | LC_ALL=C sort)
expected_transition_list=$(LC_ALL=C sort "$expected_transitions")
if [ "$actual_transitions" != "$expected_transition_list" ]; then
	printf '%s\n' "$actual_transitions" >&2
	echo "manual transition-path inventory changed without review" >&2
	exit 1
fi

# Retired parent-side raw hooks, direct attach tools, struct_ops, LSM, and
# sched_ext shims are absent from production and test-oracle source alike.
parent_manual_pattern='bpf_program__attach_lsm|bpf_map__attach_struct_ops|SEC\("raw_tp/ebpfos_|\.struct_ops\.link|SEC\("lsm/|sched_ext'
if rg -n "$parent_manual_pattern" "$root/cmd" "$root/scripts" \
	"$root/components" "$root/tests/oracles"; then
	echo "retired parent-side manual hook source returned" >&2
	exit 1
fi
for mutant in \
	'bpf_program__attach_lsm(prog)' \
	'bpf_map__attach_struct_ops(map)' \
	'SEC("raw_tp/ebpfos_mutant")' \
	'.struct_ops.link = &ops' \
	'SEC("lsm/file_open")' \
	'sched_ext'; do
	if ! printf '%s\n' "$mutant" | rg -q "$parent_manual_pattern"; then
		echo "manual-ingress mutant escaped the closure pattern: $mutant" >&2
		exit 1
	fi
done
if printf '%s\n' 'SEC("component/ebpfos_cell_v1")' |
	rg -q "$parent_manual_pattern"; then
	echo "generated component section is a false-positive manual ingress" >&2
	exit 1
fi
for retired in \
	cmd/ebpfos-native-test.c \
	cmd/ebpfos-typed-test.c \
	scripts/build-native-attach-test.sh \
	components/syscall/syscall.bpf.c \
	components/syscall/test_override.bpf.c \
	components/filesystem/filesystem.bpf.c \
	components/filesystem/test_deny_len6.bpf.c \
	components/memory/memory.bpf.c \
	components/block/block.bpf.c \
	components/network/network.bpf.c \
	components/driver/driver.bpf.c \
	components/driver/lifecycle.bpf.c \
	components/security/security.bpf.c \
	components/security/lsm.bpf.c \
	components/scheduler/scheduler.bpf.c \
	components/scheduler/sched_ext.bpf.c \
	components/subsystems/subsystems.bpf.c \
	components/subsystems/test_subsystems.bpf.c \
	components/tcp/tcp.bpf.c; do
	if [ -e "$root/$retired" ]; then
		echo "retired parent-side manual hook source still exists: $retired" >&2
		exit 1
	fi
done
if rg -n 'ebpfos-load|for name in .*\b(syscall|filesystem|scheduler|memory|block|network|security|driver|lifecycle)\b' \
	"$root/scripts/build-initramfs.sh" "$root/initramfs/init.c"; then
	echo "manual role hook escaped into the production initramfs" >&2
	exit 1
fi

# The root executor owns only sealed identity, authority, epoch, references,
# and RCU lifetime. Device/syscall policy belongs in canonical BPF.
if rg -n -i "$forbidden" "$executor"; then
	echo "role-specific native behavior escaped into executor_root.c" >&2
	exit 1
fi
if rg -n '#include <linux/(pci|virtio|dma|iommu|interrupt|irq|random)' "$executor"; then
	echo "role-specific kernel interface escaped into executor_root.c" >&2
	exit 1
fi

# No donor subsystem may acquire a published binding directly. A later
# component entry executor may use this generic lookup; no such callsite is
# admitted by the current registry-only slice.
binding_sites=$(rg -l 'ebpfos_executor_root_binding_get[[:space:]]*\(' \
	"$root/kernel" --glob '*.[ch]' | LC_ALL=C sort)
expected_sites=$(printf '%s\n%s\n' "$header" "$executor" | LC_ALL=C sort)
if [ "$binding_sites" != "$expected_sites" ]; then
	printf '%s\n' "$binding_sites" >&2
	echo "executor-root binding lookup gained a native callsite" >&2
	exit 1
fi

# The executor-root surface is limited to generic bundle publish/read and a
# sleepable synchronous call portal.  The portal is not an IRQ/atomic executor.
# The current CR3 KOperation implementation remains experimental
# operation-specific debt; it is hashed here for provenance, not certified as
# the final generic substrate.
kfuncs=$(rg -o '^__bpf_kfunc int bpf_ebpfos_[a-z0-9_]+' \
	"$root/kernel/kernel/ebpfos" --glob '*.c' | sed 's/.*://' | LC_ALL=C sort)
expected_kfuncs=$(printf '%s\n%s\n%s\n' \
	'__bpf_kfunc int bpf_ebpfos_executor_root_call' \
	'__bpf_kfunc int bpf_ebpfos_executor_root_publish' \
	'__bpf_kfunc int bpf_ebpfos_executor_root_read' | LC_ALL=C sort)
if [ "$kfuncs" != "$expected_kfuncs" ]; then
	printf '%s\n' "$kfuncs" >&2
	echo "native role-specific or unclassified eBPFOS kfunc detected" >&2
	exit 1
fi

executor_sha=$(sha256sum "$executor" | cut -d ' ' -f 1)
koperation_spec_sha=$(sha256sum \
	"$root/kernel/kernel/ebpfos/koperation-operations.json" | cut -d ' ' -f 1)
manual_path_files=$(printf '%s\n' "$actual_transitions" | wc -l)
printf 'MVP_NATIVE_BOUNDARY_PASS root_kfuncs=3 sleepable_portal=1 atomic_portal=0 binding_native_calls=0 role_specific_calls=0 koperation_status=OPERATION_SPECIFIC_DEBT executor_sha256=sha256:%s koperation_spec_sha256=sha256:%s\n' \
	"$executor_sha" "$koperation_spec_sha"
printf 'MVP_MANUAL_INGRESS_INVENTORY legacy_hotpath_hooks=0 legacy_raw_hook_graph=absent manual_transition_files=%s manual_paths=NONZERO generated_roots_only=false test_oracle_raw_tracepoints=0\n' \
	"$manual_path_files"
