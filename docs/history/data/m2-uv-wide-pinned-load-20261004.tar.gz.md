# m2-uv-wide-pinned-load-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-uv-wide-pinned-load-20261004.tar.gz`. Run date 2026-10-04 (name); lane M2; stored allocation 378,593,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `1ab88fc3` wide-ABI guest selection on the pinned cut: compiled **868/1031**, stock verified **200/1031** (+0/+2 versus the corrected U+V selection 868/198; +13/+60 versus the original cut 855/140). `filename_create` and `simple_offset_add` compiled and logged both `LOAD_RESULT 0` and a zero case return in U’s original-image four-vCPU `target11` batch. First failures: pointer type 193, libbpf open 190, external BTF 112, x86 94, reject 75, invalid access 74, inline asm 18, LLVM 17, unknown opcode 13, load 11, codegen 9, return ABI 9, call ABI 8, backend 5, memcpy 2, entry 1. Cut hub table, x86 split; 142 selected native-import-denied cases; 3,876/704 static native sites in compiled/admitted objects. Full selected table: `results/m2-uv-wide-guest-reconciled-20261004/`; 32 exact-image source batches plus a fresh nine-batch four-vCPU load of all 868 selected objects at `results/m2-uv-wide-pinned-load-20261004/`: 200 admitted, zero per-root verdict changes, and complete successful case evidence for every admission. U’s published 855/144 and 867/173 use image SHA-256 `290bfa77...` and are a separate image comparison. Latest separate composed KVM run remains 25 substituted (+0), 22 exercised, with identical BusyBox output (`results/r-shared-route-20261004/final25-selected/`). Arena compat isolates; it does not verify.
> - `a501c0287986` (per-function cut, pass `a501c0287986`, driver `a501c028`, sections on, guest features `b10f15f42304`): compiled **853/1031**, stock verified **137/1031** (ordinary 853/135; dead-entry retry +0/+ [context excerpt ends]

Recorded command/input/tool observations:

- `m2-uv-wide-pinned-load-20261004/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-uv-wide-pinned-load-20261004/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-uv-wide-pinned-load-20261004/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-uv-wide-pinned-load-20261004/guest-6/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-uv-wide-pinned-load-20261004/guest-6/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-uv-wide-pinned-load-20261004/guest-6/qemu-exit-code.txt`: 0
- `m2-uv-wide-pinned-load-20261004/guest-2/guest.log`: calling kernel function free_percpu is not allowed
- `m2-uv-wide-pinned-load-20261004/guest-2/guest.log`: processed 44 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `m2-uv-wide-pinned-load-20261004/guest-2/guest.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100

The extract contains 14,354 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,049 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [m2-uv-wide-pinned-load-20261004.tar.gz.001.csv](m2-uv-wide-pinned-load-20261004.tar.gz.001.csv), [m2-uv-wide-pinned-load-20261004.tar.gz.002.csv](m2-uv-wide-pinned-load-20261004.tar.gz.002.csv).
