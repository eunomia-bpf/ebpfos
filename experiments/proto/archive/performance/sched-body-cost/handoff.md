# Handoff to U, V and P

Use the [measured results](analysis.md) and [complete coverage list](coverage.csv).
The scope is63 scalar bodies from135 frozen WK admissions, not135 timed
functions or real-entry replacements. All63 remain admitted in WK's later
completed scheduler table. Ordinary verification and its budgets are unchanged.

For U: preserve bounded immutable constant tables before scalarization.
`__accumulate_pelt_segments` has two32-entry lookups expanded by the compiler
into constant-valued switches. `changes.cpp:tables` recognizes contiguous
keys0…N−1, unique one-branch case blocks, one integer merge PHI, constant
case results and an unchanged default. For32/64-bit elements and a bound
representable in the index type, emit:

```text
if unsigned(index) < N:
    value = private_immutable_table[index]
else:
    value = original_default
resume at the original merge, with original arithmetic
```

Use the original source table when it remains available. Both PELT sites
share the same128-byte table. This is ordinary readonly BPF data, with the
bounds visible to the verifier; no unchecked pointer or kernel change.
Actual body code falls1,255→197 bytes /216→41 BPF slots /66→4 conditional
branches. The paired median improvement is0.61–1.82ns/call across four input
cohorts, with every copy/orientation/cohort median improving. Inspect
`changes-summary.csv`, `changes-differences.csv` and `changes-latency.csv`.

For P: `calc_load_n`'s final weighted sum exposes a register-pressure choice:

```text
old: x*a + (C-x)*b
new: x*(a-b) + (b << log2(C))   # C is a power of two; modular operations
```

Here `C=2048`. Keep the source rounding, final unsigned comparison, shift,
loop and completion condition. Do not add `nsw`/`nuw` assumptions. This
avoids keeping the second2048 constant live across the loop. The actual
stock JIT no longer uses `R6/RBX`, eliminating its push/pop, although code
grows156→160 bytes and33→34 slots. The aggregate paired differences are
−0.15/−0.16/0/−0.80ns across cohorts, but individual strata span
−1.09…+0.68ns. It is a measured register-allocation candidate, not a reliable
general speed rule. The removed save cannot be assigned an isolated ns cost
because arithmetic and register allocation changed together.

The negative control `shiftedUsers` reuses dominating shifted `n` values,
removing one BPF slot, but retains `RBX` and has no consistent gain; one
placement/orientation regresses10.24ns. Do not promote instruction-count
reduction alone into a performance claim. None of these changes splits a
loop or adds a budget/state buffer.

For V: no NULL checks are removed. The complete inventory has48 compiler
`null.use` sites in36 admitted bodies, all outside the timed subset. The
52 functions with used object pointers need actual allocation, initialized
fields, lifetime, ownership and required locks/execution context supplied
before a direct call can be justified. The other20 untimed functions use
globals, per-CPU state or assembly/context effects; e.g. `calc_global_load`
writes live load state and `wait_bit_init` initializes a global table.
The scalar binding does not establish those facts. No numeric-to-pointer
cast, fabricated object or absent-body stub is an acceptable timing control.

For P/V and RT's next cost run: the whole inventory has9 declared native
boundary call sites in5 functions and15 iterator kfunc sites in
`__pick_last_entity`, all untimed here. `inventory.csv` keeps declarations,
actual native-entry metadata, iterator entries, helper/indirect calls and
assembly distinct. Whole-set cost attribution remains open until these
real interfaces and contexts can execute. The direct shape is unchanged:
pin the admitted parent, validate the callable global prototype, resolve
and patch the target once, then retire the old parent after external Tasks
RCU quiescence for this non-sleeping task context. Nothing runs per call
except the patched call, body and return. A real object caller needs its
own checked argument/effect contract; the scalar prototype is not one.

Validation:189 baseline admissions plus9 paired-object admissions, all
434,184 timing windows checked, and10,248 paired edge-case records matching
separate native originals. Maximum processed instructions2,997, under the
unchanged1,000,000 limit. Full raw output remains under
`results/proto-sched-body-cost-20261015-01/`. There is no new kernel code,
product rule, native fallback or WK replacement-coverage credit.
