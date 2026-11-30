# Source checks of nullable pointer joins

The C++ compiler now recognizes an original NULL check on a pointer PHI or
selection containing a literal NULL alternative. The previous origin walk
rejected the join before examining that check. NULL is now an eligible
alternative inside a pointer join, with non-null still established only at
its exact use. An unchecked join, a check on a different value, integer or
poison alternatives and NULL-based arithmetic remain unproved. Literal NULL
alone never supplies a non-null fact. [Key data](null-joins-20261012.csv).

The [argument proof](../../../tools/componentizer/idioms/image_nonnull_arguments.h)
and [field table](../../../tools/componentizer/idioms/effect_field_writes.cpp)
use this rule. The field controls exposed a second refusal: their separate
pointer-origin classification still treated a NULL arm as an unknown value.
Its repaired classification retains the source pointer alternative, then
requires the shared use-site proof before recording a nonzero address.
Literal NULL stores retain their separate accounting. Neither change grants
a pointee, trust, memory extent, modeled lifetime or writer authority; actual
calls/stores still satisfy the generic L1 checks. Fields stay effectively
nullable until every-writer and construction, linked/deleted and publication
obligations are met. Product annotations added **0**, U total **1**; new
KOperation descriptors **0**.

The old compiler fails the first new argument and field controls. On identical
field input it records one checked writer and one maybe-NULL writer; the new
compiler records two checked writer values, still with effective_nullable=1.
Final host controls pass: **99 argument**, **44 field**, **25 constructor
return**, **56 global-cell / 9 integrated caller**, and **13 argument-emitter**.
Source instructions remain unchanged, field output is deterministic and new
NULL callers invalidate inferred contracts. The initial field-origin refusal
and its correction are retained as separate logs.

The [representative C source](../../../tests/typed-kernel-memory/null_join_source.c)
joins NULL and private storage, checks that exact joined value, stores and
reloads it through a volatile private stack slot and calls a global reader.
The NULL path leaves and observes the slot as NULL. Ordinary frontend output plus `mem2reg` retains the actual
pointer PHI and NULL branch. On the identical source IR, old/new argument
facts are **0/1**. Preparation emits one checked global `arg:nonnull` tag
and preserves the fixture-only untrusted role. Real four-vCPU KVM with
fixture-free L1 image `537ff7025036` admits at **66 processed instructions /
4 states**, with unchanged limits. **2,048** full calculation verdicts and
both input words match a separately booted native Linux image `b068d04e3e74`:
**1,046** checked reads and pointer store/reload observations, and **1,002**
actual NULL skips. The fixture field tool emits no native-field rows for its
private stack slot; this establishes no native writer identity. This is private-storage
execution, without a kernel field writer, hub replacement, boot or BusyBox
execution. [Orchestration](null-joins-20261012.py).

One read-only whole-source analysis changes candidates from **1,192 to
1,206 / 29,820**, in **12** fixed-point rounds, with **14 gained formals and
zero losses**. The preceding pushed analysis supplies the baseline table;
canonical IR is reused in place. One new formal is on the recorded BusyBox
trace: `prep_new_page` argument0, **463** events. Its old WK own body already
admits, so this fact is not a new admission. Of the fourteen affected
functions, WK `115821Z` records one admitted, one rejected, three uncompiled
and nine unchecked at actual missing callees. The CSV preserves every named
failure. No whole-image compilation/admission batch ran. Original admission
gains **0**; the next containing WK measurement remains pending.

Priority review still finds zone/ring rejected for their nullable formal or
descriptor. The original-layout CPU area is already bound by the existing
rules. Stock `this_cpu_ptr` returns a non-null read-only selection;
`per_cpu_ptr` can return NULL for an invalid CPU index and retains that
contract. Neither contract makes a stored allocation non-null or grants a
write. Zone allocation/index and ring construction/publication remain open.
The latest [containing CPU-arithmetic check](../../history/wk-runs/wk-hubs-20261012T184516438600Z.md)
checks thirteen real units on `9534c876d19e`, with five own-body admissions,
four recorded closures, selected-hub **0/0/0** and zero diagnostic changes.
It does not accept this new join rule or measure the arithmetic regression's
affected original.

Scoped source review of eight BusyBox loop/complexity failures confirms the
remaining barriers: sequence-counter retries in time readers and mount/timer
lookup, a CAS retry in `set_dumpable`, tree traversal, and a sentinel-table
walk in `lookup_constant`. An arbitrary retry cap would change those source
bodies. No cap, continuation implementation or native-set addition is claimed.
WK owns the next ranking after the declared native set is measured.

Raw: `results/u-null-joins-20261012/`, compressed commands, return codes,
source tables, source/BTF control inputs, exact fixture IR/object, image
identities, native/candidate serial and verifier logs, and named WK/trace
joins. `read-only-fixture.tar.gz` retains the earlier 53-instruction control.
`host-controls.tar.gz`, `compiler-sources.tar.gz` and
`busybox-loop-source-review.tar.gz` retain small scoped inputs. The compiler
snapshot starts at `745140574`, with the changed C++ files/tests overlaid.
Canonical IR SHA-256 is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
No canonical IR, BTF or image is copied. The full image and object hashes
are in the CSV.
