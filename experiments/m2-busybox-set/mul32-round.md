# Exact x86 `mull` lowering, 2026-10-03

The latest completed matching-image KVM set is
`results/u-busybox-cmpxchg8-20261003/candidate/coverage.tsv`: **993** exact
BusyBox-executed functions, **159** BPF compilations, **59** stock-verifier
admissions. Its same-image control has **156/58**; the **+3/+1** change belongs
to U's typed per-CPU byte compare-exchange rule.

The exact `mull %edx` form in `__const_udelay` multiplies the low 32 bits of
the two operands and returns the zero-extended high and low 32-bit halves in
EDX:EAX. The new generic compiler rule replaces that form with one 64-bit IR
multiply, a right shift, and masks. It checks the complete form, constraints,
signature, and side-effect flag before lowering. The saved linked IR reports
`P_X86_LOWER changed=1 unmapped=1` for `__const_udelay`; the remaining form is
its per-CPU load. A standalone exact-form fixture reports `changed=1
unmapped=0` and emits a BPF object with LLVM 18. Native x86 assembly and the
IR formula agreed on 36 boundary-value pairs.

On U's saved matching-image form inventory, this form occurs in the direct
call closure of **640** executed functions, but **zero** have it as their sole
unmapped form. Clearing it releases no x86 preflight stop, so this round's
BusyBox-set delta is **+0 compiled, +0 verified**. No new guest load or live
execution is claimed for this rule; the set result above is the cited real
four-vCPU KVM run. Arena compat isolation is not verification.
