# Removing registrations before every component entry closes

The compiled runtime now publishes and removes a complete entry set together
with its retained registration journal. Separate native/eBPF KVM runs match
**26 entry loads/closes, nine publications, 288 original Linux source calls,
eight partial-publication reversals and nine journal removals**. An unavailable
inverse keeps both descriptors alive and the current binding closed. The
control that omits journal removal leaves two published targets after both
descriptors close. Live BusyBox replacement remains zero.

## Gap and product change

The [previous complete-entry loader](entry-set-analysis.md) requires its caller
to remove external registrations before retirement. The existing per-program
journal interface cannot own a version containing several program references.
New product C [entry_set_effects.c](../../runtime/link/compiled/entry_set_effects.c)
retains one complete set and its actual journal as one registration. Both
registered targets name distinct admitted program members under the component
version; they share one publication incarnation. Preparation still uses the
existing stream loader, and transfers the finished set into stable registration
storage without changing its handles or moving its owned data.

Publication requires complete admitted entries, matching typed selection and
the existing fresh drain. The existing execution/effect writer applies all
registrations, reverses a partial failure, commits the journal and opens the
new binding. Only successful publication changes the set to published.

Retirement validates the saved component handle and journal owner. A current
version also needs its matching publication incarnation and a closed, completely
drained domain. Detached old retirement requires a fresh complete zero scan of
that version. It removes the actual retained journal under the same writer,
then unbinds a current version and makes the set closable. A failed inverse
preserves every program reference, journal and closed current binding. Removing
a superseded journal preserves the replacement's targets. The close and clear
interfaces refuse a published or partially applied journal, so they cannot
bypass failed removal. Successful descriptor closes remain in reverse order;
a failed close retains ownership for retry without repeating an already
completed inverse. Close failure itself is not injected here.

The journal retains its existing eight reserved registration cells. Exhaustion
refuses before publication; neither source registrations nor entry code are
truncated. The entry loader still has no product entry-count limit. The cold
owner supplies complete typed registration membership, execution records and
future-producer closure. This change adds no verifier rule or pointer authority.

## Actual component and KVM controls

The selected admitted BusyBox-path helper remains original Linux
`vm_stat_account`. Each independently prepared component object has two task
entries, both directly calling that source body as a BPF subprogram on one
shared, full 1,216-byte private `mm_struct`. LLVM 18.1.3, the retained project
pipeline and C++ BTF/ELF tools preserve its prototype, layout and field writes.
Both source objects are byte-identical to the preceding pushed run. The helper
performs no source callback, timer or work registration: the journal here owns
two runtime export descriptors for the two program entries. Actual Linux paired
register/unregister idioms, deadlines and queued/rearming callbacks remain open.

All runs use separate four-vCPU/1 GiB KVM boots of fixture-free Linux 7.1.8 L1,
image SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The native guest executes the same runtime C through syscall adapters and the
original Linux C as oracle. It loads candidate BPF code for admission but does
not execute its source bodies. The compiled guest executes both runtime and
source in stock-admitted BPF. C++ prepares ELF/BTF/maps and observes the test;
it does not perform product registration policy or descriptor close. No new
KOperation, native-set entry, kernel/verifier change or whole-image batch occurs.

[results/rt-entry-set-effects-unsafe-20261013-02](../../results/rt-entry-set-effects-unsafe-20261013-02/)
is the completed counterexample. Both guests deliberately use the old
no-registration retirement interface at final removal while two cells remain
published, violating that interface's precondition. After real descriptor
closes, member references and the current binding are zero, but owner 41 still
publishes targets 42 and 43 and its journal is still published. Both controllers
report exactly two residual-target failures and exit 12; BusyBox finishes with
exit zero. No stale target is invoked, and no physical reclamation claim is
made. The scalar cells name closed owned references; they are not raw machine
addresses or evidence of a jump into freed code.

[results/rt-entry-set-effects-20261013-01](../../results/rt-entry-set-effects-20261013-01/)
uses the protected interface. It first loads, journals and publishes both
entries. In each of eight replacements, an actual old BPF syscall remains held
between two original source calls while candidate preparation runs. A real
second-entry unknown-opcode rejection is discarded; incomplete preparation and
publication refuse, and completed accounting survives. The next complete
candidate cannot publish or retire the old set while that syscall is in flight.
The controller checks actual syscall presence before releasing its finite
diagnostic hold; timeout fails rather than establishing drain.

After actual return and execution-record completion, the second registration's
predecessor is deliberately changed. Publication applies the first new target,
refuses the second and reverses the first to the complete old tuple. All eight
such reversals retain post-drain accounting and closed old admission. Rebuilt
journals and fresh scans then publish both new targets together. A newly pending
entry invalidates the preceding zero scan. Fresh old-version inspection removes
the superseded journal and closes both old descriptors, preserving both new
targets and the pending entry. Repeating the old inverse refuses EALREADY.

