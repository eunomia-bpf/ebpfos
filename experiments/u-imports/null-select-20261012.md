# Conditional source NULL checks

The shared C++ nullability analysis now follows Boolean selections in source
branch conditions. For each possible selected arm that can reach the observed
branch edge, the selector or that arm must imply a NULL comparison on the
exact pointer value. Unchecked alternatives, opposite edges, unrelated
pointers and different reloads refuse. No source instruction or check is
inserted. Arguments, stored values and normal-return address candidates use
the same rule; actual L1 calls and stores still check pointee type, address
space, modeled lifetime and writer authority. [Key data](null-select-20261012.csv).

The old compiler misses the first new argument control. On the identical
field control it records one checked writer and one maybe-NULL writer; the
new compiler records two checked writer values. The effective field remains
nullable in both versions: construction, linked/deleted states, every writer
and publication are separate obligations. Final host checks pass: **90
argument**, **40 field**, **25 constructor-return**, **56 global-cell / 9
integrated caller**, and **13 argument-emitter** controls. Source instructions
remain unchanged and adding a NULL caller still invalidates its contract.
The initial field test also retained an old expectation that every hand-written
SSA case was negative; the four new conditional cases now have explicit
positive/negative expectations. No product rule was relaxed for that harness
failure. A first compatibility build used a nonexistent test filename; the
corrected build and all its controls pass.

The representative C source returns either NULL or private storage, then
conditionally tests that exact pointer before calling a global reader. Its
first diagnostic compiled the condition to an AND, already handled by the
old rule; those 2,048 matches are retained but do not validate the new case.
The final fixture disables Clang's optimization-only `noundef` analysis and
uses ordinary `mem2reg,simplifycfg`. This produces an actual Boolean selection,
without a hand-written IR transformation. On that exact source IR the old
reader finds **0** argument facts and the new reader **1**. Preparation emits
one checked global `arg:nonnull` tag while retaining the existing untrusted
role; the conditional helper's nullable formal stays unproved.

Four-vCPU real KVM on fixture-free L1 image `537ff7025036` admits that final
object at **99 processed instructions / 9 states**, with the unchanged
1,000,000-instruction limit. **2,048** source verdicts and both input words
match separately booted native Linux `b068d04e3e74`. The source checks its
full 64-bit read calculation against the input: **513** guarded reads and
**1,535** source skips, including actual NULL and disabled-selector paths.
This tests private storage and the checked global contract, not either hub,
a kernel field writer, boot or a BusyBox execution. One untrusted argument
role is fixture-only. Product annotations added **0**, U total **1**; new
KOperation descriptors **0**. [Orchestration](null-select-20261012.py).

A read-only whole-source analysis, using the canonical IR in place, changes
argument candidates from **1,178 to 1,192 / 29,820**, in **12** fixed-point
rounds. It adds **14 formals in 13 functions**, loses none, and adds **0** on
the recorded BusyBox trace. These are source candidates, not admissions.
WK's saved `115821Z` rows show eleven of those functions unchecked at real
missing callees, one uncompiled, and one rejected for nullable memory access;
the CSV retains each named failure. No full compilation/admission batch ran.
Original admission gains remain **0**, with the next containing WK measurement
pending. Zone CPU allocation, variable indices, physical caller closure and
ring construction/publication remain open; no field read is promoted.

BusyBox priority review joined WK's saved rows to actual trace events and
found **15** loop/complexity failures. The highest-event functions are retry
loops, without a justified small termination bound. Scoped source extraction
examined `name_to_int` and three per-CPU search helpers only. A proposed
ten-digit bound for `name_to_int` is invalid: its signed length decrement has
defined source wrapping; an initial `INT_MIN` bypasses the positive-length
leading-zero check and becomes `INT_MAX` after the first iteration. Zero
digits do not increase the accumulator, allowing 2^31 iterations for a
sufficiently large source buffer. The metadata searches reload mutable
limits and lack the alias/range proof needed for a small bound. No loop cap,
global range contract, native-set addition or execution claim follows from
this source review. The native-set admission ranking remains WK's work.

Raw: `results/u-null-select-20261012/`, compressed commands, return codes,
source tables, named WK/trace joins, identities, serial/verifier logs and
guest outputs. `initial-and-fixture.tar.gz` preserves the superseded shape;
`host-controls.tar.gz` and `compiler-sources.tar.gz` retain the small control
inputs. The tool snapshot starts at `44923562b245`, with the changed header
and tests overlaid; the baseline reader is the preceding shared-source tool.
Canonical IR SHA-256 is `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Full image/object identities are in the CSV. No canonical IR, BTF or image
was copied.

The completed [exact `15a39fb5e43f` WK check](../../archive/history/wk-runs/wk-hubs-20261012T175109602189Z.md)
supersedes its earlier incomplete readback: thirteen real units emit, five
own bodies admit, four recorded closures complete, and the fixed selected-hub
delta is **0/0/0**, with zero diagnostic changes on `9534c876d19e`.
That checks the preceding shared-source rule, with no isolated attribution;
it does not accept this conditional extension. Zone/ring nullable rejections
persist in the [later board](../../archive/history/wk-runs/wk-hubs-20261012T182713507307Z.md).
