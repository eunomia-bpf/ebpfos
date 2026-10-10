# f-current-kernel-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/f-current-kernel-20261001.tar.gz`. Run date 2026-10-01 (name); lane F; stored allocation 21,712,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/f-native-entries/README.md](../../../docs/history/toolchain-before-end-state/f-native-entries/README.md):

> `results/f-current-kernel-20261001/` contains the four-vCPU KVM run on the
> repository's Linux 7.1.8+ image. `per-function.tsv` has one row per mode and
> function, with first failure, verifier instructions processed when available,
> and generated ELF instruction count. `guest.log` is the raw libbpf/verifier
> output; `aggregate.json` holds counts. `results/f-final-20261001/` repeats the
> objects on upstream Linux 7.1.8. LLVM is Ubuntu clang 18.1.3.

From [docs/history/toolchain-before-end-state/f-native-entries/STATUS.md](../../../docs/history/toolchain-before-end-state/f-native-entries/STATUS.md):

> - Works: LLVM mode pass and paired arch-port builds for 64 materialized
>   functions across eventfd (14), pipe (42), and brd (8); real four-vCPU KVM
>   load on Linux 7.1.8+ with raw verifier logs.
> - Evidence: `results/f-current-kernel-20261001/guest.log`,
>   `per-function.tsv`, `aggregate.json`; upstream repeat at
>   `results/f-final-20261001/`.
> - Outcome: 4/64 verified in each mode, 5/64 verifier rejected in each mode,
>   55/64 blocked before verification. All five rejections are pointer/argument
>   type failures. Twenty-seven closures grew; none reached verification.
> - Scoped L1 repeat: `results/f-l1-scoped-20261001/` remains 4/64 verified;
>   scoped iterator and file-flag imports lower, but earlier imports block load.
> - Generic barrier effect: kernel `30939ab4c`, arch mapping; four poll probes
>   in `results/f-barrier-smoke-20261001/` reach stock verifier and reject
>   indirect `callx` (`unknown opcode 8d`, 0 processed).
> - Full post-barrier raw: `results/f-l1-barrier-full-20261001/guest.log`,
>   `per-function.tsv`, `aggregate.json` (Linux 7.1.8+, four vCPUs).
>   Each mode: 4/64 verified, 7/64 verifier rejected, 53/64 libbpf open errors.
>   Per-function verifier reasons: 5 pointer/argument, 2 indirect `callx`.
> - Typed boundary probe: `results/f-typed-ctx-field-20261001/guest.log`;
>   existing `arg:ctx` survives a real context field read, and AS1 arguments
>   receive `arg:arena` BTF tags. The arena fixture only passes null.
> - Paired typed rerun: `results/f-typed-full-20261001/guest.log`,
>   `per-function.tsv`, `aggregate.json` (four-vCPU KVM): unchanged 4/64
>   verified, 7/64 verifier rejected, 53/64 libbpf open errors per mode.
>   First import failures: mutex lock/unlock 12, spinlock section 7, folio put 4.
> - Typed poll callback route: `results/f-poll-smoke2-20261001/guest.log`;
>   two indirect `callx` sites become L1 poll effect calls (one eventfd, two
>   pipe queue registrations). Both reach verifier and reject on the synthetic
>   null native file pointer after 4/5 processed instructions. Live queue/wake
>   semantics require the owned-state cut and were not executed.
> - Full route matrix: `results/f-poll-matrix-20261001/` (four-vCPU KVM):
>   both modes 4/64 verified, 7/64 rejected (all pointer/argument), 53/64 open.
> - Awaiting applicable Z spin, W mutex, and M1 foreign-object lowerings for
>   this matrix. M1's generic pass (`76e6705`) has no brd contract or
>   anchor/page lowering; Z and M1 now wait on U's uniform import ABI.
>   Rerun each paired matrix when its source lowering lands. Native AS0
>   pointers cannot be tagged arena.

Recorded command/input/tool observations:

- `f-current-kernel-20261001/guest.log`: [    0.000000] Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #18 SMP PREEMPT_DYNAMIC Thu Oct  1 10:03:08 UTC 2026

Observed results (source statements, including failed attempts):

- `f-current-kernel-20261001/guest.log`: OPEN_FAIL -95
- `f-current-kernel-20261001/guest.log`: OPEN_FAIL -2
- `f-current-kernel-20261001/aggregate.json`: counts.closure.verifier_rejected=5
- `f-current-kernel-20261001/aggregate.json`: counts.function.verifier_rejected=5
- `f-current-kernel-20261001/qemu-exit-code.txt`: 1
- `f-current-kernel-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `f-current-kernel-20261001/per-function.tsv`: pipe	too_many_pipe_buffers_soft	closure	verified		22	0	15
- `f-current-kernel-20261001/per-function.tsv`: pipe	too_many_pipe_buffers_soft	function	verified		22	0	15
- `f-current-kernel-20261001/aggregate.json`: counts.closure.load_error_before_verifier=2
- `f-current-kernel-20261001/aggregate.json`: counts.closure.verified=4
- `f-current-kernel-20261001/aggregate.json`: counts.function.libbpf_open_error=53
- `f-current-kernel-20261001/aggregate.json`: counts.function.load_error_before_verifier=2
- `f-current-kernel-20261001/aggregate.json`: counts.function.verified=4

The extract contains 32 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 148 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- f-current-kernel-20261001/per-function.tsv: structured text exceeds the preview; full table extraction pending
- f-current-kernel-20261001/cases.json: structured text exceeds the preview; full table extraction pending

CSV extracts: [f-current-kernel-20261001.tar.gz.key-001.csv](f-current-kernel-20261001.tar.gz.key-001.csv).