At final closed/drained removal, a changed current target makes its inverse
refuse ESTALE. Stock program-info queries confirm both descriptors still live;
the descriptor-close interface also refuses EBUSY. Repairing that exact tuple
and rescanning permits removal. Both targets are zero before either descriptor
closes, and all registration storage clears after both close. Nine successful
inverse removals and nine repeated-removal refusals match, with no residual
target. The test checks the published targets against their actual member
handles 137 times outside the Linux source bodies.

Both guests complete 144 enclosing calls / 288 original source calls under 128
BusyBox mount/copy/compare requests. All 50 complete object observations and
36 complete registry/journal observations match byte for byte. Final total,
exec, stack and data counters are 654/268/17/317, matching the independently
checked preceding run. Eight failed-entry numeric FD reuses refuse stale closes.
The existing 88 preparation/version refusals remain, alongside the new rollback,
inverse, close and repeated-inverse controls.

Unsafe and repaired **manager and both component objects are byte-identical**;
the controller chooses the final diagnostic or protected operation. The runtime
manager processes 7,245 instructions under the unchanged 1,000,000 limit. Both
roots retain 349/352 submitted slots, 367/370 kernel slots, three functions and
1,586/1,597 JIT bytes. All 26 successful entry loads and eight real second-entry
rejections per guest have separate complete logs. Native tracing observes
9,861/11,645 `vm_stat_account` calls, including 9,798/11,578 BusyBox calls, with
no recorded loss. These native workload calls are distinct from private compiled
source execution; live caller/context closure and binding remain open.

## Measured cost and preceding regression

| Measurement | Separate native median | Compiled median |
|---|---:|---:|
| Failed preparation and rollback | 17.500 ms | 5.614 ms |
| Complete two-entry preparation | 13.521 ms | 6.393 ms |
| Publication command | 0.840 us | 3.755 us |
| Closed entry through publication | 190.4035 us | 258.111 us |
| Old-set inverse and descriptor retirement | 63.443 us | 80.6815 us |
| Ordinary boundary plus source invocation | 7.111 us | 23.1455 us |

Preparation includes bootstrap ELF/BTF/maps, real stock loads, refusal controls
and observations. Closed-entry time includes release/join, inspection, deliberate
partial publication, reversal, rebuilding the journal and retry. Retirement
includes the repeated-inverse control, observations and bootstrap close.
Ordinary measurements include boundary reservation/transition/completion,
test-run and map transport, diagnostic target checks and both source calls.
They measure this full test boundary, rather than a bare compiler call. Linux
source bodies contain no switching lookup, counter or copy. Other workstreams run on
the shared host; these samples establish neither a causal speed advantage nor
zero added ordinary-call cost.

[results/rt-entry-set-effects-regression-20261013-01](../../results/rt-entry-set-effects-regression-20261013-01/)
passes the preceding no-registration two-entry mode: 26 loads/closes, nine
publications, 288 source calls and zero failures. Its complete cases, set,
object and verdict streams match both guests and the previous pushed
`rt-entry-set-20261013-06`. Its manager still processes 2,477 instructions.

The first counterexample launch,
[results/rt-entry-set-effects-unsafe-20261013-01](../../results/rt-entry-set-effects-unsafe-20261013-01/),
completed the native schedule and found the two residual targets. The launcher
then interpreted the expected exit 12 as an unexpected failure and killed
BusyBox's last cleanup; producer exit 143 is retained. No compiled guest ran.
The corrected launch permits that explicitly expected negative exit while
waiting for the producer; both complete negative boots are retained separately.

## Reproduction and remaining scope

```sh
python3 archive/experiments/rt-component-runtime/run_entry_set.py --effects --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/run_entry_set.py --unsafe-remove --out results/UNSAFE
python3 archive/experiments/rt-component-runtime/run_entry_set.py --out results/REGRESSION
python3 archive/experiments/rt-component-runtime/extract_entry_set_effects.py \
  --run results/NEW-RUN --unsafe results/UNSAFE \
  --failed-launch results/rt-entry-set-effects-unsafe-20261013-01 --regression results/REGRESSION
```

The adjacent `entry-set-effects-*.csv` files retain full states and journals,
the counterexample, IDs and program shapes, every admission/rejection reference,
timings, trace counts, object comparisons, regression streams and failed-launch
scope. Each extract is below 1 MB. Raw outputs and work are compressed and
retained; canonical IR, BTF and images are read in place.

Complete source entry/object/caller and producer discovery, independent direct
call patching across loaded components, source registration idioms, joint
layout/effect publication and runtime/verifier/JIT handover remain open. This
finite task-context differential covers two supplied entries and one private
object; it is not a proof of every frozen switching obligation. Live BusyBox
replacement remains zero, with no native routing bridge introduced.
