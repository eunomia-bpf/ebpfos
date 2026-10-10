# Assembly batch

WK owns the only full-image run. Last completed `wk-20261009T212020Z`:
**13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**.
Active `wk-20261010T001808Z`: **13,851 compiled**, admission pending.
Its 58 GS compilation losses include eight previously admitted and five
previously closed bodies. Scoped replay recreates their retired CPU arrays;
restoring that representation would violate the design. Routing is now U.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
| Existing MOV64 exception lowering, tested on the highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

Evidence: `results/p-regression-routing-20261010.tar.gz`: selected source units,
CPU-array replay, compiler identities, matching-L1 comparison and raw KVM load.
Canonical BTF lacks `fault_mov64` (25 bindings); matching L1 supplies it
(59 bindings). WK must select its matching image/BTF explicitly to measure
these existing lowerings; this scoped result does not change its canonical headline.
`copy_from_kernel_nofault` and `_prb_read_valid` still first reach GS (U);
the former also retains its incoming fault-result context obligation (P7).

Last verified all-120 MC run (`37b6cc4d`, matching L1):
**34 lifted / 47 weak C-body alias obligations / 39 unavailable**, zero losses.
Active WK's frozen compiler/canonical BTF: **29 / 47 / 44**, not the same inputs.
SC owns trampolines. Prior configured-branch family: 1,024 separate native/eBPF
KVM pairs, zero differences; eleven CFG/register and ten batch host controls.
Evidence: `results/p-inert-ex-20261010.tar.gz`.

Execution-context/stack state remains P7/P8. Verifier semantics and limits
are unchanged. All-eBPF boot and BusyBox remain untested.
