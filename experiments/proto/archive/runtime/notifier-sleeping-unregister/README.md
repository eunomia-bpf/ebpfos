# Unregistering a sleeping notifier

Question: does unregister wait for a callback already sleeping in the component,
and can that callback still change state after the chain entry disappears?

Setup: a small native module runs 32 cases in four-vCPU KVM. Blocking and
SRCU notifier chains each hold one callback asleep. A separate thread starts
unregister; the probe observes the blocking writer waiting or the SRCU head
actually empty, then sends a second notification. It stages an atomic state
value of 100 while the old callback is held and releases it with a 3 or 20 ms
timer. Eight repeats cover each chain/hold combination. All text, heads,
notifier blocks and state remain resident until threads/timer are joined.

Result: both unregister operations waited for the old callback in all cases.
SRCU had already unlinked the entry: all 16 second calls returned without a
callback while the old callback remained active. Blocking kept its entry
linked and all 16 second calls waited, then returned without a callback.
The old callback changed staged state from 100 to 101 in every case before
unregister returned. Blocking unregister took 8.755–10.353 ms with the 3 ms
hold, or 26.390–27.176 ms with 20 ms, including an intentional observation
wait. SRCU took 3.396–7.884 ms or 21.248–28.329 ms. Final calls entered no
callbacks; notifier blocks still stored their callback fields.

What it teaches: unlinking prevents future dispatch through the chain, but
is not callback quiescence. Existing callbacks keep their effects until the
unregister join completes. The two sleepable chain types reach unlink at
different points. This is native diagnosis, with no eBPF admission or actual
component-code retirement.

Three earlier attempts are retained: one helper-name build collision and
two runs that exposed a completion token consumed twice by the fixture.
The final corrected run completed the whole matrix. See [analysis](analysis.md),
[104-record CSV](measurements.csv), [notifier lesson](../../../../../archive/lessons/px1-notifier-sleeping-unregister.md),
and [completion lesson](../../../../../archive/lessons/px1-completion-token-second-wait.md).

Raw: `results/px1-notifier-sleeping-unregister-20261010{a,b,c,d}/`, four
separate compressed directories, retained untracked. No whole-image batch.
The existing `experiments/proto/archive/runtime/rcu-function-switch/run.py --probe` runner
executes this module; the analysis gives the extract command for retained data.

Next question: when `notifier_call_chain_robust` rolls back after a callback
reports failure, does it undo the failing callback's own state changes?
