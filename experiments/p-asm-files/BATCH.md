# Assembly batch handoff

| Rule / completed work | Functions newly admitted | Differential test |
| --- | --- | --- |
| Whole assembly batch and WK module pass: 120 rows, 11 IR definitions, 47 C-body alias obligations, 62 unavailable | WK admission pending | Existing 12 MC diagnostics and batch binding/overlay diagnostic pass; no new instruction semantics |
| Address-byte proofs through private direct callers; preserve existing scalar count guards | `__memcpy` in its complete compiled tail-call path; WK count pending | 1,024 separate native/eBPF KVM pairs, zero differences; full copy/fill buffers and returns |
| Address-loop count regression control | No new function; `sha256_ni_transform` admission retained | 1,024 separate native/eBPF KVM pairs, zero differences; independent compression review |

Completed before the whole-image course correction: compiler commits
`a3e3a191`, `a0d81b92`; copy batch `7506c82d`. Copy stock admission is Linux
7.1.8 `#10`, 6,611 instructions at the unchanged 1M limit, states 4/144/77;
four retained subprograms. The frozen original-graph join is 99→100/21,462,
with zero additional unavailable-body releases; it is not a WK measurement.

Raw: `results/p-asm-copy-scalar-20261007.tar.gz`,
`results/p-asm-copy-chain-20261007.tar.gz` (scalar-bound rejection),
`results/p-asm-copy-entry-20261007.tar.gz` (address-byte rejection), and
`results/p-asm-sha-guard-regression-20261007.tar.gz`. The copy archive retains
summaries, body membership, verifier and guest logs, commands, emitted source
graph, same-ledger measurements and compiler diagnostics. These private test
contexts do not admit original kernel callers.

Whole-batch output: `results/p-asm-batch-20261007.tar.gz`, containing
`assembly.bc` (47 KB), `report.json`, compact existing inventory, commands and
diagnostics. Failures: exception recovery 24; ABI 22; architectural stack 4;
typed data relocations 4; call ABI 2; direction flag 2; external branches 2;
opcodes 2. The first two core dependencies remain `copy_mc_enhanced_fast_string`
(machine-check recovery type 14) and `__switch_to_asm` (task context).

Rerun: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
It references canonical inputs and streams the original image from its
existing archive into memory; no canonical IR, BTF or image copy is written.

WK handoff: build `tools/componentizer/plan/asm_file_batch.cpp` as an LLVM 18
pass plugin with `-DEBPFOS_ASM_BATCH_PLUGIN -shared -fPIC`; run
`ebpfos-asm-file-batch` before per-function extraction. Set
`EBPFOS_ASM_FILES_CATALOG` to the compact `catalog.json`,
`EBPFOS_ASM_FILES_FEATURES` to canonical `feature-bits.tsv`,
`EBPFOS_ASM_FILES_IMAGE=-` and pipe the archived original `image.elf` to stdin.
`EBPFOS_ASM_FILES_REPORT` selects the report output. This edits the original
module in memory, including constraint-bound direct calls; alternatively WK
can call `asm_lifter::liftAssemblyBatch` from `asm_file_batch.h`. The standalone
overlay contains only assembly definitions, constants and declarations.
Aliases retain prototype-linking obligations. `__SCT__*` rows are excluded.
