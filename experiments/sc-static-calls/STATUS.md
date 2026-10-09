# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment write intervals | Pending WK | Not executed |
| Specialize immutable callback-array inputs using their native element contract | Pending next full WK run | Not executed |

Focused canonical check: the known `bpf_struct_ops_map_free` call to
`__wait_rcu_gp` uses a specialized body with **one indirect call replaced by
a dispatch to `call_rcu` and `call_rcu_tasks`**. Indexed loads, equality
comparisons, source inputs and initializer ownership remain. The array has
no BTF VAR; its actual/formal source pair supplies BTF prototype **5517**.
The public source body remains open. LLVM verification and existing compiler
controls pass; the earlier compiler misses these array inputs. Conflicting
native contracts, incompatible targets, mutable/nullable arrays and erased
inputs stay unresolved; code-address observers prevent table encoding.

The saved WK graph reaches this core hub from **1,485 core / 14,345 image
roots**, not predicted admission gains. APIC read (**8,923 compiled closures
blocked**) and clock read (**8,918**) remain open and first in
[the ranking](PRIORITY.md). WK 181325: **2,809 own-body / 2,584
closure-complete**, no SC-owned admission losses. No separate full run or
KVM execution was launched.

Raw: `results/sc-private-callback-dependencies-20261009.tar.gz`:
`summary.json`, `priority.json`, focused C++ check and generated IR,
frozen compiler sources, compiler controls and baseline comparison.
Earlier write effects: `results/sc-hub-key-uses-20261009.tar.gz`;
pairing: `results/sc-paired-source-updates-20261009.tar.gz`.
