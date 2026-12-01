# u-constructor-fields-20261012

Recorded 2026-10-10 from `results/u-constructor-fields-20261012`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u constructor fields 20261012. The commands, tables and diagnostics below define the recoverable scope.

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

Inspection listed 49 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-constructor-fields-20261012.001.csv](u-constructor-fields-20261012.001.csv).
