# f-poll-smoke2-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/f-poll-smoke2-20261001.tar.gz`. Run date 2026-10-01 (name); workstream F; stored allocation 7,512,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/f-native-entries/README.md](../../../docs/history/toolchain-before-end-state/f-native-entries/README.md):

> `--poll-route` is an experimental typed lowering for indirect `poll_wait`
> callbacks. It recognizes a callback loaded from the poll table and a
> `wait_queue_head` field passed to it, derives the queue slot by the field's
> order in its containing struct, and calls the existing L1 poll effect with
> the current handle. The L1 effect uses the scoped file and poll table and
> performs the callback and queue registration. It requires a matching owned
> queue and wake mapping before live execution. The two affected probes emit
> no `callx`; in `results/f-poll-smoke2-20261001/guest.log`, both reach the
> stock verifier and then reject on the synthetic null native file pointer
> (4 and 5 instructions processed). This is no component execution claim.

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

- `f-poll-smoke2-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00151-g3b78781ef84c (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #41 SMP PREEMPT_DYNAMIC Thu Oct  1 11:29:18 UTC 2026

Observed results (source statements, including failed attempts):

- `f-poll-smoke2-20261001/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `f-poll-smoke2-20261001/qemu-exit-code.txt`: 1
- `f-poll-smoke2-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `f-poll-smoke2-20261001/guest.log`: processed 5 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `f-poll-smoke2-20261001/guest.log`: LOAD_RESULT -13

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 23 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [f-poll-smoke2-20261001.tar.gz.key-001.csv](f-poll-smoke2-20261001.tar.gz.key-001.csv).
