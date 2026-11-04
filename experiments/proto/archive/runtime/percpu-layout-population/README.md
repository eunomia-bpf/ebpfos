# Migrating per-CPU state while a CPU is offline

**Question.** Does migrating only online CPU slots preserve a per-CPU
record's meaning when an offline CPU returns after new code is published?

**Setup.** Four possible CPUs each have a 32-byte counter/marker record.
The replacement swaps their offsets. After one original call on every CPU,
CPU 3 is taken offline. Sixteen trials each cover no replacement, migration
of online slots only, and migration of all possible slots. Both new accessors
are published before CPU 3 returns and every CPU executes a following call.
The stock-JIT guest uses a real per-CPU array map; admitted code migrates the
offline slot using `bpf_map_lookup_percpu_elem`. A separate native Linux KVM
guest runs the same C operations on four explicit CPU-indexed records.

**Result.** All 16 online-only trials per guest leave CPU 3's counter short
by its following increment and update its marker instead. Both new helpers
return the wrong field's value. The other three CPUs match the unchanged
history. All 16 all-possible controls preserve every CPU's counter, marker,
sum and helper returns. Native and JIT match all 384 combined CPU records
and 2,688 stage rows: 384 source calls / 768 helper calls and 112 migrations
per guest. All 65 stock loads admit and 64 links attach/close; unexpected
errors and recursion misses are zero.

**What it teaches.** An offline CPU can still own live state. Migrating every
online slot and publishing every accessor leaves the population incomplete.
The population must cover the retained slots that future execution can use.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [CPU transitions](hotplug.csv), [bindings](bindings.csv),
[layouts](layouts.csv), [admission](admission.csv), [attempts](attempts.csv)
and [lesson](../../../../../archive/lessons/percpu-layout-population.md).
Compressed raw: `results/proto-percpu-layout-population-20261011-01/`.
The first build and both real KVM boots succeed; raw remains untracked.

```sh
python3 experiments/proto/archive/runtime/percpu-layout-population/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/percpu-layout-population/extract.py --run results/NEW-RUN
```

C is fixture input, C++ controls libbpf's C API, and Python only builds,
runs and extracts. The image is reused in place; no canonical IR/BTF/image
is copied. This small fixture implements neither Linux per-CPU pointer
lowering nor a generated migration or general CPU-hotplug protocol.
