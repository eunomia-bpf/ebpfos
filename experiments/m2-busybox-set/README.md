# BusyBox closure-complete measurement

[STATUS.md](STATUS.md) reports the share of configured-image functions whose
entire callee closure compiles, links and passes the stock verifier together,
with no external native implementation. Admissions retain their actual caller
and fixture scope; independent leaf admissions never establish another caller.
Native Linux runs separately as the differential oracle. The prior running,
substitution and D_L measurements are [history](../../docs/history/m2-busybox-native-route-measurements.md).

## Inputs and reports

[canonical.json](canonical.json) pins the minimal matching image, original
linked IR, source BTF, config and lossless four-vCPU BusyBox trace under
`/workspaces/canonical/20261006-2d3e88d9f/`. Large inputs stay there.
The denominator includes every defined ELF function symbol, not only traced
roots. Unavailable bodies and unresolved indirect targets prevent completeness.

- [IDIOMS.md](IDIOMS.md): closure-wide idioms, first structural barriers,
  leaf-first dependencies, small deficits and conditional design coverage.
- [MILESTONE.md](MILESTONE.md): pipes, file operations, tty/console and eventfd;
  construction and callback envelopes remain explicitly incomplete.
- [PARTITION.md](PARTITION.md): source grouping, measured cross-group calls,
  nominal BTF field readers/writers, address references and containing-layout users.
- [Switching design](../../docs/idioms/component-switching.md): quiescence,
  migration, rebinding and rollback obligations; no KVM switching proof yet.
- [POINTER-OBSERVATIONS.md](POINTER-OBSERVATIONS.md): explicit address
  comparisons and integer encoding flows that migration contracts must account
  for; partial semantic obligations, no live-holder or relocation proof.
- [INLINE-ROOTS.md](INLINE-ROOTS.md): two admitted inlined tree algorithms
  outside the headline, fresh exact-object KVM admissions and source replay
  limits; inlined owners must be included in switching drain sets.
- [INLINE-OWNERS.md](INLINE-OWNERS.md): original-IR source scopes and known
  containing functions, with nested attribution and missing-location counts;
  a partial switching obligation set, not runtime call frequency or quiescence.
- [WAIT-CONTINUATIONS.md](WAIT-CONTINUATIONS.md): selected scheduling calls,
  local SSA liveness and separate alloca observations in the candidate
  envelopes; no restart lowering, memory-liveness or drain certificate.
- [RANGE-DYNPTR.md](RANGE-DYNPTR.md): original range writers and private LOCAL
  descriptor transitions joined against fresh canonical KVM admission; adjusted
  returned-view dereference remains rejected.
- [SHIFT-REJECTION.md](SHIFT-REJECTION.md): three-body failed clearing/shift
  fixture, two rejected objects and corrected first compiler-stage attribution;
  zero admission or differential-pair credit.

- [COUPLED-SHIFTS.md](COUPLED-SHIFTS.md): three original shift/complement bodies
  joined with fresh stock admission, independent numeric state review and
  retained failed object variants; no complete subsystem credited.

- [WAIT-HANDOVER.md](WAIT-HANDOVER.md): wait/wakeup source closures and
  conditional readiness/ownership formulas; coalescing notifications remain
  separate from operation progress, with no admitted wait or switch credited.

- [DYNPTR-ACCESS.md](DYNPTR-ACCESS.md): repeated original descriptor closure
  with 448 adjusted-byte accesses, fresh canonical admission and retained
  coarse-range rejection; no new function or subsystem counted.

## Tools

C++ LLVM/libbpf analyses in `tools/componentizer/idioms/` inspect original IR
and BTF without producing replacement code. `field_census.cpp` follows unique
argument/global roots, exact pointer-typed field loads and direct pointer
returns with matching source declarations. PHI/select merges preserve a
nominal layout only when every input resolves to the same BTF declaration
with zero offset; cyclic, conflicting or unknown input flow remains unknown. Its nominal target layout is not pointer trust, bounds, lifetime, authority or a complete layout-user
inventory. Unions, bitfields, dynamic offsets, integer-to-pointer conversions,
conflicting/cyclic/interior-pointer merges, erased/indirect call results,
unresolved address references and assembly remain outside the mapped subset.
Schema3 records GEP results, non-intrinsic call pointer arguments,
returned/stored pointers and pointer-to-integer inputs. Nominal roots remain
update obligations even at negative/out-of-range offsets, without bounds or
a containing-object inference. Address-only functions expand the potential
layout update set; they grant no read/write authority. Stack layouts,
escaped-reference residence and sizeof-only constants remain untracked.
Schema4 also inventories declared by-value struct/union containment through
typedefs and arrays (including flexible elements). The report expands a
potential changed-type epoch to known users of every containing layout,
including functions accessing unrelated sibling members. Pointer members are
not containment edges. This remains a partial nominal user set, with no
live-object enumeration, exact edit-impact analysis or migration proof.

Python scripts orchestrate and report:

- `inline-owners.py` invokes a read-only C++ LLVM pass and joins the structured
  inline-owner inventory with recorded compilation-unit groups. Equal static
  display names remain separate; missing metadata never excludes owners.
  `queue_state_review.py` checks recorded private constructor fixture reports;
  both constructors share the same 1,024 paired cases, excluded from the
  admitted headline by the current source-body join.

- `replay-inline-closure.py` replays archived C++/LLVM source selection and
  optimization on private snapshots and reports original/rebuilt differences.
  The read-only `compare_load_sections.cpp` keeps executable/data sections,
  relocations, symbols and BTF as required inputs. It ignores only nonallocated
  ordinary debug sections; no object is rewritten or certified equivalent.
  `tree_state_review.py` checks recorded fixture relations and preservation
  observations, not traversal, shared lifetime or admission. These diagnostics
  are excluded from `closure-outcomes.json`.

