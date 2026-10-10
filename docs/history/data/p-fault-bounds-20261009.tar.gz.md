# p-fault-bounds-20261009.tar.gz

Recorded 2026-10-10 from `results/p-fault-bounds-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 704,512 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> Stock typed memory checks require a readable/writable source footprint.
> Eight load-only KVM controls admit the exact 1/2/4/8-byte MOV footprints and
> reject undersized/null sources: `results/p-fault-bounds-20261009.tar.gz`.
> Unknown kernel addresses, actual recovery, readonly sources and P7 context
> remain open. The native null-address SMAP failure is retained; the typed
> proof rejects that address. No probe-read substitution is used.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-fault-bounds-20261009/initial-codegen-failure.log`: <unknown>:0: error: symbol 'license' is already defined
- `p-fault-bounds-20261009/initial-codegen-failure.log`: <unknown>:0: error: license changed binding to STB_GLOBAL
- `p-fault-bounds-20261009/initial-controller.log`: subprocess.CalledProcessError: Command '['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', '/workspaces/repository/.build/p-fault-bounds-20261009/mov8-exact-lifted.bc', '-o', '/workspaces/repository/.build/p-fault-bounds-20261009/mov8-exact.o']' returned non-zero exit status 1.
- `p-fault-bounds-20261009/summary.json`: cases[5].expected_admitted=false
- `p-fault-bounds-20261009/summary.json`: cases[6].expected_admitted=true
- `p-fault-bounds-20261009/summary.json`: cases[7].expected_admitted=false

The extract contains 1,382 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 89 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-fault-bounds-20261009.tar.gz.001.csv](p-fault-bounds-20261009.tar.gz.001.csv).
