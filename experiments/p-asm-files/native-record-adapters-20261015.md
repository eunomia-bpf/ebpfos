# One BTF record-adapter generator

| Group | Whole-boundary coverage | Class instances removed / new admissions | Differential PoC |
|---|---:|---:|---|
| Image FUNC_PROTO → typed argument/result record | 5,569 / 5,577; 8 variadic refusals | 0 / 0: caller wiring and registration pending | One family, 16,384 KVM comparisons, zero differences |

[Counts/identities](native-record-adapters-20261015-counts.csv), [all entries 1](native-record-adapters-20261015-entries-01.csv), [2](native-record-adapters-20261015-entries-02.csv), [3](native-record-adapters-20261015-entries-03.csv), [4](native-record-adapters-20261015-entries-04.csv), [refusals](native-record-adapters-20261015-refusals.csv), [carrier checks](native-record-adapters-20261015-carrier.csv).
One native C module compiles all generated adapters with BTF value-size assertions;
28 entries have value-record arguments, 196 exceed five arguments, 3 return records.
The four-case family covers value arguments, two-register results, eight arguments
and a pointer/record mixture against independently compiled source oracles.
Five C dump warnings and the initial named-INT declaration errors remain raw.

This is the generator/ABI PoC, not an activated boundary. All 4,937 pointer-bearing
records retain their types; no pointer is encoded as a scalar. Real KVM rejects
both carrier attempts: the first uses a kernel ID for a program-local allocator;
the corrected local ID reaches the native call and fails exact BTF identity.
No matching rule or verifier check is relaxed. A checked image-typed record
producer and field contracts are still required, as are native physical-ABI
validation, caller wiring and unresolved-extern binding. BTF by itself cannot
reconstruct missing variadic argument types or undo native IPO signatures.
No BPF, original entry, whole-image eBPF compilation or new registration executes.

Raw: `results/p-native-record-adapters-20261015/`, compressed tools/sources,
whole-boundary generated C/IR, actual KVM serial/verifier outputs and failed attempts.
The caller compiler/image are unchanged. Latest WK regressions have no P owner.
