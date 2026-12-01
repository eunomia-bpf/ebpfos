# u-constructor-fields-20261012.tar.gz

Recorded 2026-10-10 from `results/u-constructor-fields-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/constructor-postconditions-20261012.md](../../archive/experiments/u-imports/constructor-postconditions-20261012.md):

> Raw: `results/u-constructor-fields-20261012/`, compressed commands, early host
> include/member errors, complete compiler/header snapshots and before/final
> producers, four selected original writer units, host outputs, source/ELFs,
> KVM consoles/verifier output and all native/BPF records. LLVM **18.1.3**.
> Representative ELF `2aae804517f8f77820f58be52e3a9238009b2277e140e11fed19470a3bc0d597`.
> Actual L1 image `5685a9928bbedf5273911ddfdb66969e3463e3b04f451c930b74e3c2c1a9068b`,
> matching queried vmlinux/BTF `654be62fb9da4098a096731fa63134001e7373b35bc753944ffd1c79163e266c`;
> separate native image `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
> `identities.json.gz` retains producer/executor identities; `unchanged-tables.json.gz`
> retains all 25 byte comparisons. The native oracle is compiled from the actual
> same C source, not a formula or mock. Canonical assets stay in place and no
> whole-image batch runs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-constructor-fields-20261012/build.log.gz`: tools/componentizer/idioms/pointer_field_postconditions.h:59:17: error: use of undeclared identifier 'DbgInfoIntrinsic'
- `u-constructor-fields-20261012/build.log.gz`: tools/componentizer/idioms/field_write_table.cpp:625:90: error: no member named 'first' in 'ebpfos::LockedBitsFootprint'
- `u-constructor-fields-20261012/verified-12525.log.gz`: {"argv": [".build/u-constructor-fields/field-tool-frozen", "--input", ".build/u-field-identity/core-writers/12525.bc", "--btf", ".build/wk-typed-store-e538a77cc/image/vmlinux", "--table", ".build/u-constructor-fields/verified-12525/scalar", "--load-table", ".build/u-constructor-fields/verified-12525/load", "--report", ".build/u-constructor-fields/verified-12525/sites", "--pointer-table", ".build/u-constructor-fields/verified-12525/pointers", "--nullability", ".build/u-constructor-fields/verified-12525/facts", "--postconditions", ".build/u-constructor-fields/verified-12525/postconditions"], "rc": 0}
- `u-constructor-fields-20261012/verified-12511.log.gz`: {"argv": [".build/u-constructor-fields/field-tool-frozen", "--input", ".build/u-field-identity/core-writers/12511.bc", "--btf", ".build/wk-typed-store-e538a77cc/image/vmlinux", "--table", ".build/u-constructor-fields/verified-12511/scalar", "--load-table", ".build/u-constructor-fields/verified-12511/load", "--report", ".build/u-constructor-fields/verified-12511/sites", "--pointer-table", ".build/u-constructor-fields/verified-12511/pointers", "--nullability", ".build/u-constructor-fields/verified-12511/facts", "--postconditions", ".build/u-constructor-fields/verified-12511/postconditions"], "rc": 0}
- `u-constructor-fields-20261012/verified-5310.log.gz`: {"argv": [".build/u-constructor-fields/field-tool-frozen", "--input", ".build/u-field-identity/core-writers/5310.bc", "--btf", ".build/wk-typed-store-e538a77cc/image/vmlinux", "--table", ".build/u-constructor-fields/verified-5310/scalar", "--load-table", ".build/u-constructor-fields/verified-5310/load", "--report", ".build/u-constructor-fields/verified-5310/sites", "--pointer-table", ".build/u-constructor-fields/verified-5310/pointers", "--nullability", ".build/u-constructor-fields/verified-5310/facts", "--postconditions", ".build/u-constructor-fields/verified-5310/postconditions"], "rc": 0}
- `u-constructor-fields-20261012/compatibility.log.gz`: POINTER_FACT_CONTROLS passed=31 deterministic=1 source_unchanged=1 read_promotions=0
- `u-constructor-fields-20261012/compatibility-verified.log.gz`: POINTER_FACT_CONTROLS passed=31 deterministic=1 source_unchanged=1 read_promotions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 52 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-constructor-fields-20261012.tar.gz.001.csv](u-constructor-fields-20261012.tar.gz.001.csv).
