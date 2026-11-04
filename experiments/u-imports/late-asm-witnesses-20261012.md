# Restore initializer data for later assembly — 2026-10-12

A counterexample to U's initializer rule introduced an assembler reference
after data had already become `available_externally`. The opaque-assembly
early return left its allocation retired. The actual native object then
failed to link: both the instruction and its caller referenced the missing
`object` symbol. This is a compiler storage regression, not a verifier refusal.
[Key data](late-asm-witnesses-20261012.csv).

The generic C++ rule now marks the entire initializer dependency graph live
when assembly has no complete compiler operand representation. It restores
each original linkage and source debug declaration, including declaration-only
dependencies. Removing that assembly permits retirement again. Empty barriers
and existing decoded KOperations retain their previous behavior. The rule
does not infer a pointer type, lifetime, field permission or non-null state.
Annotations: **0 added / 1 total**.

The isolated baseline fails at host check 145. The corrected sixteen source
cases pass **194 checks**, including later inline assembly, later module
assembly, declaration-only dependencies, repeated restoration and retirement.
Eighteen GS-store and eight initializer controls also pass. A separate native
object test emits the same literal assembler reference in both variants:
the baseline cannot link; the correction links and a real native Linux KVM
execution observes the expected private word **31**. Emitting those two test
artifacts adds two checks, for 196 in that diagnostic invocation.

Fresh GS execution matches **1,024/1,024** records against separate native
Linux across four CPUs, with five unchanged input words. Its BPF ELF is
byte-identical to the preceding control. This is a compatibility comparison
of an existing read path; it does not execute a rejected original or prove a
CPU writer's lifetime. The paired real nofault-copy objects and all five
source tables remain byte-identical. Both KVM loads stop before the original
body at five instructions on its unsized argument. **Zero new admissions**;
the correction's containing WK check remains pending.

WK has independently completed checks containing the preceding
[initializer repair](../../archive/history/wk-runs/wk-hubs-20261012T030809365904Z.md)
and [bounded writer accounting](../../archive/history/wk-runs/wk-hubs-20261012T032151202889Z.md).
Each covers twelve required real units: ten emit, four own bodies admit and
four recorded closures complete. The same six hubs gain 0/0/0. The initializer
check removes nofault-copy's `init_top_pgt` binding stop and exposes the argument
contract; the bounded-writer check leaves the board unchanged. These are scoped
measurements, not full-image gains. Zone's allocation/index and the ring's
nullable descriptor remain open.

LLVM 18.1.3; unchanged fixture-free L1 kernel `35c68d729ed4`, image
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Native executions use canonical image `b068d04e3e74` separately. All four
compiler products sharing this header were rebuilt together from the preceding
U snapshot plus the correction; concurrent P/V source is excluded. No canonical
IR, BTF or image was copied and no whole-image run was launched by U.

Raw `results/u-late-asm-witnesses-20261012/` retains compressed build/guest/load
logs and `source-and-products.tar.gz`. The first native baseline accidentally
included the live header because quoted includes search the test's directory
before `-I`; copying the same test into each isolated tree repairs that recipe.
A subsequent native build began before that setup completed and failed because
its output directory had moved. Both preparation failures are retained. The
initial native fixture lacked its LLVM debug-version flag; the final fixture
sets it, emits without that warning, and repeats the native execution.
