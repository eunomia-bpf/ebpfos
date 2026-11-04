# Native direct call binding and ordinary-call cost

**Question.** The first probe's call timing was noisy. How close is Linux's
patched static call to a direct call, and how much does RCU protection add?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, inline static calls enabled.
Fifty paired samples of 4,096 dependent calls, rotating their order: direct,
Linux `static_call`, and static call with RCU read-side protection. Disable
guest preemption and local interrupts only for each short sample; measure
ordered TSC ticks. Then four kernel threads run while 16 `static_call_update`
operations change the target. Version-local helpers return two generation
markers; use RCU before retiring and observe old counts for another 2 ms.
Stop workers and unload the module.

**Result.** Median TSC ticks per call: direct 8.438, static 8.766, protected
static 18.200. Median paired increments: 0.338 and 9.751 ticks respectively.
All samples are retained: maxima are 21.74, 1,635.83 and 1,017.38 ticks/call;
guest IRQ masking cannot prevent host scheduling delays. Target patching
took 11.47–362.06 ms (median 112.06); subsequent grace periods took
10.43–94.84 ms (median 29.73). 169,776,718 calls; zero mixed markers or calls
to the retired version after grace periods. Module unloading succeeded.

**What it teaches.** Native patched binding can be close to a direct call
on the ordinary path. Read-side accounting adds measurable work; selecting
a direct target does not establish zero-cost retirement. Patching code has
a very different publication cost from the first probe's pointer store.
TSC ticks are not core cycles or nanoseconds. Measurements have host noise
and do not establish a bound. No code version is individually unloaded
during the load, and this stock native API is not an eBPF compiler/runtime
implementation or admission result.

**Raw.** `results/px1-static-call-20261010a/`: compressed console/build logs,
compiler versions, commands, summary and `analysis.json` (every sample).

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/performance/native-static-call-cost --out results/px1-static-call-new
python3 experiments/proto/archive/performance/native-static-call-cost/analyze.py results/px1-static-call-new
```
