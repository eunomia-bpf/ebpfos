# v-cut-pointer-audit-20261004.tar.gz

Recorded 2026-10-10 from `results/v-cut-pointer-audit-20261004.tar.gz`. Run date 2026-10-04 (name); workstream V; stored allocation 14,057,472 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The pinned matching-image BusyBox cut run has 1,031 selected functions, 855
> BPF objects, and 140 stock-verifier admissions. Its image is Linux
> `f696333e3` (`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`);
> the linked Clang/LLVM 18.1.3 IR is
> `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
> The raw four-CPU KVM baseline is
> `results/u-closure-20261004/canonical-cut/`; the extracted per-root
> diagnostics are `results/v-cut-pointer-audit-20261004/pointer-failures.tsv`.

Recorded command/input/tool observations:

- `v-cut-pointer-audit-20261004/driver-smoke/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-cut-pointer-audit-20261004/driver-smoke/work/4483/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-cut-pointer-audit-20261004/driver-smoke/work/4483/optimized.bc -o /workspaces/repository/results/v-cut-pointer-audit-20261004/driver-smoke/objects/4483.o

Observed results (source statements, including failed attempts):

- `v-cut-pointer-audit-20261004/driver-smoke/guests/0/guest.log`: libbpf: object '3177__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `v-cut-pointer-audit-20261004/driver-smoke/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `v-cut-pointer-audit-20261004/split-smoke/functions.tsv`: rows=20895
- `v-cut-pointer-audit-20261004/split-smoke/functions.tsv`: numeric.internal_calls.count=20895
- `v-cut-pointer-audit-20261004/split-smoke/functions.tsv`: numeric.donor_calls.count=20895
- `v-cut-pointer-audit-20261004/pilot322/preflight.tsv`: counts.reason_function.set_cyc2ns_scale=1
- `v-cut-pointer-audit-20261004/pilot322/preflight.tsv`: counts.reason_function.native_calibrate_tsc=1
- `v-cut-pointer-audit-20261004/pilot322/preflight.tsv`: counts.reason_function.[other values]=1103

The extract contains 16,116 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 142 regular files and read 93 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [v-cut-pointer-audit-20261004.tar.gz.001.csv](v-cut-pointer-audit-20261004.tar.gz.001.csv), [v-cut-pointer-audit-20261004.tar.gz.002.csv](v-cut-pointer-audit-20261004.tar.gz.002.csv).
