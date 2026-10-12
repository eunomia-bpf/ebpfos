# Protected CALL direction facts, 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode type-3 CALL recovery for DF analysis; retain execution-lowering obligations | Pending WK. Same-source scoped check: 0 → 19 emitted bodies among 33 former WK failures; type-3 first refusals 31 → 4; protected sites rebound 18 → 55. | One serial-CALL family: 1,024 separate-native/L1 KVM pairs, zero differences. |

Linux's `EX_TYPE_UACCESS=3` preserves DF. Both normal return and decoded fixup
must preserve clear DF before a following CALL. Execution decoding still
requires the protected-CALL rule. Linked native leaves supply their actual
DF summaries; no ABI is invented. Seven host controls pass, including set-DF,
wrong-handler and observed-pointer refusals.

LLVM 18.1.3; native Linux 7.1.8 #10 and L1 #17, image `5595d6a577075294`.
The family admits at 99 processed instructions, 296 JIT bytes, three
subprograms. Final rebuilt plugins are byte-identical to executed producers.
Real checks use raw canonical source units and WK's recorded recipe with
identical before/after inputs; no original body is loaded. Native CALL faults
and compiled hardware exception entry remain untested. Initial construction
and premature-build diagnostic failures are retained.
The initial shared-plan ownership refusal preceded staging; its P row is
published separately after the foreign owner committed their hunk.

Raw `results/p-protected-call-df-20261012/`, compressed after publication as
`results/p-protected-call-df-20261012.tar.gz`; [key CSV](protected-call-df-20261012.csv).
