# i-module-asm-validation-20261006.tar.gz

Recorded 2026-10-10 from `results/i-module-asm-validation-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 61,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw paired build/load/composition, exact-object hashes, candidate and import
> inventories, and failed diagnostic attempts are preserved in
> `results/i-module-asm-20261005.tar.gz`; all 763 exact emitted objects are in
> `results/i-module-asm-objects-20261005.tar.gz` (210,427,980 compressed bytes,
> every object SHA256 verified). Only the 21 admitted objects remain in the
> active build variant. Successful debug-definition host/KVM
> validation is in `results/i-module-asm-validation-20261006.tar.gz`.
> The completed serial host cut comparison preserves 925/979 bitcode units
> byte-for-byte; 54 retain changed debug information. All 21 previously admitted
> units are unchanged. Both diagnostics use the same original address table,
> before the 69 source-origin aliases used in the measured round; this is not
> an exact replay of that round. Raw hashes, commands and cut manifests are in
> `results/i-module-asm-cut-check-20261006.tar.gz`. Restart-interrupted attempts
> are not counted. No new full-cohort admission or running count is inferred
> for `0f56bb91`; its execution evidence is the separate stock-KVM fixture.

Recorded command/input/tool observations:

- `i-module-asm-validation-20261006/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `i-module-asm-validation-20261006/kvm/console.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `i-module-asm-validation-20261006/kvm-locked/console.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `i-module-asm-validation-20261006/host-test.log`: 2 return effects lifted; 16 unsupported/mutable cases retained
- `i-module-asm-validation-20261006/host-test.log`: LLVM AST exclusions and native return execution passed (host diagnostic)
- `i-module-asm-validation-20261006/kvm/console.log`: [    0.031379] Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-module-asm-validation-20261006/kvm-locked/console.log`: [    1.681202] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `i-module-asm-validation-20261006/kvm-locked/console.log`: [    1.686851] busybox (82) used greatest stack depth: 13848 bytes left
- `i-module-asm-validation-20261006/kvm-locked/console.log`: [    1.692403] return-run (85) used greatest stack depth: 13032 bytes left

The extract contains 51 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-module-asm-validation-20261006.tar.gz.001.csv](i-module-asm-validation-20261006.tar.gz.001.csv).
