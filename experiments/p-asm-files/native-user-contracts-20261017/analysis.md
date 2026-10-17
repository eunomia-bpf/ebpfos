# Native user-address forwarding, October 17

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Infer existing `arg:address` through proven native address forwarding | `__x64_sys_sched_rr_get_interval`: advanced 1, admitted 1, lost 0; scheduler linked in place **9 together**, retaining 8 | **4,096** native syscall/direct-kfunc comparisons, **0 differences**, including NULL, unaligned, guard-page and partial-copy faults |

The generic generator adds **29 parameter contracts** in one image. Both image BTF and source must identify a user pointer with matching complete prototypes; every use must forward the exact address to an already checked address parameter or make a local comparison. Dereferences, escapes, unknown calls, incompatible tags, pointer promises and interposable bodies refuse inference. Eighteen host controls pass; repeat inference adds zero and preserves BTF bytes.

The same nine-body object rejects at `put_timespec64` on the baseline image and loads after inference. The common controller switches all nine through two JIT versions; 36 entry/JIT byte observations match, and forced failure restores the native set. Native and compiled BusyBox runs produce 46 and 47 identical complete workload blocks respectively; source-hit counts are unmeasured. No timing study. The family JIT has one plain direct call to the unchanged native callee, with no adapter.

All **8,518** native callable IDs/prototypes remain equal. Inference preserves the 78,208 existing BTF records and appends 29 tags. The image builder separately refreshes three DATASEC records and adds twelve storage records; whole `.text` hashes differ, while `put_timespec64` machine code is identical. No verifier, kernel source, budget or KOperation changes.

Raw: `results/p-user-contracts-20261017/`, including failed fixture attempts, verifier logs, native/compiled/rollback journals and frozen sources. Adjacent CSVs contain the key data (494,313 bytes). [Contracts](contracts.csv), [loads](loads.csv), [journal](journals.csv), [family](family.csv), [identities](identities.csv). LLVM/Clang 18.1.3; real KVM, four CPUs. Canonical inputs were borrowed.

Build `tools/componentizer/native_set/build-user-contracts.sh BUILD`; invoke `BUILD/infer-user-contracts NATIVE_IR IMAGE_BTF REGISTRY OUTPUT_PREFIX REPORT.json`. Feed the generated BTF and appended `.def` contracts into the existing image builder. Retained handoff base: `.build/p-native-binding-bulk-20261014/string-contracts/entry-intake/slot-coalesce/user-contracts/` (`image/`, `registration.def`, `compiler.def`, `component/`, `runtime/`, `replay-sources.tar.gz`). This scoped result is independent of RT/WK aggregate counts.

Disk: retired the previously pushed slot-coalesce image (203,292,672 allocated bytes); post-push raw/build retirement is recorded separately.

Post-push retirement: removed 13 own raw/scratch paths, **1,420,865,536 allocated bytes**; kept one root P build tree and the current integration image. See [retirement](post-push-retirement.csv).
