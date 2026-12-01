# Census 1095 attributed row by row against 950

`raw/verified-census-20261120T201305Z` (kernel `c6426300d8`, image built
`acdb88f39e` with CORE's BTF dedup) against
`raw/verified-census-20261118T040227Z` (kernel `28a07c914`, before the sweep).
Both hold 31,693 rows for the same objects, so every comparison below is
row-for-row.

Tool: `census_compare.py`, which drops only the lines that two runs of one
unchanged verdict may differ in.

## The totals

| | 1095 | 950 |
|---|---:|---:|
| verified | **16,924 (53.40 %)** | 21,369 (67.42 %) |
| rejected | 7,238 | 8,083 |
| load_infrastructure | 3,801 | 20 |
| incomplete | 2,904 | 1,628 |
| budget_exceeded | 826 | 593 |

## What the tool separates

```
3573  corpus: new stale .str name
   3  corpus: stale .str name repaired
5476  mechanism: same status, diagnostic changed
3937  mechanism: status changed
```

The `.str` rows are the corpus factor: the image was relinked at 19:15 and
every string stream renumbered, while `verified-census` (`RETAINED_ONLY`)
makes `units/compilation.json` an empty rule, so no unit re-lowered. 3,588 of
the 3,801 `load_infrastructure` rows carry
`ldimm64 failed to find the address for kernel symbol '.str.N'`; the image has
94,214 symbols including 16,134 `.str*` and none of the named ones, and a
random sample of 8 `units/*/lowered.bc` has every `.str` reference absent.

## The verifier's own answer, which is what this workstream exists to move

| transition | rows |
|---|---:|
| rejected -> verified | **350** |
| verified -> rejected | **667** |
| net | **-317** |

The 350 are real gains from this session's relaxations (integer word field,
negative offsets with `PTR_TRUSTED`, same-insn type merge). The 667 are real
losses, and they are not random: grouping their new refusal sentence gives

| rows | new refusal |
|---:|---|
| 220 + 28 + 20 | `R<n> invalid mem access 'rcu_ptr_or_null_'` |
| 24 + 11 | `R<n> invalid mem access 'rcu_untrusted_ptr_or_null_'` |
| 32 | `math between percpu_ptr_or_null_ pointer and register with unbounded min value` |
| 13 | `math between ptr_or_null_ pointer ...` |
| ~319 | other (per-row list in the tool's output) |

**The `rcu_ptr_*` names come from the RCU scope, and that scope is one of the
sweep's removals.** `fe61c4b5ac` "restore upstream RCU scope" deleted
`native_rcu_requirements.h` and the `ebpfos_component` branch of `in_rcu_cs`:

```c
/* before */
if (in_sleepable(env) || env->prog->aux->ebpfos_component)
    return false;
env->subprog_info[cur_func(env)->subprogno].requires_rcu = true;
return true;
/* after */
return env->cur_state->active_rcu_locks || env->cur_state->active_locks ||
       !in_sleepable(env);
```

A compiled definition is verified as a bare native entry, not inside a runner's
implicit RCU section, so it needs that distinction to reach the same answer the
runner does. With it gone, a pointer that 950 treated as `rcu_ptr_*` (and then
dereferenced) is `rcu_ptr_or_null_` and refused. `native_rcu_requirements.h`
is absent from the tree, which I checked.

So the 667 are attributable to `fe61c4b5ac`, one of the four sweep commits the
maintainer's 09:46 note named as a tightening; the other three are `66bc070c24`
(already restored in `c6426300d8`), `a98d6182b1` and `1312ab3a65`.

## What remains unexplained

60.22 % (floor) and 61.03 % (ceiling) after removing only the `.str` rows, so
6.4–7.2 points of the drop are neither the missing symbols nor the 667 RCU
rows — those are inside the 667. The 1,179 `load worker ended ... (signal 9)`
incompletes are the next candidate, and the remaining generation/normalization
rows of `9de9c2943` the one after it.

## What has to happen next, in this order

1. Re-lower the corpus (`make ... units`, i.e. `verified-lower`) so `.str`
   names match the image, then census again: that isolates the corpus factor.
2. `fe61c4b5ac`'s RCU scope restored forward in the kernel (no revert commit),
   then a census: that should return most of the 667.
3. Only then compare two censuses and call the difference a verifier gain.
