# W4: the low-level C paths

W4 is complete. The merged code passes `make test` and the complete prepared
source image works in KVM. One L1 transaction installs **5,012 entries**, runs
all five workload cases, and restores **5,012 entries**. Syscall, anonymous
fault/COW, pipe context switches, file-backed refault/protection faults and the
combined repeated C-path workload all match a separate native Linux boot.
Raw execution: `results/wk-w4-import-paths/`; comparisons and timing windows are
`comparison.csv` and `timings.csv`. This is one functional comparison pair,
not an isolated per-call performance measurement.

The receipt records **0 verified, 4,185 trusted and 18,493 native functions**
in the 22,678-definition configured source catalog. A function with a native
copy in another holder keeps the weaker tier. These counts describe the
prepared source cohort, not every revision of Linux. Trusted execution skips
the safety proof; this result is not a static whole-kernel proof.

`do_syscall_64` and the other unlowerable/noinstr entries remain native as
whole functions. Functions without a patchable entry retain their component
attachments. Every fully lowerable function below those entries
uses its installed eBPF version when called. No KOperation was added.
[The native-function list](native-functions/) names every native member and
inline source record in this image, its holder, entry, reason and raw diagnostic;
it includes the native functions on all three requested C paths. It retains a
native copy even when another holder compiled. Files are below 1 MB each. Displayed diagnostics trim trailing whitespace;
the raw logs are unchanged.

## Complete source failure classes

These are component counts from the complete source preparation, ordered
largest first. They are not unique-function counts: private holders overlap.
Each entire refused component remains native; no per-site fallback was added.

| Class | Native components |
| --- | ---: |
| Native import lacks its original C register ABI description | 7,439 |
| No replaceable live entry, including attached or boot-only code | 4,502 |
| Native storage binding compiler refusal | 2,335 |
| BPF code generation refusal | 1,178 |
| Native entry needs unsupported physical ABI lowering | 873 |
| Native BTF entry missing | 47 |
| Native imports cannot bind in this image | 2 |
| Private source parameter mapping remains ambiguous | 1 |

## Generic repairs and execution

Private helpers now describe their actual optimized parameters in BTF while
retaining the source signature separately. Unused unannotated pointer and
scalar formals may disappear; native entry interfaces and explicit contracts
remain intact. Instruction comparisons pass.

The trusted kernel loader no longer applies recursion and combined-stack
proofs to trusted source. It still prepares compiler frames, call fixups and
tail-call information, using the ordinary kernel stack. Normal verification
still rejects recursive calls. Both the full trusted-load regression and the
focused recursion case pass in KVM under
`results/wk-w4-trusted-recursion/guest/` and `focused-guest/`.

Packaging retains the reachable private helper closure created after component
discovery. It uses the existing private ELF-symbol/BTF producer, shared with
the normal compiler, so the division helper remains callable. The normal
producer retains identical executable bytes and repeated output. Native array
binding accepts equivalent nested/flat storage with matching extent and leaf
types; the component import preflight uses the same loader fallbacks. Missing
native imports keep the complete component native with a reason.

Earlier whole-image attempts are retained: `wk-w4-paths-02` stops at private
argument metadata, `wk-w4-rebuilt-paths` at native array shape,
`wk-w4-array-paths` at recursion, `wk-w4-recursive-paths` at the dropped helper,
`wk-w4-helper-paths` at its absent ELF symbol, and `wk-w4-symbol-paths` at a
missing native import. None published a transaction or earns execution credit.
The final complete transaction, rather than those partial loads, supplies the
whole-image execution gain. The initial file-fault diagnostic using an absent
`madvise` syscall is retained; the workload uses unmap/remap for file refaults.

## Inputs and validation

Native Clang reports Ubuntu 18.1.3. The BPF compiler is the modified upstream
LLVM driver `/workspaces/wk-inputs/w2-unreachable/bpf-codegen`, not stock llc.
It has no `--version` option; its raw refusal is retained in
`results/wk-w4-trusted-recursion/bpf-compiler-version.log`. The exact compiler,
passes and source inputs are in [source-recipe.json](source-recipe.json).
The KVM image and BTF are preserved in
`/workspaces/wk-inputs/w4-paths/recursive-kernel/`, built from the retained W2
source plus the trusted-context/hook preparation and this workstream's recursion
fix. This does not claim to boot every other workstream's current kernel changes.
[config.json](config.json) records the source, build and final binding inputs;
[workloads.json](workloads.json) records the executed transaction and cases.
Kernel fix `3fa2161b67cd` was pushed before parent `69fa488ea4`; source/compiler
integration is merged in `b875c07644`.

The final `make test` passes: 1,672 host tests, 11 skips and 108 guest/optional
cases deselected; the compiler suite passes 351 cases with 198 unsupported
cases. Raw: `results/wk-w4-trusted-recursion/make-test-final.log`. Focused source
extraction, helper symbols, native array/import binding and real KVM results
are recorded in [runs.csv](runs.csv). An intermediate full run failed the
component census loader build; its isolated retry passed, and the final full
run passed. The deleted temporary build log prevents a causal claim for that
intermediate failure.

The prior milestone census is still running independently. It is left alone:
no second whole-image reader is started and no unfinished census result is
published. Its completion publication and SCREEN's component census handoff
remain separate from W4's completed code, tests and KVM execution.
