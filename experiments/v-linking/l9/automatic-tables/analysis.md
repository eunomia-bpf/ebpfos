# Automatic initialized-table holders

Question: can the existing compiler derive the storage holder and callback
bindings, then publish methods with no patchable native entry through the
shared source-image transaction?

Setup: real KVM runs Linux 7.1.8 from `da9bb376` plus the uncommitted synchronous
mapping backend. Clang/LLVM 18.1.3 builds a module whose original callbacks have
no instrumented entry. Its open path directly assigns a table inside nested
record arrays and uses no operations-owner API. The source version uses the
same table shape. A linked host executable built from that source supplies
final entry/debug properties to the existing component reader. Runtime map
layout and callback prototypes are resolved against the actual module BTF.
This is a focused source fixture, not a whole-kernel image correspondence proof.
Distinct prepared pahole v1.31 binaries, compiler flags and inputs are recorded
in `config.json`.

The source-type walker moved from the binding-points command into shared
`btf/source_bindings.h`. The table reader uses that same implementation to
connect initialized callback byte locations to source field paths, including
arrays, union alternatives, packed records, aliases and bare callback variables.
It does not infer C field names from LLVM aggregate indices. Existing optional
copy eligibility remains separate: an observed table address is preserved by
the per-view mapping, so copy barriers do not suppress its method compilation.

Component discovery now places unpatchable callbacks and their transitive
private members in their initialized table's holder component. Direct callers
retain their own private copies. A table field belongs to that storage holder,
rather than being assigned again to every caller sharing the callback. The
holder has callable entry programs and an explicitly empty native text-target
list. A shared-member update can select the storage holder and all caller
components through the existing member lists.

The catalog used in the execution guest is the component reader's complete
output. No method names, field paths or component groups are supplied by a
hand-written binding catalog. The existing source extractor, load driver and
packager compile it; the existing image owner loads and publishes it. Guest
program information identifies the selected callbacks as verified eBPF.

| Control | Result |
|---|---|
| Nested, root-array, union, packed, alias and bare-callback source paths | Pass |
| Plain data-pointer function addresses do not acquire callback bindings | Pass |
| Existing optional copy-eligibility controls | Pass |
| Caller components keep private callbacks without acquiring their table fields | Pass |
| Storage holder owns callable methods with no native text targets | Pass |
| Automatic catalog compiles and executes as verified eBPF | Pass |
| Native callbacks have no patchable entry | Pass |
| Selected execution preserves the original nested table address | Pass |
| Detach restores the original behavior | Pass |
| Missing or conflicting fields publish nothing and run no workload | Pass |
| Guest private-holder discovery | Pass |
| Guest BTF/source binding-shape regression | Pass |
| Final module release | Pass |

Raw execution is under `results/autobind-l9/final-automatic-holder-kvm/`.
Focused units are in `typed-storage-holder-unit.log` and
`automatic-storage-holder-unit.log`. Guest discovery
regressions are in `final-private-holder-discovery-kvm/` and
`shared-source-shapes-kvm/`. The earlier stale-reader unit failure and failed
static link remain diagnostics; corrected reader builds and controls pass.
No source instrumentation, padding or reserved entry was added.

Limits: this handles initialized callback storage. Dynamic callback stores,
object-specific choices and complete publication for every holder still need
work. The mutable-table control proves discovery, not a working replacement of
its unpatchable writable slots. The pending mapping backend still fails deferred
origin inheritance in the real-path acceptance workload and remains uncommitted.
This result establishes neither the full ext4/socket/scheduler/workqueue
requirement nor a whole-kernel instruction proof. No coverage or performance
measurement was run.

Conclusion: initialized table holders and their methods are now derived by the
shared compiler and can reach verified execution through the existing per-view
image transaction without owner handoff or independent text entries. L9 remains
open for dynamic bindings, broader holder publication and deferred inheritance;
L5 follows it.
