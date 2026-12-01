# Isolated test snapshots omitted runtime dependencies

A diagnostic snapshot can contain the selected function or every compile-time include and still omit runtime module globals or fixture files. An incomplete test environment must be distinguished from a compiler or verifier rejection.

## What happened

On 2026-09-24 [b7330f92](https://github.com/eunomia-bpf/ebpfos/commit/b7330f9232711b6aed93a9dbec53a3244c2fd09e) repaired an earlier dependency omission in a standalone pointer-lowering fixture. Its AST loader extracted `arena_pointer_load_casts` and executed the function in an isolated globals dictionary, but did not supply the scan module's `bisect` and `collections` dependencies. The patch imported both and added them to that dictionary. This is direct source evidence of an incomplete isolated environment; the commit supplies no named failure log, successful host-run output or KVM result. Inference: a function-body snapshot was being treated as a complete runnable module. It is the same dependency-closure problem as the later omitted runtime files below, with module globals instead of on-disk fixtures.

On 2026-10-10 [c981adb4](https://github.com/eunomia-bpf/ebpfos/commit/c981adb4) retained an SC control that froze C++ include dependencies but omitted the LLVM-IR fixtures read by its Python runner. The suite stopped at missing `masked_store.ll`. A corrected snapshot included these fixtures and the runner’s other C++ controls. Both `indirect-controls-incomplete-inputs.log` and the completed `indirect-controls.log` are in `results/sc-indexed-code-erasure-20261010.tar.gz`. This workstream did not repeat the host control; it gives no KVM or admission credit.

The different U invocation failure is recorded in
[a test runner missing its required input](test-runner-required-input.md).

On October 6 [e131bc8d](https://github.com/eunomia-bpf/ebpfos/commit/e131bc8d) repaired a separate missing runtime-input class: cold M2 snapshots had to retain C++ entry-role JSON reports for later composition. The [complete round](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/m2-busybox-set/REPIN.md) retains 790 reports beside the exact object archive, frozen compiler and cut tables; raw `results/m2-unified-6531-follow-20261006.tar.gz`. The helper previously retained object/build/stock tables without those reports; the commit adds their archive-directory copy. The report documents the required dependency and repair, without attributing an admission loss or claiming a failed composition count. Freezing only ELF bytes misses the consumer’s source-role inputs. Retaining these small generated reports costs much less disk than copying canonical IR/BTF/images and preserves actual entry selection; rebuilding them from a changing checkout mixes recipes. This is snapshot orchestration, with no source-semantic, stock-verifier or measured runtime change. Exercise the intended cold consumer against the frozen inputs before deleting disposable expanded outputs. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns preservation of shared work; [design linking and measurement](../../docs/design.md) own actual compiled interfaces and honest scope.

The earlier era also exposed runtime inputs hidden by disk cleanup. The October 3 [c26e5167 whole dispatch record](https://github.com/eunomia-bpf/ebpfos/blob/c26e5167/experiments/i-indirect/STATUS.md) excludes `invalid-bindings/`, which used a path repository cleanup had compressed, from its canonical comparison. On October 4 the [1fa79546 entry/member regression](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) stopped before KVM because its old export directory had been compressed. The retry extracted only the object and two metadata tables into the owned cache, retained the setup diagnostic, and then completed the recorded dynamic regression. Raw: `results/i-indirect-20261003/` and `results/lk-entries-20261004/dynamic-regression/`. Neither missing-path attempt is a stock rejection or a guest execution result; this review performed no extraction or rerun.

The V relay/stack-array session hit the same cleanup trap when WK finished
`073245`: its shared linker disappeared between a successful compile and the
host linking checks. The retry retained an owned linker and restored the exact
frozen WK plugins from the compressed compiler directory. Both existing ABI
suites then pass. Its scoped stock log collection also needed BusyBox gzip
invoked explicitly; tar's warning text had to be separated from base64 data.
The saved serial stream supplied complete logs without another load after the
extraction correction. Failed setup/collection outputs remain beside the
successful controls in `results/v-code-forwarding-20261010.tar.gz`.
[Relay/CSV](../../experiments/v-verifier/CODE-FORWARDING-20261010.md),
[stack-array/CSV](../../experiments/v-verifier/STACK-ARRAY-REGRESSION-20261010.md).

The October 13 [cached-tree removal prototype](../experiments/proto/archive/loops/rb-erase-cached-verified-steps/analysis.md)
finds that the completed WK `184705Z` directory, including its linker, has
retired. The old-path extraction exits 127; the current `221458Z` linker
extracts the same two original functions from canonical IR in place. A
separate signature mismatch prevents a derived leaf from being written, and
the first runner then reports that absent leaf before KVM. Both setup failures
remain under `results/proto-rb-erase-cached-20261013-preflight/` and `-01/`.
The corrected `-02/` pair completes 4,008 comparisons. Resolve the currently
retained tool and require successful source preparation before consuming its
output; an absent tool or derived unit supplies no verifier verdict.

## Root cause

The 2026-10-10 immediate-port replay also stopped before compilation when
Python imported the build directory's LLVM plugin `types.so` instead of its
standard-library `types` module (`PyInit_types` was absent). Running the
orchestration with `python3 -P` removed that script-directory lookup; no
product gate was added. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md)
cite `results/p-port-immediate-20261010.tar.gz`, including
`setup-retry/scoped-run-final.log` and final `scoped-commands.json`.

On 2026-10-10 the P integer-definition differential stopped because its shared WK `035509` plugin path disappeared during the run. This was a missing tool, not a verifier rejection. Decompressing the retained WK compiler binaries into the workstream's own build restored the recipe without copying canonical IR, BTF or images. The final corrected control matches 1,024 separately executed KVM pairs; no original-kernel admission gain is attributed. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md), raw `results/p-native32-20261010.tar.gz`: failed `differential-final/` and `differential-integer/` plugin logs, final `differential-isolated/` logs and `scoped-commands.json`.

The snapshot followed selected source bodies or compile-time dependencies and missed module globals or runtime file reads performed by orchestration. [September fixture repair](https://github.com/eunomia-bpf/ebpfos/commit/b7330f9232711b6aed93a9dbec53a3244c2fd09e); [October snapshot repair](https://github.com/eunomia-bpf/ebpfos/commit/c981adb4).

The [dispatch setup](https://github.com/eunomia-bpf/ebpfos/blob/c26e5167/experiments/i-indirect/STATUS.md) and [linker regression](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) explicitly identify compressed input paths. Inference: the diagnostic still depended on an expanded directory after retention changed its storage form. The evidence survived; the runnable environment lacked the inputs at the expected path.

## Options and trade-offs

Running directly in a changing shared tree avoids snapshot work but mixes recipes. Copying only includes is small but incomplete. Freezing the small test fixtures and actual compiler inputs costs a little storage and explicit dependency work; canonical IR/BTF/images must still be used in place. This preserves the tested source and stock verifier identity rather than changing semantics to bypass a harness failure. Host replay completion measures diagnostic validity, not product performance.

For an isolated Python fixture, loading the normal module preserves its imports but can pull in unrelated orchestration requirements. Extracting a small function reduces that setup cost, provided the fixture supplies the actual globals the function reads. Testing a separately rewritten copy is easier to isolate but can miss changes to the production scan. The [September repair](https://github.com/eunomia-bpf/ebpfos/commit/b7330f9232711b6aed93a9dbec53a3244c2fd09e) chose explicit dependencies. This affects host diagnostic validity only: it neither repairs generated Linux code nor changes stock admission or runtime performance.

Keeping old exports expanded avoids archive lookup but consumes shared disk. Rebuilding from the current tree can change the compiler recipe and invalidate a paired regression. The [recorded linker retry](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) restored the small measured object and its two required tables, preserving the historical source artifact without copying canonical IR/BTF/images. Archive-aware orchestration or bounded extraction adds input-handling effort while retaining compression. This changes neither Linux semantics nor stock verification and supplies no performance gain. Today's [compiled linking](../../docs/design.md) needs complete actual runtime inputs, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns shared-disk and execution-evidence retention; compression does not justify deleting unpublished evidence.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest raw failures and shared-disk discipline; the test runner owns its runtime fixture dependencies. [Design P2](../../docs/design.md) keeps Python on orchestration rather than the product path.

The [October 4 repair record](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) retained the pre-KVM failure and restored only the regression's small inputs. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns retention and honest execution claims. Historical native-route regressions remain historical; the lesson concerns complete diagnostic dependencies.

## Notice it early

Run the intended test entrypoint against the isolated small snapshot and inspect missing-global and file-open failures before interpreting the result as compiler behavior.

Resolve the intended object's and metadata tables' actual retained locations before starting a guest. Exercise the archived input path or bounded restoration, and keep a missing-file attempt separate from compiler, verifier and execution verdicts. [Both setup records](https://github.com/eunomia-bpf/ebpfos/blob/c26e5167/experiments/i-indirect/STATUS.md), [linker restoration](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members).

## Related lessons

[measurement identity drift](measurement-identity-drift.md), [stale output files](stale-output-files.md), [archive relocation](retained-archive-layout.md#archive-relocation).

The [October 15 dispatch PoC/CSV](../archive/experiments/sc-static-calls/CHECKED-DISPATCH-20261015.md)
first fails with missing `bpf/btf.h`: its frozen repository-relative include
root omitted libbpf's headers. Copying those headers into the same snapshot
repairs the host build. The first `final/commands.json` failure and successful
`final-3/` commands remain in the raw archive; no canonical input is copied.

## Reindentation changed fixture bytes, 2026-10-27

ORGT initially indented whole source ranges when wrapping old script bodies
for lit. That also inserted spaces inside multiline strings. A data-description
negative fixture then failed to replace its intended metadata line and tested
the unchanged positive input. The original helper passed with the same tools;
the wrapped helper failed. Restoring literal token contents independently of
Python indentation repairs the fixture. Runner guards and Python statements
can move, but fixture strings must keep their actual bytes. The original and
corrected host diagnostics remain separate in the ORGT compiler record.
