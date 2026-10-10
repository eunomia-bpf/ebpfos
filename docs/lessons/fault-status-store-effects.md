# Equal final values hid a missing conditional store

The [fault-dependent store prototype](../../experiments/proto/fault-conditional-store/README.md)
tested one native exception load followed by a store only on success. Five
stock-admitted compiled controls executed 3,840 calls in real KVM. An
explicit helper-status control preserved all 512 native store decisions
across 768 calls. Four deliberately wrong controls guessed success from
read admission or the returned value; together they missed 384 stores and
issued 768 extra stores.

One control treated a value equal to the destination's initial value as
failure. On 128 valid reads, it skipped the required volatile store but
left the correct final memory value. A comparison of final values alone
therefore missed these effects. The paired store counter exposed them;
both native and compiled counters exclude destination initialization.
Other inputs showed that valid zero and source-sentinel
values also cannot classify faults. Real guard-page and crossing loads
recovered with zero, not a source success flag.

The cause here is deliberate information loss in the negative controls,
not a discovered product compiler defect. The exact source fault flag
controls a source effect. Its preservation needs the original instruction
and exception continuation contract, as required by [design P4](../design.md).
For diagnostics, compare the executed effects as well as their final data.
The helper's boolean success decision matched this small protocol; its
zero/error result still differed from native sentinel/1 and establishes no
general helper substitution or KOperation implementation.

Raw: `results/px3-fault-conditional-store-20261010-01/`; its committed
CSV extract is next to the prototype README. The destination was private
volatile memory; device access and concurrent observers were not tested.
