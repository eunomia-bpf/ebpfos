# m3-char-native-cap-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-char-native-cap-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 33,914,880 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/char/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/char/STATUS.md):

> - **KVM pass:** `results/m3-char-native-20261001T105348Z/guest.log` (4 vCPU, Linux 7.1.8+, Clang 18.1.3). An unchanged `drivers/char/mem.c` source provider passed the stock verifier (368 BPF instructions), admission and direct publication for each of `/dev/null`, `/dev/zero` and `/dev/full`. Each live FD passed read/write/llseek, absent-provider fault fallback, component epoch with zero new native route entries, return to native and detach. Null/zero also passed vectored read/write; zero passed a 16 KiB scalar read.
> - The source methods are `read_null`, `read_zero`, `write_null`, `write_full`, `null_lseek`, `read_iter_null`, `read_iter_zero` and `write_iter_null`. The generated `file_operations` route handles direct read, write, read_iter, write_iter and llseek. The wrapper builds typed call frames and the LLVM pass lowers foreign iterator/user-memory/scheduler imports to L1 effects. Neither rewrites BPF bytecode nor changes verifier policy.
> - **Scope:** the oracle covers 64-byte scalar/vector I/O and a 16 KiB zero read. Zero reads use finite effect-call quanta and may return short above 16 KiB; this run establishes the stated workload, not full Linux semantic equivalence. The diagnostic complete `mem.c` BPF object under `results/m3-20261001/char-mem-abi-object/` retains unresolved physical-memory imports and is not a loadable component. Arena compat provides isolation, not verification; the live provider does not use the arena.
> - **Incremental cost:** 5 generic L1 effects (42 kernel lines); 3 `asm/io.h` lines; 145 generic route lines and 4 generator lines; 208 generic iterator-effect pass lines, 67 generic source-compile driver lines, 137 typed wrapper lines. No subsystem-specific kernel service was added.
> - **Next:** characterize large reads and additional fault modes while the mounted ramfs page-cache ownership gap is investigated.
> - **Large-read KVM probe:** the old generated package returned 16 KiB for a 64 KiB `/dev/zero` request that native completed. Generic `clear_user` lowering now permits 16 page effects to match the existing 64 KiB frame cap; a rebuilt unchanged-source package passed the stock verifier and all live char phases with native/component 64 KiB reads equal. At 128 KiB, native returned 128 KiB and component returned 64 KiB; this remains a measured per-call cap, not a pass. Raw: `results/m3-char-large-boundary-20261002/`; table: `large-read.tsv`; summary: `large-read-summary.md`. Next: a generic continuation contract for reads above the frame cap, with partial-progress and fault semantics.
> - **User-memory fault KVM probe:** native and generated `/dev/zero` both returned one 4 KiB page when the second page faulted, and `EFAULT` when the first page faulted. Native-only and generated oracles passed; the generated run also retained 64 KiB read, stock-verifier load, fallback, takeover and native return. Raw: `results/m3-char-userfault-20261002/`; summary: `user-fault-summary.md`. No new effects or arch headers. Above 64 KiB still needs a safe continuation contract.
> - **Vectored fault KVM probe:** native and generated `/dev/zero` `readv` matched scalar partial 4 KiB and first-page `EFAULT` behavior, with first-page zeroing; both native-only and generated runs passed. Raw: `results/m3-char-vectorfault-20261002/`; summary: `vector-fault-summary.md`. No new effects, arch headers, or driver code. Next: generic continuation above the 64 KiB frame cap.
> - **Late-fault KVM probe:** scalar and vectored native/generated reads matched at a fault on page 16 of a 64 KiB request: 61,440 zeroed bytes returned, first-page fault `EFAULT`. Raw: `results/m3-char-latefault-20261002/`; summary: `late-fault-summary.md`. No new effects, arch headers, or driver code. Next: source-resumable continuation above the 64 KiB frame cap.
> - **Oversize route KVM pass:** generic L1 file route now executes calls above the generated 64 KiB quantum natively before provider entry. Clean kernel `2ae23dc8f`: 64 KiB scalar/vector zero reads and null wri [context excerpt ends]

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/char/oversize-fallback-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/char/oversize-fallback-summary.md):

> Raw build, BTF sealing and guest logs:
> `results/m3-char-native-cap-20261002/{kernel-build-clean.log,generated-clean-64k/,generated-clean-128k/}`.
> Incremental cost: zero new effects, zero arch headers, zero driver code;
> 13 generic kernel lines (including the UAPI quantum) and char oracle/runner
> coverage. This preserves Linux results for oversized calls by using native
> execution; it does not provide component ownership beyond 65,536 bytes or a
> source-resumable continuation contract. The provider does not use an arena.

Recorded command/input/tool observations:

- `m3-char-native-cap-20261002/generated-clean-64k/guest.log`: [    0.000000] Linux version 7.1.8-00224-g2ae23dc8ff87 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #71 SMP PREEMPT_DYNAMIC Fri Oct  2 05:24:11 UTC 2026
- `m3-char-native-cap-20261002/generated-clean-64k/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-char-native-cap-20261002/generated-clean-64k/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `m3-char-native-cap-20261002/generated-64k/guest.log`: [    0.000000] Linux version 7.1.8-00222-gc9a980a89f1c-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #70 SMP PREEMPT_DYNAMIC Fri Oct  2 05:21:47 UTC 2026
- `m3-char-native-cap-20261002/generated-64k/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-char-native-cap-20261002/generated-64k/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `m3-char-native-cap-20261002/generated-clean-128k/guest.log`: [    0.000000] Linux version 7.1.8-00224-g2ae23dc8ff87 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #71 SMP PREEMPT_DYNAMIC Fri Oct  2 05:24:11 UTC 2026
- `m3-char-native-cap-20261002/generated-clean-128k/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage

Observed results (source statements, including failed attempts):

- `m3-char-native-cap-20261002/generated-clean-64k/qemu-exit-code.txt`: 1
- `m3-char-native-cap-20261002/generated-clean-64k/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-char-native-cap-20261002/generated-clean-64k/guest.log`: [    0.352529] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-char-native-cap-20261002/generated-clean-64k/guest.log`: M3_FAULT_FALLBACK_PASS name=null linux_entries=7
- `m3-char-native-cap-20261002/generated-clean-64k/guest.log`: M3_FIRST_PUBLISH_ROLLBACK_PASS native_calls=2006
- `m3-char-native-cap-20261002/generated-clean-64k/guest.log`: M3_STOCK_VERIFIER_PASS provider_fd=6
- `m3-char-native-cap-20261002/generated/guest.log`: M3_SOURCE_TAKEOVER_PASS name=zero
- `m3-char-native-cap-20261002/generated/guest.log`: M3_FAULT_FALLBACK_PASS name=full linux_entries=6
- `m3-char-native-cap-20261002/generated/guest.log`: M3_STOCK_VERIFIER_PASS provider_fd=10
- `m3-char-native-cap-20261002/generated/guest.log`: M3_TWO_GATE_HANDOFF_PASS name=full
- `m3-char-native-cap-20261002/generated/guest.log`: M3_SOURCE_TAKEOVER_PASS name=full
- `m3-char-native-cap-20261002/generated/guest.log`: M3_CHAR_NATIVE_PASS

The extract contains 409 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,320 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-char-native-cap-20261002.tar.gz.key-001.csv](m3-char-native-cap-20261002.tar.gz.key-001.csv).
