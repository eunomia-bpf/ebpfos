# RQ2 unfinished source refresh: handoff

This focused six-function refresh compiled four original functions, admitted one,
and prepared its real entry. It adds **no call-cost comparison**. The last completed
[measurement checkpoint](../scale-kept-entries/analysis.md), committed in
`344588b6e`, remains 229/279 common body comparisons, 233 sampled functions and
235 active bindings; 50 body prices are missing. RQ2 is incomplete.

Raw evidence is `results/u-overhead-locks-refresh-20261019/`: the exact source
command, source-selection and compilation manifests, KVM serial and result
archive, verifier logs, prepared-entry manifest and compressed derived build.
[Six outcomes](results.csv) are extracted from `source/compiled.json.gz`,
`source/verified.json.gz` and `source/prepared.json.gz`. The admission guest
completed with `WK_COMPLETE`. This was an admission run, not a workload or
replacement differential; prepared does not mean linked or executed.

`drivers_autoprobe_store` passes the verifier (48 processed instructions,
42 reported load instructions) and has a prepared native entry. The existing
broad native catalog supplies `bus_to_subsys`. The next measurement can use
matched writes to `/sys/bus/serio/drivers_autoprobe`, checking every readback
and restoring the initial value, followed by the existing separate native and
compiled sampled-window protocol. That fixture and its timings were not run.

Both TTY lock functions stop in libbpf before verifier analysis because
`refcount_warn_saturate` lacks an extern binding.
`update_per_cpu_data_slice_size` similarly lacks `last_level_cache_is_valid`.
These are loader failures, not verifier rejections. Compiling the original
reference-count helper stops earlier because `lib/refcount.c` is absent from
the selected partial source tree. `sync_lazytime` stops during type lowering
at an unresolved indirect call. None of these failures establishes a body
price or a compiler-rule gain.

The run uses the frozen compiler under
`.build/u-overhead-reg-not-init-20261019/compiler`, runtime tools under
`.build/u-overhead-shmem-entry-20261019/runtime-tools`, and the existing
8,518-registration image and registry under
`/workspaces/canonical/wk-live-20261017/runtime358/`. The path label is not
the registration count. Original configured native build recipes come from
`/var/tmp/sc-native-inline-cr4-20261012/image`; the selected source tree is
`.build/rt-distinct-components-image-20261018-01/source`. The command records
all paths and the frozen orchestration. No compiler, kernel, verifier budget,
source annotation or native entry attribute was changed in this refresh.

The coordinator stopped lane U on 2026-10-20. No further experiments or cleanup
were started; compressed evidence and the derived build remain for takeover.
