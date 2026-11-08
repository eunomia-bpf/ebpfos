# Signal and child-wait layout migration

The two-function component now changes its owned enclosing record from 5952
to 6016 bytes and back. Separate native and compiled four-vCPU KVM guests each
complete 152 requests, 456 original Linux calls, 24 copies, eight cancellations,
eight switches, eight publication rollbacks and 133 expected refusals with
zero failures. Thirty-five comparisons pass. A fresh code-only regression
also passes in two separate guests with unchanged histories and executable
sections.

This completes the private layout step for `recalc_sigpending_tsk` and
`pid_child_should_wake`. The original task/signal/PID/wait types and original
function bodies remain unchanged; the owned enclosing record gains a reserved
word and moves its retained state by 64 bytes. Current-checker private coverage
stays eight originals, historical coverage 24, with sixteen older originals
awaiting recheck. Live Linux routes replaced remain zero. BusyBox still uses
native Linux routes while these component entries execute under its workload.
No WK admission gain or percentage toward live BusyBox routing is claimed.

## Layout, references and compiler work

The existing C++ generator reads BTF emitted for both actual enclosing layouts.
It matches 326 pointer leaves, 619 scalar leaves (including 113 bitfields),
29 numeric storage leaves covering 148 bytes, eighteen empty records and two
empty flexible tails. Two unsupported pointer-containing union views have
thirty leaves constrained to zero. No flexible payload or empty-record address
is granted capacity. The plan has 316 ordinary reference domains; every
retained reference cell moves by 64 bytes. The ten pointer leaves in the empty
union views are covered by their zero checks.

The preceding generator could not move this component's live references:
`wait.child_wait.private` is an ordinary `void *`, and `task.parent` points to
an owned task through an RCU-qualified field. Both had empty target domains.
The new `--owned-references` policy uses the already declared closed, owned,
stable root graph. An ordinary void reference may equal an actual addressable
owned subobject; it is rebuilt as the corresponding destination address. The
largest such domain has 1105 candidates. For an RCU reference, object matching
uses the contained object's type while the actual C field and generated store
retain their RCU qualification. Other address spaces and nested pointer tags
remain distinct. The actual emitted migration-manager BTF retains both task
parent fields' RCU tags in both descriptions.

Every value must equal a retained permitted subobject before copying begins.
No pointer bits become an integer address or an unchecked byte offset. Const
restrictions remain: an ordinary mutable void reference cannot select a const
subobject; a const void reference can. Function addresses, external roots and
unsupported user/per-CPU domains refuse before stores. This is an owned-graph
migration contract, with all users quiesced and all aliases accounted for; it
is not a general Linux RCU grace-period or lifetime-transfer proof.

The first attempt enabled these new domains unconditionally and broke an
existing host control that deliberately required RCU references to be NULL.
The explicit policy preserves that default behavior. Under the actual final
tool, previous load-average, VMA and dentry migrations remain byte-identical
in their default mode. Host controls demonstrate twelve small round-trip copies,
42 pre-store refusals and six refusals with the previous tool. Another large
graph completes sixteen copies and eight late-field refusals: a bad final
pointer after hundreds of mutable scalars leaves the whole target untouched.

## Actual stack rejection and repair

Attempt 02 completes the native guest with zero failures. The compiled runtime
is rejected before any component request: four call frames need 704 stack
bytes. The verifier reports 362522 processed instructions under the unchanged
million-instruction limit. The large whole-graph preflight alone uses a
488/496-byte frame; adding the runtime's callers exceeds the stack limit.

For graphs over 512 leaves, the generator now shares bounded sixteen-leaf
functions between validation and copying. The generated top-level migration
first calls every function in validation mode and checks every result. Only
after all succeed does it call them in copying mode. Source and target stay
stable under the caller's quiescence/ownership contract. This reduces stack
liveness without duplicating an entire second function inventory. The threshold
selects code organization; it neither truncates a graph nor changes a verifier
budget. Every leaf and every candidate remains present. The complete final
BTF plan equals the stack-rejected plan.

The final complete compiled runtime and generated migration admit at 342980
processed instructions. Both original functions are independently checked in
each component: 959/971 processed instructions, 498/505 instruction slots and
fourteen function records. No verifier semantics or budget changes, native
import, KOperation or kernel patch are introduced. Product transformations stay
in C++; the runtime and generated migration stay C compiled through the
project's own pipeline.

## Epoch, failure and state checks

Both layouts have separate preallocated maps. One layout is active at an
epoch; inactive copied storage cannot execute. All nine component loads reuse
the appropriate owned map and the common hold map. Publication checks symbol,
callable prototype and the actual owned layout/type versions. The migration
plan's old/new versions equal the publication contracts. Ordinary calls to the
original subprograms remain direct calls without a switching lookup.

Eight calls pause after the first pending-signal predicate has updated live
state. Admission closes; the compiled C runtime refuses migration, drain and
release while the call remains held. After its actual return, migration starts
from the completed state. Each trial copies and cancels an inactive candidate,
reopens the old entry and performs more source work, then drains again. Failed
publication after the first of two entry registrations reverses that change,
keeps admission closed and retains the latest source state. A fresh copy and
retry publish the complete code/layout epoch. Final removal reverses both
entry bindings. These two source functions register no effects themselves;
this is the existing entry ledger, not discovery of Linux timer/work producers.

