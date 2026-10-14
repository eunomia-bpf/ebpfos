# Preserve BPF loader metadata

| Rule / group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Keep `license` storage during initializer retirement / native-pointee roots | 70 | **0** | **4,096/4,096** native/eBPF representative records match |

[CSV](LOADER-METADATA-20261014.csv). Current initializer retention dropped GPL metadata from **68/70 objects**, causing non-GPL load failures. The generic fix preserves loader-consumed license sections; ordinary unused initializers still retire. All **200 host checks** pass; the prior header fails the new regression control. All 70 executable section sets remain byte-identical.

Raw: `results/v-native-current-callers-20261014/`; `checks.tar.gz` retains recipes, sources, plugins, selected units and objects. **280 original-body KVM loads** cover both contract arms before/after the metadata fix. Both use current committed U input producers and real callee bodies, with unchanged Linux bodies, field table and budgets. No whole-image preparation/run. Base `078c88e65`, WK200028 image `51a53f1c3344`, four CPUs/4 GiB.

The queued late-contract rule changes 17 objects. Corrected results remain **0→0 admitted**: 42 bodies reject, 28 stop before their bodies. Reached stops include rwsem write authority at20, `mm_release`'s zero-extent futex buffer at47, and `pick_task_fair`'s typed-pointer return at35. `find_mergeable_anon_vma` still rejects its pointer-bearing `ma_state` at48. Complete stops are in the CSV. **The pointer group remains unresolved; WK acceptance is pending.**

The reused forwarder control rejects without GPL metadata, then completes 4,096 fresh calls matching separate native Linux; its machine code is identical. These are representative executions, not executions or admissions of the 70 original bodies.
