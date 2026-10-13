# Completed load preparation; fixed KVM wave started

Raw: `results/wk-20261013T025513Z/load-preparation-checkpoint.json.gz`,
`load-preparation-checkpoint.py.gz`, `verdict-cache-inputs.json.gz`,
`load-dependency-refusals.json.gz`, `link/10275/codegen.gz` and the live KVM
serial/archives. [CSV](wk-load-preparation-20261013.csv).

All 21,602 host outcomes have joined. The 18,975 independently compiled bodies
(18,438 originals and 537 auxiliaries) yield **17,222 actual load objects**,
1,752 known missing emitted-callee refusals, and one linked preparation failure.
Those counts partition the compiled population exactly. Missing callees get no
placeholder body or invented verifier rejection. Native and exception objects
retain their existing preparation paths.

The remaining failure is `ebpfos_kprog_component_filter`, ID 10275. Its actual
linked callees include six-argument `ebpfos_kop_*_emit_x86` interfaces, including
`cmp_mask`, `current_task`, `load32`, `tzcnt64`, `compiler_barrier`, `bit64`,
`atomic32`, `atomic64` and `xadd64`. The real llc codegen receipt exits 1 with
`stack arguments are not supported`. Its independently compiled own unit
does not establish linked preparation or named admission. The original bodies
remain intact; this observer changes no ABI, bytecode, KOperation or kernel rule.

The complete object/image/BTF/loader/protocol cache lookup records **0 hits /
17,222 misses**. Misses count scheduled objects, not completed loads. This is
the first full wave on image `11d33b167c3e`; the prior completed image was
`fb4facfe88af`, so old verdicts cannot be reused across that image change. The
object-scoped authority key is active, with the unchanged full authority table
still passed to the loader.

Actual owned KVM process commands confirm the existing controller has started
its verification wave with four CPUs and 4096 MiB per guest. Recipe
`80d5401cc09f`, all 34 compiler/driver/loader artifacts, image, configuration and
limits remain fixed. No new batch is started by this readback. Named admission,
closure-complete, BusyBox coverage and final incremental latency remain pending
the complete raw verdict set and audit. No entry execution is claimed; the
completed headline remains 18,314 / 3,243 / 2,905 and BusyBox 55/1,012. The
120-registration image and newer compiler changes remain next-boundary work.

The first host readback stopped on the absent zero-valued `stock_load_reused`
counter. Its failed source and KeyError remain in compressed raw; the corrected
reader also checks the explicit zero-hit controller line and absence of a
cached verdict archive. Counter omission cannot supply a new guest verdict.
