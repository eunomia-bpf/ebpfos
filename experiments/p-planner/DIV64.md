# MC DIV64r lift on the pinned BusyBox cut

The instruction lifter now binds the three operands of unsigned `divq` from
their `{ax}`, `{dx}`, and `rm` constraints, parses the instruction with LLVM's
X86 MC parser, and accepts only `DIV64r`. A private IR subprogram performs
the 128-bit dividend / 64-bit divisor using a 64-iteration loop of 64-bit
operations. The quotient returns in the first result field and the remainder
in the second. The loop keeps BPF stack use bounded; an initially unrolled
version failed BPF codegen at the 512-byte stack limit.

Native x86 `divq` and lifted IR agreed on 100,000 seeded inputs with nonzero
divisors and high dividend words smaller than the divisor, including high
words at `divisor - 1` and low words at `UINT64_MAX`. The existing `MUL64r`
fixture also passed 100,000 inputs. Signed `IDIV64r` and section-bearing asm
remain unchanged by the new rule. The exceptional x86 divide cases trap;
this IR rule is checked on the defined quotient/remainder domain and does not
claim equivalent trap behavior.

The complete pinned-image per-function cut used the same 1,031-function
BusyBox cohort, Linux image `f696333e3`, Clang/LLVM 18.1.3, frozen cut and
section passes, and the candidate P plugin. Eight four-vCPU KVM guest batches
exited zero. Against the preceding P cut, BPF compilation moved
**886 to 887** and stock-verifier admission stayed **159**. Row-wise, only
`cputime_adjust` changed its compiled verdict. It lifted both its `MUL64r`
and `DIV64r` sites, emitted BPF, then the guest denied its first native
`_raw_spin_lock_irqsave` import; the new loop was not reached by the verifier.
No composed route was rerun, so the attributable composed gain is **0
observed**. The latest separate selected-221 route recorded 25 substituted
and 22 exercised functions; it uses different selected objects and is not a
paired P result. Arena compat isolation is not verifier admission.

Raw coverage and guest logs: `results/p-asm-div64-20261004/canonical-cut/`.
The focused KVM target is in `results/p-asm-div64-20261004/target-loop/`.
The selected-cut preflight residue still starts with `PUSHF` (33 roots),
`.altinstructions` (22), `CLI` (9), `__ex_table` (7), and `STI` (5);
`DIV64r` was one root before this rule. Sections belong to U and CPU-state
opcodes to Q. The full candidate has no new stock admission from P.
