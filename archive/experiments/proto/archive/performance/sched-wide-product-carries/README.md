# Recover both words of the source accounting multiply

Question: can recovering the complete source `MUL64r` product remove low-word
reconstruction and reduce the ten spill slots left when composed with the
two-digit scheduler divider? The earlier carry prototype handled a signed
eligibility comparison; this one handles both unsigned output words.

Setup: LLVM18, the retained RT scheduler object and native image, ordinary
verifier/JIT dumps, separate native and compiled KVM arithmetic runs, and RT's
existing observer-free group switch. No new timing study.

Result: `cputime_adjust` loses **12 instructions and35 JIT bytes**. Composed
with the two-digit divider, it loses12 instructions and34 bytes. Spill slots
stay7 and10 respectively; the composed version adds one stack access. This
removes redundant arithmetic but does **not** solve register pressure.

The actual IR rewrite matches all65,536 full-width native product pairs in
KVM. Five positive compiler controls pass; eight damaged products refuse.
Six complete-object loads pass, including the two switch copies. The same
135 bindings(93 logic/42 stubs) switch under BusyBox with one journal,
zero observers/errors and540 matching entry records. No new source hits,
active-set growth, scheduler-state differential or speed result is claimed.

What it teaches: emit the low word as ordinary `a*b`, and compute the high word
with two sequential carries. Native still needs only one MUL instruction;
ordinary BPF needs word arithmetic. Shorter arithmetic alone does not remove
spills or establish the few-nanosecond target.

The borrowed image retains its historical2048-subprogram cap, versus its
upstream parent's256. No limit/check changes here; these are diagnostic loads
pending a coherent256-cap replay. This is prototype code, outside the product.

[Analysis](analysis.md), [exact U/V/P/RT handoff](handoff.md),
[arithmetic argument](arithmetic.md), [body counts](selected.csv),
[instruction ledger](instructions.csv), [all machine edits](machine-edits.csv),
[reproduction](reproduce.md).
Raw: `results/proto-sched-wide-product-carries-20261016-01/`.

Finished raw output was retired after push and zero readers;
[retirement record](cleanup.md). Owned `.build` trees remain0.
