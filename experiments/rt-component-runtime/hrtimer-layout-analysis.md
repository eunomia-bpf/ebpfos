# Timer state migration and rollback

The existing timer-selection component now changes its owned record from
1,664 to 1,728 bytes. An unsigned reserved field precedes the retained state;
64-byte alignment moves that state by 64 bytes. Original Linux
`hrtimer_cpu_base` (640 bytes), `hrtimer` (80 bytes), their three complete
function bodies and their callable prototypes stay unchanged. The selection
and BusyBox reach remain those in [the preceding measurement](hrtimer-group-analysis.md):
two executed originals plus one untraced helper, thirteen private BusyBox
originals in total, zero live Linux routes replaced. Open-boundary caller
admission remains WK's measurement; this step adds no admission credit.

## Compiler and runtime

The C++ BTF generator describes 85 pointer leaves, 179 scalar leaves including
16 const leaves, and two numeric union regions totaling eight bytes. Every
non-NULL pointer must select a compatible contained subobject present in both
layouts. CPU/base cycles, cached tree roots, timer/base links and selected
next timers are rebound to actual new subobjects. External and non-NULL
function addresses refuse before any target write. No pointer representation
is copied as an integer by the migration.

Const index/clock-ID fields must already match in the separately initialized
destination. Generated code checks them before stores and never overwrites
them or clears their enclosing object. Mutable fields are copied and pointer
cells explicitly initialized before typed rebasing. Destination padding stays
in place in this case; these allocations begin with zero padding. The policy
cannot construct arbitrary new immutable values. A pointer-free anonymous
numeric union beside a pointer is copied through a complete, addressable
union alternative; that alternative does not become a pointer-to-union target.
Pointer-containing unions and const pointer cells remain unsupported.

Large graphs validate first in a separate subprogram, then copy at most
sixteen leaves per straight-line subprogram. This limits simultaneous live
values; it imposes no limit on source work or graph traversal. The public
migrator checks its own NULL roots before calling validation. All checks
finish before the first store. Source/destination stability, disjoint storage
and complete alias ownership are caller obligations held by the existing
compiled migration writer.

Each version has one real component object with the original functions as
subprograms. Publication checks symbol, source/physical prototype and storage
version; the manager supplies retained old/new maps. The existing compiled C
runtime closes both supplied entries, drains the actual old request, copies
one complete owned object, publishes both registrations and the layout in
one transaction, or reverses its partial registration changes. Original
providers use canonical callable BTF; entries and migration use their actual
storage schema. Source calls remain direct, without switching counters or
lookups in the Linux bodies. Extra copy calls execute only during migration.

## KVM result

Compressed raw: `results/rt-hrtimer-layout-20261014-06/`. Four-vCPU, 1-GiB
owned KVM guests run native Linux code and compiled eBPF separately, with 128
acknowledged BusyBox mount/file requests. Native never falls back from a BPF
source entry: its source functions are independently selected original IR.
The compiled guest executes the verified entries and compiled runtime.

Both guests match five complete histories: 152 requests, 118 ownership states,
eight held calls, 118 migration states and the final verdict. Each completes
152 update calls and 152 direct query calls, plus the original nested calls;
nine program loads/publications/closes; eight version changes; 24 graph copies;
eight cancellations; eight partial publication rollbacks; four unsupported
reverse-default refusals; eight external-clock-base refusals; and 117 expected
refusals overall, with zero failures. Fifty-six controller comparisons per
guest check complete source or untouched allocation bytes. Old source work
continues after cancellation, and later copies use that current state.

An independent Python decoder reconstructs every byte of the 1,664-byte
normalized state from the source observations and declared fixture constants,
including all pointer selectors, unused fields and padding. The deliberately
external pointer has its own expected representation during refusal. Pointer
normalization is report transport only. Successful copies compare both complete
normalized states; actual generated C uses typed addresses. Forty reset batches
include all eight patterns, 57 zero-clamped results, nineteen empty queues,
nineteen pending-softirq observations and eighteen update/query differences.

