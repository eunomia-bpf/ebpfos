# proto-constant-lookup-20261012-preflight

Recorded 2026-10-10 from `results/proto-constant-lookup-20261012-preflight`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/constant-lookup-verified-steps/README.md](../../../experiments/proto/archive/loops/constant-lookup-verified-steps/README.md):

> Analysis, attempts. Compressed raw:
> `results/proto-constant-lookup-20261012-preflight/`, `-01/` through `-03/`.
> The first attempt retains a controller compilation failure before any guest;
> `-02` contains execution, `-03` exact-object named loads only.

Recorded command/input/tool observations:

- `proto-constant-lookup-20261012-preflight/command.log.gz`: {"argv": ["llvm-extract-18", "--recursive", "--func=lookup_constant", "/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc", "-o", "results/proto-constant-lookup-20261012-preflight/source.bc"], "rc": 0}

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-constant-lookup-20261012-preflight.001.csv](proto-constant-lookup-20261012-preflight.001.csv).
