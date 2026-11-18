# A verifier-only change re-lowers the whole corpus (census 955 failed on it)

Coordinator, 2026-11-18 12:18Z, operator's words: "verifier 要确保不允许重新编译."

## What happened

Census 955 (`pueue` 955, submitted 12:04Z on the 11:58 image) failed after
~40 min with `make: *** [tools/aot/tree.mk:335: verified-inputs] Error 2`.
The real error is one row of `inputs/prepared/preparation-failed.csv`:

```
0_13867  check_helper_mem_access  ... package: pipeline bug
AOT pipeline bug: source import ABI differs: check_ptr_to_btf_access
```

`check_helper_mem_access` imports `check_ptr_to_btf_access`, whose ABI this
session changed on 11-18 (`bool use_source_invariant(...)` gained
`bool *probe_scalar`, `bool source_invariant`). The provider unit's
`lowered.bc` (re-lowered 11-18) carries the new signature; the caller's
`source.bc` (11-11) still carries the old one, and `census-unit` refuses to
join the two.

Pueue reported the job as `Failed (2)`. No census directory was written; the
last one is still `raw/verified-census-20261118T111530Z` (the all-incomplete
crash census).

## Why a verifier edit reaches the corpus at all

`inputs/native.vmlinux` is two things at once:

1. the base the verify-only guests boot (`--kernel-image inputs/native.bzImage`), and
2. the base the corpus is packaged from (`--type-btf inputs/native.vmlinux`,
   `--native inputs/native.o` in `tools/aot/tree.mk:170-171`).

A verifier edit must change (1). It changes (2) only because it is the same
file. Then mtime, not content, wakes these rules:

| rule | guard | effect of a relink |
|---|---|---|
| `$(T)/units/stages.mk` (`tools/aot/units.mk:77`) | none — depends on `$(NATIVE)` | re-runs `lower_unit --make-rules` |
| `$(T)/src/index.json` | none | re-extracts the Source |
| `$(IN)/prepared/preparation.csv` (`tree.mk:170`) | none — depends on `$(IN)/native.o` | re-runs `tools.aot.census`, i.e. **packages all 71,948 units** |
| `$(IN)/prepared/pools.json` | none | re-runs `prepare_image_inputs` |
| `$(RAW)/native.btf.stamp` (`tree.mk:124`) | `cmp` keeps the bytes, but `touch $@` moves the time | wakes `pools.json` and every `census-unit --target-image` |
| `$(RAW)/native-symbols.stamp`, `bindings.stamp`, `native-entry-roles.stamp` | `cmp` before `mv` | content stays; time moves with the `touch` |

Job 868 measured the cost: 1 h 24 min rewriting 31,690 `program.o`, 0
`bound.o` changed.

## Make's own dry run, before the fix

`make -f tools/aot/tree.mk T=<tree> -n verified-census` on 11-18 13:40 listed,
in order: `tree sync`, `tools.toolchain pahole`, the Native build
(`tools.aot.build --native-only`), `native.btf` + `image_export`,
`verified-package`, `prepare_image_inputs`, `tree percpu-layout`,
`tree callable`, `tools.aot.census` (the package step), then the census
itself. That is the whole lower/package/link chain the coordinator's rule
forbids on this path.

## What the fix has to preserve

- The guest must boot the image that holds the new verifier: `native.bzImage`
  and `native.vmlinux` relink, and every batch re-runs (its receipt compares
  the image's mtime).
- The corpus must be reused: `units/`, `units/compilation.json`,
  `inputs/prepared/preparation.csv` and `pools.json` keep their times, and no
  unit re-lowers, no `program.o` is rewritten, `aot.vmlinux` is not linked.
- Types are already content-stable across a verifier edit: the `.BTF` section
  of `native.vmlinux` does not change, which is why `native.btf` survives the
  `cmp` on every relink.
- `tree.mk` is shared with phobos-vt: `$(IN)/native.bzImage` and
  `$(IN)/native.vmlinux` keep their paths, and any new fact is an addition.

## The two edits this needs

1. **The corpus base must be a content stable fact, not the image.** The
   packaging recipes take `--native $(IN)/native.o` and
   `--type-btf $(IN)/native.vmlinux`; neither may be a prerequisite by mtime
   alone on the verify-only path. The existing idiom in this file is a
   `cmp`-guarded stamp (`native.btf.stamp`, `native-symbols.stamp`,
   `bindings.stamp`); `preparation.csv` and `pools.json` need the same
   treatment for the image, and `census.py`'s `Inputs.current` needs a stable
   path for `type_btf` (it compares `type_btf.stat().st_mtime` against each
   unit's `inputs.json`).
2. **The ABI refusal must not fire for a re-lowered provider against a
   retained caller** unless the caller is re-lowered too. Either the corpus is
   reused whole (then the ABI pair is the one that was packaged together and
   stays consistent), or the pair is lowered together. Census 955 got the
   third case: a provider re-lowered, its caller not.

The second is the failure that stopped 955, and it follows from the first:
`stages.mk` re-extracted and re-lowered 65 units, which is exactly what the
stable-corpus rule should have prevented.