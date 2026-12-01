# p-port-immediate-20261010.tar.gz

Recorded 2026-10-10 from `results/p-port-immediate-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 2,605,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-lessons-ports-and-entered-calls-followup.md](../../../docs/history/2026-10-10-lessons-ports-and-entered-calls-followup.md):

> Immediate ports and unused register inputs separates a new lifting trap from image-binding diagnosis. 529b1782 lifts immediate IN/OUT without reading or changing source DX, including a full live RDX; register-port forms retain their DX dependency. MC immediates −128 through 255 become the encoded unsigned byte; 256 is outside the instruction contract. The existing single-opcode KOperation transports that scalar port without inventing a source register requirement. BATCH analysis and immediate-port CSV, raw `results/p-port-immediate-20261010.tar.gz`.

Recorded command/input/tool observations:

- `p-port-immediate-20261010/commands.txt`: Canonical IR/ELF/features are read in place from /workspaces/canonical/20261006-2d3e88d9f. No full input copies.
- `p-port-immediate-20261010/commands.txt`: LLVM 18.1.3. WK 035509 compiler binaries restored from retained *.gz into the workstream build.
- `p-port-immediate-20261010/commands.txt`: Build assembly.so and baseline-inline.so from tools/componentizer/plan/x86_ir_pass.cpp with clang++-18 LLVM18 cxx/ld flags, -O2 -std=c++17 -shared -fPIC; baseline applies retained baseline-vfs.json.

Observed results (source statements, including failed attempts):

- `p-port-immediate-20261010/all-120.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-port-immediate-20261010/all-120.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-port-immediate-20261010/all-120.json`: failure_clusters.exception recovery required at offset 97: type/data 3, fixup section .text offset 107=1
- `p-port-immediate-20261010.tar.gz:artifact-counts`: regular_files=935
- `p-port-immediate-20261010.tar.gz:artifact-counts`: member_bytes=5463457
- `p-port-immediate-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=29

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 935 regular files and read 128 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-port-immediate-20261010.tar.gz.001.csv](p-port-immediate-20261010.tar.gz.001.csv), [p-port-immediate-20261010.tar.gz.002.csv](p-port-immediate-20261010.tar.gz.002.csv).
