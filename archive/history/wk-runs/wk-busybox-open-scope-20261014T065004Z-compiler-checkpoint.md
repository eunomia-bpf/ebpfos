# BusyBox root compilation checkpoint

All **1,012 original root compile attempts joined: 740 compiled**, versus
757 in the preceding scoped result: **3 gained / 20 lost, net −17**.
[Named gains/losses and causes](wk-busybox-open-scope-20261014T065004Z-compiler-checkpoint.csv).
Every loss is a native-set source ABI / matching-image FUNC_PROTO mismatch
(V diagnostic owner; P supplies the prototypes). `slab_alloc_node` stops
8 roots, `shmem_get_folio_gfp` 3, `__free_slab` and `flush_sigqueue_mask` 2 each;
five other native prototypes stop one root each. These are first terminal
compiler stops, not complete later-barrier lists. None of the twenty losses
was previously own-body admitted or closure-complete.

Real required callee compilation is still running. **KVM admission and closure
are pending**, with no new scoped KVM call at this checkpoint. All roots retain
their own body; no native root or placeholder receives compilation credit.
Changed compiler/image/boundary prevent isolated causal attribution.
The active measurement stays fixed. P's next physical ABI image is queued
behind this result's audited publication; its focused host gains remain
unmeasured by WK.

Raw `results/wk-busybox-open-scope-20261014T065004Z/root-compilation-checkpoint.json.gz`
retains all named root rows, and `compile/<id>/native-boundary.gz` retains the
actual source ABI diagnostics. This readback changes no compiler output,
verifier rule, budget or whole-image input. Final audit/result will own
admission, closure and the complete failure/owner grouping.
