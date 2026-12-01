# u-source-instruction-writers-20261012.tar.gz

Recorded 2026-10-10 from `results/u-source-instruction-writers-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/source-instruction-writers-20261012.md](../../archive/experiments/u-imports/source-instruction-writers-20261012.md):

> Raw: `results/u-source-instruction-writers-20261012/`, compressed original
> source/table controls, compiler commands/snapshots, paired generated IR/ELFs,
> verifier logs/JIT, guest consoles/output archives, WK result/comparison,
> differential records and hashes. Compiler snapshot `001c8bfca` plus these two
> C++ changes; LLVM **18.1.3**. Actual L1 candidate image
> `b08eed32ca0aa060e493d988fca405cb66a1c320ebdf7f27a6d34f61ee82a236`,
> companion BTF/vmlinux
> `80371effedd7c55f22b3ae026076da3b7a857081b7ad083fe4a52e5d97d10608`;
> separate native image
> `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
> The private candidate's actual bytes identify it; no fixture-free kernel
> revision is claimed. `identities.json.gz` records new field-tool, paired
> assembly plugins, executor/object and BTF hashes; `compiler-pair.json.gz`
> records both identical ELF hashes. Kernel source/gitlink and verifier limits
> are unchanged. Only affected selected units ran; no whole-image batch or
> canonical IR/BTF/image copy.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-source-instruction-writers-20261012/wk-containing-result.json.gz`: named_subprograms[8].verdict=rejected
- `u-source-instruction-writers-20261012/wk-containing-result.json.gz`: named_subprograms[9].verdict=rejected
- `u-source-instruction-writers-20261012/wk-comparison.json.gz`: current.own_body_admitted=0
- `u-source-instruction-writers-20261012/wk-comparison.json.gz`: delta.own_body_admitted=0
- `u-source-instruction-writers-20261012/wk-comparison.json.gz`: previous.own_body_admitted=0
- `u-source-instruction-writers-20261012/artifacts/host-compat/guarded-integer-writes.tsv.gz`: outcomes[1].status=unresolved
- `u-source-instruction-writers-20261012/artifacts/host-compat/poison-phi-writes.tsv.gz`: outcomes[0].status=unresolved
- `u-source-instruction-writers-20261012/artifacts/host-compat/poison-phi-writes.tsv.gz`: outcomes[1].status=unresolved

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 785 regular files and read 349 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-source-instruction-writers-20261012/artifacts/host-compat/module-asm-writer-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-source-instruction-writers-20261012/artifacts/host-compat/guarded-after-store-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-source-instruction-writers-20261012/artifacts/host-compat/poison-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-source-instruction-writers-20261012/artifacts/host-compat/nonnull-load-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-source-instruction-writers-20261012/artifacts/host-compat/nonnull-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-source-instruction-writers-20261012/artifacts/host-compat/bulk-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-source-instruction-writers-20261012/artifacts/host-compat/guarded-call-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-source-instruction-writers-20261012/artifacts/host-compat/external-initializer-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

31 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-source-instruction-writers-20261012.tar.gz.001.csv](u-source-instruction-writers-20261012.tar.gz.001.csv).
