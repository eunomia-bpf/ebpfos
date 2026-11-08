# Local callback records after selector refusal

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Keep proved local-record inlining available when literal-only partial evaluation refuses | Pending WK; 22 callers now bypass the open sorting hub | Eight new and 102 existing host controls pass; 30 unchanged source bodies match with LLVM; no new KVM differential |

Paired checks using WK's frozen lowering stages compile 20/22 changed originals in both arms; two retain their existing return-ABI/indirect-call stops. No compilation loss or added indirect call. Four scoped baseline lengths differ by 4–6 instructions from WK, so this does not claim original-object equality.

Replacing only the 22 checked rows in WK `084455Z`'s saved graph removes sorting-hub reach from **14,852 original roots / 1,575 CORE / 836 recorded BusyBox functions**. Six original roots still reach `do_swap`; xattr and wait barriers remain. These are dependency counts; admission and closure-complete require WK's next full run.

Raw: `results/sc-helper-parameter-types-20261013/` (compressed); [key data](local-record-fallback-20261013.csv). Actual callback operands, prototypes, source loops and writes survive ordinary inlining; no new native entry or KOperation. Initial selection, duplicate-lowering, metadata-liveness and host-control failures remain in raw.
