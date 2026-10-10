# BTF generation crashed with the default debug format

A kernel compiler build can reach BTF generation and crash in the debug-information tool. Disabling BTF would bypass that tool failure while removing type information the BPF tooling needs.

## What happened

The [June 13 infrastructure report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-makefile-kvm-infrastructure-implementation.md) records pahole v1.30 segfaulting during BTF .tmp_vmlinux1 with CONFIG_DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT. Selecting CONFIG_DEBUG_INFO_DWARF4 while retaining CONFIG_DEBUG_INFO_BTF let BTF generation and BTFIDS complete; the modified kernel then booted its smoke workload. Products were `.build/kernel/vmlinux` and `.build/kernel/arch/x86/boot/bzImage`. The report gives no separate raw archive for the first generator crash and establishes no stock compilation result.

## Root cause

The observed failure was in pahole consuming the default compiler debug format. The exact pahole defect was not diagnosed; a debug-format compatibility explanation is inferred from the successful DWARF4 rerun.

## Options and trade-offs

Using a supported debug format retains BTF at small configuration effort, but changes debug encoding and should be recorded. Updating/debugging the generator may retain defaults with more toolchain effort. Disabling BTF is cheaper but can break typed BPF loading/tooling and does not fix the generator. These choices change build metadata, not Linux runtime semantics or stock verifier budgets; the failed build supplies no performance result.

## Decision and rule location

The historical build used DWARF4 with BTF retained. [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) own unchanged admission semantics and real tool identities; [design P4/Measurement](../design.md) owns configured source/toolchain evidence.

## Notice it early

Keep the first failing build stage and tool version. Distinguish debug-information generation from C++ compilation and BPF admission before changing a type-information requirement.
