# Delayed-work modification returns prior pending state

**Question:** After cancellation or disabling, can `mod_delayed_work` create
new work, and does its Boolean indicate whether it scheduled anything?

**Setup:** A native module tests idle, canceled, disabled and timer-pending
items, each with zero or 50 ms delay, six repetitions per combination. A
separate producer captures item/queue references before modification. An
ordered-queue blocker holds callback execution during inspection. Real KVM
runs four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 48 cases passed. False accompanied 24 successful new schedules
on idle/canceled items and 12 suppressed attempts on disabled items. True
accompanied all 12 pending updates. Those timers changed from 500 ticks
remaining to 49–50 ticks for nonzero delay; zero delay moved work directly to
the queue. Zero did not bypass disabling. After enable, all 12 explicit resumes
returned false and executed once. All 48 callback entries retained their tags.

Successful modification calls took 0.77–3.50 us; suppressed calls took
0.27–49.90 us, including one 49.90 us outlier. Clock reads and scheduling
are included; these are no latency bounds or stable performance comparison.
The guest selected kvm-clock and reported TSC instability.

**What it teaches:** The return describes prior pending state. It cannot
distinguish a new schedule from an ignored disabled submission. Retirement
must close every producer API, and the ledger must track resulting state and
source requests separately from API Booleans. Disabling remains effective for
this API, including zero delay; cancellation allows new submissions. The
producer is joined and delayed work canceled before queue destruction. Old
code/state remain mapped; compiled eBPF and actual version reclamation are
untested.

[Analysis](analysis.md), [48-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mod-delayed-work-return-contract.md).
Raw: [`results/px1-delayed-work-modify-20261010a/`](../../../../../results/px1-delayed-work-modify-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary module/initramfs files were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/delayed-work-modify --out results/NEW-RUN
python3 experiments/proto/archive/runtime/delayed-work-modify/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/delayed-work-modify/measurements.csv
```

Next question: when the old work body is entered and sleeping, does modifying
its delay create a successor, and can that successor overlap or replace the
already-entered body?
