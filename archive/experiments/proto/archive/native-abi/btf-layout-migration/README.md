# Live layout migration from compiled BTF

**Question.** Can BTF generate a retained-field migration while objects are
live, and how long does it stop accesses?

**Setup.** C++ native program in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`; GCC 13.3.0 and libbpf C API.
Clang 18 compiles both actual C layouts into `layouts.o` BTF. The C++ planner
matches member names and integer types/offsets from BTF. It generates copy,
zero-extension and sign-extension operations, zeros new fields, and ignores
removed fields. Four threads update disjoint sets of 100,000 registered
objects. Acquire an exclusive access lock, migrate to a preallocated array,
verify all four retained fields of every object and the added field, then
publish the new array before resuming workers.

**Result.** Both layouts occupy 32 bytes but have different offsets and
field widths. 4,905,048 updates; zero bad objects. Access-lock acquisition
45.05 ms; migration 4.08 ms; exclusive pause including validation 4.36 ms.
Workers continue updating the new layout after publication.

**What it teaches.** Quiescence can cost more than copying all objects.
Member names and integer metadata suffice for this reorder/add/remove/widen
case, including negative signed values. The object registry, publication
lock, zero default and shadow allocation are explicit prototype choices.
BTF does not establish object reachability or semantic defaults/renames.
The object addresses change; outstanding pointers and embedded objects are
not tested. This is a bounded native result, not a verified migration or an
eBPF kernel result.

**Raw.** `results/px1-btf-migration-20261010a/`: compressed console/build logs,
command list and summary. Existing kernel image was read in place.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/native-abi/btf-layout-migration --native --btf \
  --out results/px1-btf-migration-new
```
