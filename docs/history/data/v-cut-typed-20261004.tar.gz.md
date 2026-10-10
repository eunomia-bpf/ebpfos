# Typed-entry retries on pinned October 4 cuts

Recorded from `results/v-cut-typed-20261004.tar.gz`. Historical V trials compile selected original Linux bodies using Clang/LLVM 18.1.3 and matching-image BTF entries. The [input settings](v-cut-typed-20261004.tar.gz.inputs.csv) distinguish pinned `f696333e3` canonical IR/image arms from U's later native-import registration images, and preserve compiler revision, provider, entry and feature choices. These changed settings prevent treating every arm as one controlled comparison.

The [per-function outcomes](v-cut-typed-20261004.tar.gz.coverage.csv) and [summary](v-cut-typed-20261004.tar.gz.summary.csv) keep compile-only selections separate from merged typed-entry guest results. Emission can complete while every attempted typed entry rejects on pointer provenance, invalid access, unsupported native ABI or missing external BTF. `mnt_get_write_access`'s later selected retry stops at the `atomic_add32` descriptor requirement before emitting an object. No successful typed-entry admission is retained.

The [global lookup](v-cut-typed-20261004.tar.gz.global-lookup.csv) resolves a headerless table using its saved C writer: it prints the global name and signed `btf__find_by_name_kind(..., BTF_KIND_VAR)` return. `file_systems`, `emptied_ns` and `vsyscall_gtod_data` return negative missing-name results; those values are not valid type IDs or verifier verdicts. The reader's schema hold is resolved without inventing missing BTF records.

The [load returns](v-cut-typed-20261004.tar.gz.load-outcomes.csv) and [guest observations](v-cut-typed-20261004.tar.gz.guest-batches.csv) preserve actual four-vCPU KVM evidence, including earlier provider/typed batches and the later U image. Aggregate typed tables inherit prior outcomes; each is not a newly executed complete batch. In the U-latest UART cases the raw diagnostic is an unregistered operation ID, while its saved aggregate calls that `verifier_reject`; both remain recorded. Guest-end markers precede recorded ioperm/init shutdown panics. No successful source-body execution or eBPF kernel boot follows.

Current assessment: matching BTF declarations and a compiled typed wrapper did not establish admitted pointer access. The [historical V analysis](../2026-10-10-v-verifier-rounds.md) and [loaded-pointer lesson](../../lessons/loaded-pointer-is-scalar.md) retain the failed typing boundary. The [schema lesson](../../lessons/headerless-result-tables.md) also applies. Today's typed memory model requires real source-field type/authority obligations; historical native imports, manual entry graphs and coexistence supply no current admission or WK gain.

Storage, date, raw availability and freed allocation are in the [index](INDEX.md). Original extracts remain indexed alongside the named supplements. No compiler or guest was run for this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
