# Rollback after a partially completed layout migration

**Question.** If generated migration fails partway, do the old objects and
old entry remain usable and unchanged?

**Setup.** Native C++ with libbpf in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0; Clang 18 BTF fixtures.
Reuse the preceding BTF planner and layouts. Four threads call the old
function on 100,000 objects. Under exclusive access, snapshot every old byte,
stage into separate storage, throw at object 0, 1, 33,333 or 99,999, discard
the unpublished state, compare every old object byte and the old entry,
and resume workers after each failure. A separate negative-control array
migrates in place through 33,333 objects before failing.

**Result.** All four failures kept every old byte and the old entry intact;
17,689,313 further old calls completed. The in-place control changed 33,333
old objects. Shadow storage: 3,200,000 bytes. Exclusive pauses including
snapshots and validation: 1.15, 0.806, 2.06 and 17.59 ms. Acquiring access:
59.01, 7.55, 29.85 and 509.27 ms.

**What it teaches.** Failure before publication can be harmless if migration
only changes unpublished state. In-place writes need an undo mechanism.
Reader-favoring access locks can delay migration much longer than copying.
This covers local objects and one binding. External effects, changed object
addresses/interior pointers, post-publication rollback and allocation
failure are not tested. No eBPF or verified-migration claim.

**Raw.** `results/px1-rollback-20261010a/`: compressed console/build logs,
commands and summary.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/runtime/migration-rollback --native --btf \
  --out results/px1-rollback-new
```
