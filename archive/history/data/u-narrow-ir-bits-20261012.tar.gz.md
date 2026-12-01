# u-narrow-ir-bits-20261012.tar.gz

Recorded 2026-10-10 from `results/u-narrow-ir-bits-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/narrow-atomic-bits-20261012.md](../../archive/experiments/u-imports/narrow-atomic-bits-20261012.md):

> Raw: `results/u-narrow-ir-bits-20261012/`, compressed sources, compiler snapshot,
> plugins, selected IR/ELFs, commands, refusals, verifier/JIT output, both guest
> consoles and differential records. LLVM **18.1.3**; actual private L1 image
> `b08eed32ca0aa060e493d988fca405cb66a1c320ebdf7f27a6d34f61ee82a236`,
> BTF/vmlinux `80371effedd7c55f22b3ae026076da3b7a857081b7ad083fe4a52e5d97d10608`;
> separate native image
> `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
> Actual bytes identify the private candidate; no fixture-free kernel revision
> is asserted. `identities.json.gz` records the loader inputs and executors.
> Canonical IR/BTF/images stayed in place. Only selected source units were
> compiled; no whole-image batch ran in U.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-narrow-ir-bits-20261012/check-initial.log.gz`: build-host 1 /workspaces/repository/tools/componentizer/idioms/test_narrow_atomic_bits.cpp:33:13: error: use of undeclared identifier 'lowerNarrowAtomicBits'; did you mean 'x86_effects::lowerNarrowAtomicBits'?
- `u-narrow-ir-bits-20261012/check-initial.log.gz`: /workspaces/repository/tools/componentizer/idioms/test_narrow_atomic_bits.cpp:46:72: error: use of undeclared identifier 'lowerNarrowAtomicBits'; did you mean 'x86_effects::lowerNarrowAtomicBits'?
- `u-narrow-ir-bits-20261012/check-initial.log.gz`: subprocess.CalledProcessError: Command '['clang++-18', '-O2', '-I/usr/lib/llvm-18/include', '-std=c++17', '-fno-exceptions', '-funwind-tables', '-D_GNU_SOURCE', '-D__STDC_CONSTANT_MACROS', '-D__STDC_FORMAT_MACROS', '-D__STDC_LIMIT_MACROS', '-L/usr/lib/llvm-18/lib', '-lLLVM-18', '-std=c++17', '/workspaces/repository/tools/componentizer/idioms/test_narrow_atomic_bits.cpp', '-o', '/workspaces/repository/.build/u-narrow-ir-bits/host']' returned non-zero exit status 1.
- `u-narrow-ir-bits-20261012/artifacts/compatibility/sites.tsv.gz`: outcomes[23].status=global
- `u-narrow-ir-bits-20261012/artifacts/compatibility/sites.tsv.gz`: outcomes[24].status=global
- `u-narrow-ir-bits-20261012/artifacts/compatibility/sites.tsv.gz`: outcomes[25].status=global

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 216 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-narrow-ir-bits-20261012.tar.gz.001.csv](u-narrow-ir-bits-20261012.tar.gz.001.csv).
