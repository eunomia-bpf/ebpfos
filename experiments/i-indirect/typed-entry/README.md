# Typed-export loader handoff

Lane I's compiler fixes are `fbf1d53a` (standard `.text` typed export,
stock `fentry/<source>` admission root) and `d02a7f66` (live native-global
`.ksyms` imports with LLVM-emitted extern BTF). Both preserve actual native
argument/result types. No verifier change, ELF repair, Linux body rewrite or
Python product generator is used.

Build the route plugins with
`tools/componentizer/function_route/build-compiler.sh BUILD LIBBPF_BUILD`.
Keep R's existing `ebpfos-route-publish-entry,verify` entry step. Add a normal
lowering step **before** its final ABI/constant-table/internalization step:

```json
{
  "stage": "lower",
  "plugins": ["BUILD/route_globals.so"],
  "passes": "ebpfos-native-globals,globaldce,verify"
}
```

Supply the matching `EBPFOS_NATIVE_ADDRESSES` and binary `EBPFOS_ROUTE_BTF`
(or `EBPFOS_TYPE_BTF`). Existing R configuration supplies both. Native
globals with matching-image symbols become live imports, including static
call keys; compiler-owned counters/maps/licenses remain component storage.
No initializer snapshot is used in place of mutable Linux state. Missing
debug descriptions for assembler/linker integer/array storage are emitted
from LLVM types; opaque pointers without source descriptions fail explicitly.

`audit.c` is a host-only C libbpf opener. Feed it the completed build table's
object paths. It reports the original libbpf diagnostic and root count; it
never loads, rewrites or substitutes a program. The regression tests verify
actual object opening and binary BTF. Opening alone establishes neither
stock-verifier admission nor KVM execution.

The complete frozen-pipeline rerun is recorded under
`results/i-loader-20261005/`, with objects in the reused
`.build/i-indirect/entry-preserved-cohort/objects/`. Its extraction inventory
is R's pinned native-cut inventory, and all other plugins are frozen from
R's 784-object recipe. KVM publication/running counts belong to R's one-round
load-and-substitute run using these same objects.

The completed paired audit is **784 compiled -> 784 compiled**, with all
1,031 per-function compiler stages unchanged: 205 codegen failures, 40 entry
failures and two lowering failures. **0 -> 784 objects open with libbpf v1.8**.
Each has exactly one load root, program type 26 (`TRACING`) and attach type
24 (`TRACE_FENTRY`). The first host-open barriers move as follows:

| First barrier | R baseline | Corrected objects |
|---|---:|---:|
| Typed export outside `.text` | 681 | 0 |
| Native-global section relocation | 68 | 0 |
| Missing native extern BTF declaration | 35 | 0 |

Raw `host-open.tsv`, `host-open.log`, `host-open-summary.json`, `build.tsv`,
`summary.json`, `comparison.json` and the effective `compiler-config.json`
are under `results/i-loader-20261005/`. Large completed compiler logs are
compressed individually. The **same audited 784 objects** remain available
for R in the reused build directory; no separate object form is produced
for execution. The C++ publisher/global regression tests, indirect/static
dispatch tests, native-cut callback differential tests and native entry tests
pass. No additional product-path Python or regex was added or restored.

**Admitted, composed and exercised counts remain unmeasured for this run.**
Opening performs no verifier load, admission, publication or execution. The
measured movement is compiled **+0**, host-open successes **+784**; no running
gain is claimed until R's KVM round.
