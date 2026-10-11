# Current assembly handoff

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Existing MC lifter, all 120 real extents together, with the narrow-exchange image's bindings | Unmeasured: 35 lifted bodies, 47 aliases, 38 unavailable bodies and five caller variants; all 120 body statuses agree with WK `052645` | Existing family evidence in [BATCH](BATCH.md); no new rule or KVM execution in this step |

[Key data](batch-handoff-20261011.csv) cites
`results/p-source-df-transfer-20261011/`, compressed to its adjacent `.tar.gz`.
LLVM 18.1.3 validates the emitted IR. The compiler source snapshot, commands,
all-120 report and eight selected original source units are retained; canonical
IR/BTF/images were read in place. This is an MC pass, not another whole-image
compile/load batch. WK's completed cross-image comparison has zero losses;
there is no P regression to repair or new admission attribution here.

Core requirements remain explicit: `_copy_from_user` needs user-memory access
state and fault-prefix semantics; `__switch_to_asm` needs the incoming execution
stack; traps and unsafe MSR recovery need typed exception frames and compiled
Linux handlers. The eight DF-related CALL failures loop over user-access
helpers. Read-only source probes find no clear-DF fact across those helper
returns in the extracted units; changing that analysis alone would leave their
user-access bodies unavailable. No precondition was assumed or rule added.

WK handoff: `.build/p-source-df-transfer-20261011/assembly.bc` and
`assembly-report.json`; matching bindings/image/BTF remain under
`.build/p-narrow-exchange-contract-20261011/` (kernel `66167d80e`). WK's
running `081925` image is older, so narrow-exchange admission credit still
requires its next matching image. SC owns static-call trampolines; U/V retain
the nofault, per-CPU and pointer obligations at the other core hubs.