Each trial separately poisons a typed PID reference, the void child-wait
reference and the RCU task-parent reference with an address outside the owned
root. All 24 copies refuse before stores; abort leaves both records unchanged.
Four reverse migrations with a nonzero reserved word also refuse before stores.
The histories retain 88 complete-record unchanged checks and all 166 ownership
and migration observations per guest.

The independent model reconstructs every normalized active byte, including
partial progress, source flags, pointer aliases, unused zero storage and
neighboring bits. Both old and new complete records agree after successful
copies, with corresponding owned selectors rather than old addresses. Thirty-two
patterns and all five PID selector kinds exercise blocked masks, local/shared
signals, job control and parent-scoped waits. Seventy-two observations retain
sticky pending flags when a later predicate must not clear them. Cancellation
and rollback preserve completed work rather than restore a pre-call snapshot.
The source fixture and observer agree on all 32 size/offset facts, checked
against emitted component BTF.

The code-only regression completes 144 requests, 432 original calls, eight
switches and eight rollbacks per guest. Both fresh histories equal the preceding
signal-group histories, including all complete states. Both component executable
objects and the 4990-instruction runtime remain identical. No additional KVM
execution of the preceding default migrations is claimed by their host comparison.

## Measurements and scope

The final pair is `results/rt-signal-layout-20261014-03/`, and the regression is
`results/rt-signal-layout-regression-20261014-01/`. Both use Linux 7.1.8,
LLVM 18.1.3 and the published L1 generic typed-store/global-contract checker.
Image SHA-256 is
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
Actual ordered compiler suites, libbpf identity, objects, tools and logs remain
compressed. Native source executes separately; compiled component execution
uses no native fallback.

BusyBox performs 128 acknowledged tmpfs mount/write/copy/compare/size/unmount
rounds. Eight held, eight reopened old-layout and eight post-publication requests
bring the total to 152. Native-kernel tracing observes `pid_child_should_wake`
772 times in the native guest and 1190 in the compiled guest. These are native
workload/transport events and establish no compiled Linux-route count.

| Median transport interval | Native guest | Compiled guest |
| --- | ---: | ---: |
| Publication | 2.750 us | 34.960 us |
| Final successful copy | 13.635 us | 85.195 us |
| Final drain/copy/failure/retry epoch | 2419.896 us | 2362.201 us |
| Entire closed trial | 13456.702 us | 9635.435 us |
| Preparation | 39.670 ms | 18.834 ms |
| Ordinary three-call request | 1.410 us | 26.165 us |

The final epoch includes two copies and the failed publication/retry. The whole
closed trial additionally includes cancellation and three reference refusals.
All intervals include test transport and scheduling. Ordinary compiled requests
range from 1.710 to 827.456 us, while native requests range from 0.751 to
91.112 us. These variable samples establish neither isolated switching overhead
nor a speedup; the direct-call structure is a separate observation. Per-sample
timings remain in CSV.

## Evidence and reproduction

The 56 adjacent `signal-layout-*.csv` files retain complete cases, state and
migration histories, reference domains, contracts, controls, verifier counts,
timings, all attempts and regression evidence. Every file is below 1 MB;
maximum size is 616692 bytes. Raw roots:

- `results/rt-signal-layout-probe-20261014-01/`: retained header/schema and old
  generator inventory with empty void/RCU domains; later selected-manager BTF
  inspection. Host diagnostics only.
- `results/rt-signal-layout-20261014-01/`: initial host default-policy control
  refusal. No guest.
- `results/rt-signal-layout-20261014-02/`: passing native guest and real compiled
  stack rejection, with no compiled component requests. The executed control
  header adds the three reference controls after the initial flat snapshot;
  its actual source snapshot is retained separately.
- `results/rt-signal-layout-20261014-03/`: final two KVM guests, 35-check extract,
  exact plan comparison and preceding default-output controls. The final large
  host control was added after the initial flat snapshot and retains a separate
  tested source snapshot and command/output.
- `results/rt-signal-layout-regression-20261014-01/`: fresh separate code-only
  guests with preceding histories and executable sections unchanged.

Work archives retain actual executed binaries. The contemporaneous transitive
C++ source archive and flat snapshots are retained; they do not supersede the
actual binaries when shared sources change. Expanded failed/probe work is
retired only after this analysis and extracts are pushed and archives checked
byte-for-byte. Canonical IR, BTF and images are read in place; selected inputs
come from the preceding retained signal selection. No whole-image batch runs.

```sh
python3 archive/experiments/rt-component-runtime/run_signal.py --layout \
  --out results/NEW-SIGNAL-LAYOUT
python3 archive/experiments/rt-component-runtime/run_signal.py \
  --out results/NEW-SIGNAL-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_signal_layout.py \
  --run results/NEW-SIGNAL-LAYOUT --regression results/NEW-SIGNAL-REGRESSION
```

The extractor compares the retained rejected plan and default-output controls
in the cited roots as well. Full Linux routing, complete users/producers/aliases,
source effect inventory, lock transfer and general physical retirement remain
open. These finite tests establish the private epoch behavior described here.
