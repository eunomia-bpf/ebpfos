# Exact unsigned pointer clamp, 2026-10-03

The latest completed matching-image KVM set is
`results/u-busybox-cmpxchg8-20261003/candidate/coverage.tsv`: **159/993**
BusyBox-executed functions compile to BPF and **59/993** pass the stock
verifier. Its same-image control is **156/58**; that **+3/+1** is U's per-CPU
byte compare-exchange change.

The exact `cmp $1,$0; cmova $1,$0` form in `mask_user_address` returns the
smaller unsigned value of the address and limit. The compiler now lowers only
that form and signature to an IR unsigned comparison and select. The generated
table changes form 263 from `unmapped` to `ir_unsigned_pointer_clamp`; a
standalone exact-form fixture reports `P_X86_LOWER changed=1 unmapped=0` and
emits a BPF object with LLVM 18. Native x86 assembly and the IR formula
agreed on 49 boundary-value pairs.

The form occurs in the direct-call closures of **41** functions in the saved
matching-image BusyBox set; none has it as its sole unmapped form. This rule
therefore changes **0** complete closures: **+0 compiled, +0 verified** in the
cited set. There is no new guest load or live-execution claim for this rule.
Arena compat isolation is not verification.