The manager verifies at **63,249 processed instructions**, under the unchanged
1,000,000 limit. Original component versions verify at 648,726 / 649,175,
with 1,249 / 1,276 slots and eleven function records. Compact level-one logs
retain only the last named success; no per-helper success inventory is inferred.
Both original provider executable sections equal the preceding passing run.
The fair/RCU generated migrations remain byte-identical (33,250 / 61,418 bytes).
Host controls cover 160 ordinary graph copies, 128 numeric-storage copies,
128 immutable-field copies, 32 large-graph copies, 320 ordinary refusals,
128 immutable mismatches, sixteen late large-graph pointer refusals, 64 NULL
roots and six unsupported layouts. Those are host diagnostics. Re-emitting both preceding switch-only components
also preserves every executable section, and their controller still builds;
this is a host regression comparison with their preceding KVM objects.

| Median, eight switch trials unless specified | Native | Compiled |
|---|---:|---:|
| Prepare candidate, including actual source verification | 2.391 s | 2.161 s |
| Final state copy | 2.440 us | 38.715 us |
| Final publication | 2.855 us | 34.920 us |
| Retry drain through copy/publication | 966.360 us | 552.545 us |
| Broad closed interval, including injected failures/reports | 3,621.768 us | 2,451.570 us |
| Ordinary request, 128 samples | 3.070 us | 26.065 us |

These timings include invocation, observation and scheduling on a shared host;
preparation also includes the unchanged expensive source verifier. They do not
isolate switching overhead on ordinary calls or establish a speed ranking.
Filtered native-kernel tracing records eleven/twenty-six timer-update events
under the workloads. It establishes reach, without redirecting that live path.

## Counterexamples and retained attempts

- `results/rt-hrtimer-layout-20261014-01/`: no guest. The original generator
  refuses a numeric anonymous union beside a pointer. The first repaired
  walk then emits illegal assignments to const fields. Both exact diagnostics,
  generator versions and emitted C are retained.
- `results/rt-hrtimer-layout-20261014-02/`: no guest. Complete migration emission
  exceeds the unchanged BPF stack limit; preflight and small copy subprograms
  repair value liveness.
- `results/rt-hrtimer-layout-20261014-03/`: no guest. A component merely declares
  its external owned storage, so ELF linking finds no BTF global definition.
  Real per-component map definitions fix preparation. A pre-build anonymous
  union-anchor correction and its actual tool source are separately retained.
- `results/rt-hrtimer-layout-20261014-04/`: one native guest executes all 152
  requests. The first attempted external next-timer injection is NULL for an
  empty queue and correctly migrates; the test's expected refusal is wrong.
  Its two diagnostic failures remain in the verdict. The corrected injection
  uses the other allocation's always-present timer/base link.
- `results/rt-hrtimer-layout-20261014-05/`: the corrected native guest passes.
  The compiled manager rejects after 2,906 processed instructions: moving the
  NULL checks solely into validation cannot establish a non-NULL target in
  its caller before the reserved-field store. It executes no compiled timer
  entry. The final generator restores public-root checks.
- Final `-06` rebuilds the generator, migration, complete manager and native
  control, reusing the exact `-04` component/provider objects and frozen compiler.
  Both guests pass. Archived orchestration records every rebuilt/reused input;
  the normal runner reproduces the full final build. Two extraction stops
  are retained: the decoder initially expected a contained pointer during
  deliberate external injection, then looked for an unused helper ABI wrapper
  instead of its retained implementation. Correcting extraction changes no guest.

Twenty-four adjacent CSV files retain the key data; split ownership/migration
histories preserve every row while keeping each CSV below 1 MB. Raw work is
compressed without copying canonical IR, BTF or images. No new KOperation,
native-set entry, kernel/verifier change or whole-image batch is introduced.

This is one supplied, private owned-object inventory and its supplied two-entry
registration ledger. Both allocations remain resident; actual old program
handles close. Live caller redirection, complete Linux users/aliases/interrupt
holders, allocation discovery, timer callback/effect producers and physical
storage reclamation remain open. Callback fields here stay NULL; selecting a
timer is not registering or executing its callback.