- `switch_model.py` and `switch_events.py` are finite host test models, never
  the component runtime. The event model enumerates arrivals during migration
  and partial rebinding, failure in either direction, wait progress and queued
  callback identities. Its counterexample controls distinguish state/binding
  rollback from erasing external events. No KVM switching proof follows.
- `check-switching-lemmas.py` checks conditional transition preservation over
  arbitrary integer identities, arrays and finite sequences, with missing-
  premise counterexamples. The [written induction](../../docs/idioms/switching-preservation.md)
  does not prove runtime implementation, complete drain, visibility or progress;
  it adds no KVM execution or source admission.
- `switch_references.py` is a finite host model of relocated object graphs,
  interior selectors, cycles, aliases, per-CPU instances and arriving roots.
  It assumes complete reference discovery and quiescence. Counterexamples
  distinguish graph preservation from preserving observable pointer equality;
  no product pointer representation or KVM switching proof follows.
- `idiom-census.py` runs the read-only census or reuses the recorded census;
  it joins `closure-outcomes.json` and preserves historical failures as history.
- `milestone.py` measures source entry/callback envelopes and joins admissions.
- `partition-check.py` analyzes the recorded trace and the C++ structure/field
  censuses; it reports unknowns rather than inferring exclusive ownership.
- `pointer-observations.py` runs the read-only C++ LLVM observation pass on
  pinned original IR and joins the recorded milestone dependency envelopes.
  It records comparisons and syntactic integer address data flow; memory,
  callee-return and opaque-assembly gaps remain explicit. It changes no code
  and adds no admission, layout-user authority or switching credit.
- `check-migration-lemmas.py` is an optional symbolic test of byte/frame
  induction steps, supported integer-width pairs and reverse representability.
  It emits test SMT-LIB and reports, with explicit missing-premise controls.
  The emitter correspondence is manual; it admits no code and is never on
  the product path. See the [argument](../../docs/idioms/migration-values.md).
- `closure_evidence.py` joins original/final graphs, actual verified-program
  bodies and paired four-vCPU guest logs. It excludes absent bodies and native
  dependencies; repeated controls are not additional source functions.
  Explicit tested roots must reach every selected source body; shared callees
  are checked in the same program and counted once. Fresh saved raw-BTF inputs
  must match the published pin, even when an ELF identity is also present.
  When a replaced source ELF blocks that join, `--source-btf-recheck DIR`
  replays the archived C++ extractor against saved matching IR/raw BTF. It
  requires byte-identical selected bitcode, graph and fixture declarations;
  it does not validate or re-pin the rest of that ELF. The Python helper
  only invokes LLVM/C++ and compares recorded artifacts.
- `run-source-closure.py` runs a C test fixture against an explicitly selected
  original-source closure, using the retained C++ extractor, MC lifter, ABI
  metadata pass and LLVM tools. Source global definitions are retained by
  explicit LLVM extraction; no storage/service is supplied by a native callee.
  Its current C loader has two test slots, with optional full forty-word states.
  [Pipe limit pilot](PIPE-LIMITS.md) exercises the two smallest pipe entry graphs.
- `collect-write-evidence.py` replays original LLVM extraction, C++ data
  selection and write/BTF declarations. For assembly-bearing selections,
  `--replay-lifting` rebuilds and runs the producer's recorded C++ section and
  instruction passes before write analysis. It checks that their outputs feed
  that analysis; sending unlifted source directly to it caused an actual LLVM
  refusal in the VMA protection replay. Recorded pass/header hashes are checked;
  local headers absent from the old producer report are retained with current
  hashes and explicitly have no historical comparison. `--source-only-replay`
  compares source bitcode, write records and fixture types, without claiming
  equality for deleted intermediate IR. `--tested-function` names the actual
  called source export; its helpers remain same-program closure members.
- `load-closure.py` replays an exact recorded object on the canonical guest;
  it can also copy a completed object directly before the producer's reports
  are archived.
  Admission alone is not execution: this CONFIG_NET=n image lacks syscall
  test-run support, so paired execution uses separately identified test images.

- `wait_effects.py` runs the read-only C++ wait-operand census.
  [WAIT-EFFECTS.md](WAIT-EFFECTS.md) records nominal head/entry pairs and CFG
  cleanup paths; no inverse-effect, runtime registration or restart proof follows.

- `wait_callers.py` runs the optional read-only C++ caller-liveness census
  on pipe/file-operation entries and switching-related roots.
  [WAIT-CALLERS.md](WAIT-CALLERS.md) retains helper paths and caller-local SSA
  state; unknown targets, source-memory state and restart semantics stay open.

- `switching_closures.py` reports twenty original source-operation direct
  envelopes relevant to switching duties from saved structured LLVM census
  output. [SWITCHING-CLOSURES.md](SWITCHING-CLOSURES.md) retains open targets,
  scoped leaf memberships, closure-wide idiom candidates and direct witnesses;
  it supplies no runtime API, caller admission or switching proof.

Raw outputs are untracked under `results/<run>/`; completed own runs are
compressed after checking every payload. Existing archives can be rejoined
without restoring removed generators. See [AGENTS.md](../../AGENTS.md) for
repository rules and [design.md](../../docs/design.md) for the end state.

[Private bitfield update measurement](BITFIELD-UPDATES.md) records exact-object canonical admission and the byte/alias/pointer review in `bitfield_state_review.py`. It adds one named source closure; an inlined constructor stays diagnostic under the unchanged source/body join.

[Private bitmap writer measurement](BITMAP-WRITES.md) joins three original source leaves in one program. `bitmap_state_review.py` reviews all snapshots, aliases and guards; shared locking, arbitrary sizes and switching remain unproved.
