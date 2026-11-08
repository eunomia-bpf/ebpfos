# CPU-instance key destinations

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Exclude a contained write to a recognized different CPU-instance object from static-call key producers | 0 established | Ten generic host controls; old compiler fails; static compiler suite passes |
| Four SMP source bodies, 14 stores, two leading static bindings | 0 established | Canonical: five false key effects per binding removed; six unresolved stores retained. WK prepared: byte-identical verdicts. Instructions, operands and function attributes unchanged |

[Key CSV](cpu-key-destinations-20261013.csv); compressed raw:
`results/sc-key-destinations-20261013/evidence.tar.gz`.
The query reads canonical and WK `184705` IR in place and materializes only
`smp_call_function_single`, `smp_call_function_many_cond`,
`smp_call_function_single_async` and `on_each_cpu_cond_mask`.
This is source effect discovery, with no KVM differential or closed target set.
Crossing spans, unknown selectors, remote-CPU addresses and missing source
storage contracts remain unresolved. CPU-selected keys retain their producers.
[Priority ranking](TARGET-BARRIERS-COMPILATION-20261013.md) still leads with
`__const_udelay`; AMD branch-add/x86 idle reach 841 BusyBox / 1,579 CORE /
14,944 image roots each, overlapping. WK alone measures the next recipe;
last completed counts remain **3,231 admitted / 2,987 closure-complete**.
