# Scheduler checked-dispatch import

| Rule / group | Advanced / admitted / lost | Differential test |
|---|---|---|
| Normalize the stock exception import; all159 scheduler call/address functions | 117 call owners advance past the LLVM declaration failure; admission unmeasured; lost0 lowerings | Before: LLVM abort; after: all159 verify. Exactly the same152 calls and52 typed address uses; no new target sites |
| Consume only explicit checked bindings from a registration manifest | Same85 checked bindings in capture, compiler and class-only definitions | 12 controls,7 expected refusals; two unknown wide calls and five automatic no-op cases remain unchanged |

149 functions contain a rewrite. The152 calls cover all95 unresolved-indirect
first stops in [WK142559Z](../../history/wk-runs/wk-sched-compiler-refresh-20261015T142559Z/analysis.md).
This scoped lazy LLVM reader is not a module compilation/admission batch.
The14 refused address uses still need nine compatible source-reference providers.

The original `bpf_throw` definition is hidden and `dso_local`; an external
`.ksyms` declaration needs default visibility. Its registered stock signature,
BTF tag, explicit failure branch and normal verifier checks remain required.
Ordinary source lookup stays strict; capture metadata can retain original and
adapter entries, while the compiler definition selects the ordinary binding.

Inputs: canonical IR/BTF borrowed in place, LLVM18.1.3, P's
[common compiler definition](../../../experiments/p-asm-files/native-common-catalog-20261015.def)
and matching image (`bzImage` SHA256 `9e5b95be82c8`).
[P's KVM report](../../../experiments/p-asm-files/native-common-catalog-20261015.md) records
5,895 registrations but also the current image's stock `bpf_throw` unwinder
rejection. This step adds no KVM execution; a supported stock unwind
configuration, WK admission/closure and safe component publication remain pending.

[Counts](SCHEDULER-COMMON-IMPORT-20261015-counts.csv),
[functions](SCHEDULER-COMMON-IMPORT-20261015-functions.csv),
[sites](SCHEDULER-COMMON-IMPORT-20261015-sites.csv),
[controls](SCHEDULER-COMMON-IMPORT-20261015-controls.csv),
[commands](SCHEDULER-COMMON-IMPORT-20261015-commands.csv),
[identities](SCHEDULER-COMMON-IMPORT-20261015-identities.csv).
Compressed raw: `results/sc-common-scheduler-20261015/evidence.tar.gz`;
includes the initial capture-parser abort, two declaration-failure repeats,
source snapshots and the successful scoped check. No canonical image/IR/BTF copied.
