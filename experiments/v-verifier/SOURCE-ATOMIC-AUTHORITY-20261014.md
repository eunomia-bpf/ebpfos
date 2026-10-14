# Source atomic write footprints

| Rule / group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Derive scalar XADD/CMPXCHG write spans through the existing MC decoder / native-pointee roots | 70 | **0** | **4,096 native/eBPF pairs match** |

[CSV](SOURCE-ATOMIC-AUTHORITY-20261014.csv). The pre-lowering table omitted atomic source writes. Read-only decoder queries add six exact spans across five roots and one support function. GS forms refuse; pointer/nullability facts and source instructions stay unchanged. **44 host controls pass**; the prior emitter fails the new controls.

Emitter: `cf6927c16` plus this rule, LLVM 18.1.3; original ELF provenance is in the [loader report](LOADER-METADATA-20261014.md).

Raw: `results/v-source-atomic-authority-20261014/`; `checks.tar.gz` retains sources, recipes, tools and selected units. One scoped KVM run loads all 70 unchanged original objects against the new table, compared with their saved matching-image baseline: **42 rejected / 28 unchecked, zero gains/losses**. Four CPUs/4 GiB, image `51a53f1c3344`, unchanged budgets; no whole-image preparation/run.

**Still stopped:** `down_read` and `down_read_killable` clear count-write authority, then reject CAS retry loops at headers 28/27. Other stops remain unchanged. The group is unresolved; WK acceptance is pending.

The separate-native differential exercises decoded 32/64-bit atomic operations on private words, observing old/new values, flags and neighboring words. It executes neither original rwsem body.
