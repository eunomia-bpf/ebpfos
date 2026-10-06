# Pure value intrinsics in native import contracts

The C++ splitter now accepts a native body's LLVM intrinsic call when LLVM
proves it accesses no memory and has no side effects. This admits value
operations without a per-opcode list. Native or indirect calls, stores,
atomics, volatile accesses, traps and cycle-counter reads remain excluded.
The existing BTF prototype, buffer-size and returned-reference checks remain
in force; this rule only supplies a non-sleeping, read-only body proof.

Host measurement uses the current `6531fb1b5` matching canonical IR and native
symbol/BTF inventories, LLVM 18.1.3, and R's completed cut extraction for the
1,006 BusyBox roots. Its baseline authority output is byte-identical to R's
generated in-image include. No deleted Python generator was used.

| Host result | Before | After |
| --- | ---: | ---: |
| Native bodies with the proof | 1,979 | 2,027 |
| Generated eligible native import IDs | 164 | 167 |
| Generated IDs including four context wrappers | 168 | 171 |

The added imports are `vruntime_eligible` in `dequeue_entities` and
`pick_next_entity`, and `maximum_alignment` and `total_mapping_size` in
`load_elf_binary`: four binding edges in three roots. `timestamp_truncate`
gains a body proof but remains excluded for its aggregate return ABI.
All original body proofs remain. The cut regression covers pure arithmetic
intrinsics and rejects effectful intrinsics, unknown calls, volatile reads,
stores and atomics.

A read-only libelf inspection of R's current native ELF finds 77 existing
COMMON IDs (69 generic, one map iterator, four rqspinlock, three arena).
The candidate generated set would bring this to 248, below the unchanged
256-entry bound. This checks static capacity; it is not guest admission.
The existing standard COMMON registration and component filter consume the
generated include without a kernel change.

**Execution change is unmeasured.** R's active current-pin round froze the
earlier splitter; the next matching native build must regenerate its include
with this rule. The latest completed canonical oracle remains 768 compiled /
22 admitted /21 running on the earlier 992-root cohort. U's separate matched
981-root provider round remains 756 /23 /21, with 220 first permission,
115 container-offset and 16 distinct-kfunc-limit failures. No new compiled,
admitted or running function is claimed from this host measurement.

Raw host commands, proof inventories, authority reports, affected roots,
identities and regression log: `results/u-intrinsic-authority-20261006.tar.gz`.
Latest guest evidence: `results/m2-unified-c850-20261006.tar.gz` and
`results/u-provider-bind-20261006.tar.gz`. Next: R's matching-image before/after
load and composition, followed by the remaining lifetime/effect contracts.
