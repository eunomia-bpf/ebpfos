# m3-fops-absent-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-fops-absent-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 43,212,800 bytes.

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

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/char/absent-lifecycle-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/char/absent-lifecycle-summary.md):

> The generic `file_operations` route previously handled an absent provider for
> read/write/llseek but not poll or release. A clean KVM baseline on kernel
> `0c56cb5d2` reproduced both faults: an empty eventfd returned poll mask 8
> (`EPOLLERR`) instead of native mask 4 (`POLLOUT`), with zero native route
> entries; a kprobe on `eventfd_release` recorded zero calls when the routed FD
> closed in component mode without a binding. Raw:
> `results/m3-fops-absent-20261002/baseline-3/guest.log`.

Recorded command/input/tool observations:

- `m3-fops-absent-20261002/fixed-clean/guest.log`: [    0.000000] Linux version 7.1.8-00230-gf368cbacc312 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #77 SMP PREEMPT_DYNAMIC Fri Oct  2 06:09:19 UTC 2026
- `m3-fops-absent-20261002/baseline-3/guest.log`: [    0.000000] Linux version 7.1.8-00229-g0c56cb5d24f2 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #75 SMP PREEMPT_DYNAMIC Fri Oct  2 05:58:29 UTC 2026
- `m3-fops-absent-20261002/char-source-clean/guest.log`: [    0.000000] Linux version 7.1.8-00230-gf368cbacc312 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #77 SMP PREEMPT_DYNAMIC Fri Oct  2 06:09:19 UTC 2026
- `m3-fops-absent-20261002/char-source-clean/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-fops-absent-20261002/char-source-clean/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `m3-fops-absent-20261002/eventfd-native-clean/guest.log`: [    0.000000] Linux version 7.1.8-00230-gf368cbacc312 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #77 SMP PREEMPT_DYNAMIC Fri Oct  2 06:09:19 UTC 2026
- `m3-fops-absent-20261002/baseline/guest.log`: [    0.000000] Linux version 7.1.8-00229-g0c56cb5d24f2 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #75 SMP PREEMPT_DYNAMIC Fri Oct  2 05:58:29 UTC 2026
- `m3-fops-absent-20261002/char-native-clean/guest.log`: [    0.000000] Linux version 7.1.8-00230-gf368cbacc312 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #77 SMP PREEMPT_DYNAMIC Fri Oct  2 06:09:19 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-fops-absent-20261002/char-generated-clean/guest.log`: M3_STOCK_VERIFIER_FAIL size=1975 errno=22
- `m3-fops-absent-20261002/fixed-clean/qemu-exit-code.txt`: 1
- `m3-fops-absent-20261002/fixed-clean/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-fops-absent-20261002/fixed-clean/guest.log`: [    0.030748] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-fops-absent-20261002/baseline-3/qemu-exit-code.txt`: 1
- `m3-fops-absent-20261002/baseline-3/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-fops-absent-20261002/baseline-3/guest.log`: [    0.625420] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-fops-absent-20261002/fixed-dirty/qemu-exit-code.txt`: 1
- `m3-fops-absent-20261002/fixed-dirty/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-fops-absent-20261002/fixed-dirty/guest.log`: [    0.560307] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-fops-absent-20261002/baseline-2/qemu-exit-code.txt`: 1
- `m3-fops-absent-20261002/baseline-2/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-fops-absent-20261002/baseline-2/guest.log`: [    0.549359] Kernel command line: console=ttyS0 init=/init panic=-1

The extract contains 79 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,275 regular files and read 46 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-fops-absent-20261002.tar.gz.key-001.csv](m3-fops-absent-20261002.tar.gz.key-001.csv).
