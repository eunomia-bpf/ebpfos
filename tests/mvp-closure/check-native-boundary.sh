#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
executor="$root/kernel/kernel/ebpfos/executor_root.c"
header="$root/kernel/include/linux/ebpfos.h"
forbidden='(^|[^[:alnum:]_])(getrandom|rng|virtio|pci|mmio|dma|iommu|irq|apic)([^[:alnum:]_]|$)'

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
printf 'MVP_NATIVE_BOUNDARY_PASS root_kfuncs=3 sleepable_portal=1 atomic_portal=0 binding_native_calls=0 role_specific_calls=0 koperation_status=OPERATION_SPECIFIC_DEBT executor_sha256=sha256:%s koperation_spec_sha256=sha256:%s\n' \
	"$executor_sha" "$koperation_spec_sha"
