# DIV64 scratch frame placement (2026-10-05)

R's completed preserved-ABI checkpoint records `cputime_adjust` (4536)
stopping at `unsupported dynamic stack allocation`, located at the source
DIV64 inline asm. The MC lifter already translates that opcode; it allocated
the helper's private remainder slot at the call site. LLVM BPF requires a
static slot in the caller's entry block, including for conditional/loop sites.

The C++ lifter now allocates that slot at the first entry insertion point.
Each source call site still has a distinct slot, and the synchronous private
helper writes it before the caller reads it. No source pointer escapes or
source memory effect is moved. Opcode matching and division arithmetic are
unchanged; the existing defined-domain restriction remains: divisor nonzero
and high dividend word below divisor. Faulting x86 inputs are not covered.

The added conditional-call fixture reproduces the exact BPF codegen failure
before the change, then emits directly through LLVM afterwards. Native
differentials compare original x86 asm and lifted IR on **200,000 inputs**,
including both division and bypass paths. Guarded section and signed-divide
forms still remain untouched.

The actual pinned `cputime_adjust` cut was rebuilt with R's same frozen
20556063 C++ pipeline and ABI dictionary, changing only the DIV scratch
placement: **0 to 1 compiled** for this selected root. Its actual C++ typed
entry is present in the BPF object. This is a compiler result, not stock
admission or composed execution. Raw selected result:
`results/p-div-slot-20261005/{before,after}.json`; diagnostic object:
`.build/p-div-slot-paired/objects/4536.o`. Native paired logs:
`results/p-unified-loops-20261005/div64-{before,after}.log`.

Latest full cohort checkpoint remains
`results/r-unified-preserved-20261005/summary.json`: **778 / 1,031 compiled**,
209 codegen failures, 42 entry failures and two lower failures;
admitted/loaded/running are null. The selected rebuild is not added to that
aggregate. **Full-cohort compiled movement from this fix is unmeasured;
admitted and composed movement are also unmeasured.** No BusyBox substitution
is claimed for that selected check. The subsequent [full rerun](UNIFIED.md)
measures **778 to 779 compiled**, with `cputime_adjust` the sole new compiled
root and no baseline loss. Stock admission and composition remain unmeasured.
