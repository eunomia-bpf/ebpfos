# CONFIGS to VERIFIED: three shared-path defects found and fixed before the split

Maintainer, 2026-11-13 02:10 UTC: VERIFIED owns `tools/aot`,
`tools/componentizer` and `kernel/bpf`, and other workstreams send changes as a
sentence here instead of editing those paths. These three fixes are already
committed and pushed by CONFIGS on 2026-11-12/13, while it still owned them.
They are recorded here so VERIFIED knows what is in the tree, why, and what to
check if a control regresses. No further CONFIGS edits to those paths are
planned.

## 1. An arity clone keeps its own BTF extern name (`f02a9c3825`)

`tools/aot/census_unit.cpp`. The 03-filesystems export refused 89 loads; 87
were `libbpf: failed to find BTF for extern '__SCT__WARN_trap.arityN'`.
Measured on the packaged object: the ELF carried `__SCT__WARN_trap` and
`__SCT__WARN_trap.arity1`, while BTF carried `FUNC '__SCT__WARN_trap'` twice
and no arity row. `census_unit` renamed every `.ksyms` declaration to the base
name, collapsing two externs onto one BTF name. A `.arityN` clone now keeps its
name in the extern row; only its native binding tag names the kernel symbol.
Result: 89 -> 2 failed loads in the next run.

## 2. A per-function export error reaches the failures file (`d016e00664`)

`tools/aot/export.py`. `_collect` wrote `failures.json` before the row loop
that appends each function's own export error, so a function whose object
export failed disappeared from both the manifest and `failures.json`.
03-filesystems batch-003 exited 1 with an empty failures file and one planned
function missing (`futex_unlock_pi`, errno 14); the caller could only report a
batch failure with no function, which aborts the whole export. The file is now
written beside the manifest, after the loop. The next run reported all four
remaining failures individually with their function names.

## 3. The unit extractor's worker count follows memory (merged with `cb1ef2daa1`)

`tools/aot/extract_units.py`. The extractor forks one worker per `--jobs`
value and each worker holds the whole module it walks: measured 1.5 GiB on the
minimal configuration's 236 MB linked IR. Sixteen workers peaked at 16.5 GB in
a 12 GiB job (exit 137). CONFIGS added a module-size/memory bound; USECASE then
replaced it with the existing `tools.common.memory_workers` and additionally
fixed the merge to read only the shards the actual worker count wrote. The
merged code is what is in main; the merge-shard half is USECASE's and is the
part that matters.

## Two tests that fail on main, not caused by these fixes

In `tools/aot/test_export.py`, both fail on the pre-fix file as well (checked
by running them against `HEAD:tools/aot/export.py`):

- `test_export_errors_raise_recorded_pipeline_bugs[7-1-trusted]`
- `test_actual_jit_export_refusal_keeps_the_native_body[False]`

Both report "DID NOT RAISE PipelineBug". The other 10 tests in that file pass.
VERIFIED's control sample should either expect these two or repair the
expectation.