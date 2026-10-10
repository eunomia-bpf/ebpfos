# Verbose verifier logs can fail a valid timing load

The recorded failure or scope limit shows why verbose verifier logs can fail a valid timing load.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

The 4,096-call `hex_to_bin` timing entry printed its global-function success and
40,990 processed instructions, but an 8 MB level-2 log filled and the load
returned `ENOSPC`. Level 1 admitted the same entry without changing verifier
limits. Raw: `results/proto-code-quality-20261010/failed-verbose-log/` and `kvm/`.
Trade-off: level 2 preserves every earlier function check, but instruction and
precision traces can exceed a small buffer. For this one-function performance
control level 1 retains the named success; it is not a substitute for WK's
per-function attribution. Admission still requires the actual syscall result.

WK subsequently executed 512 already prepared originals with the frozen canonical loader: all 18 `ENOSPC` records retained exactly 8,388,607 bytes from its 8-MiB level-2 buffer. Two still contain valid own-body successes; missing earlier checks remain unmeasured. The cache excludes all 18 instead of preserving them as deterministic rejections. [Raw lengths/tails](../../results/wk-early-stock-20261010T0144/uncached-records.json.gz) and the compressed KVM archives alongside them retain the observation. A visible instruction/jump-limit diagnostic can coexist with saturated logging, so errno or that diagnostic alone does not establish a complete log. No verifier budget or logging recipe was changed.

The completed [one-plugin replay](../history/wk-runs/wk-20261010T065157Z-comparison.md) took 40.71 minutes and exposed the cost of that historical exclusion: 631 fresh KVM loads comprised 428 changed objects and 203 unchanged `ENOSPC` objects. The latter repeated eleven named admissions and 192 unmeasured bodies. WK now preserves only the batch loader's observed saturated load logs as explicitly limited cache observations; incomplete/short/resource records remain uncached. The unchanged object, image/BTF, loader and protocol key still applies. The [actual-record cache control](../history/wk-runs/wk-20261010T065157Z-limited-verdict-reuse.md) imports those 203 real triplets, then reuses them through the ordinary path in 113.781 seconds without a compiler or KVM call. Every object/triplet byte matches; eleven admissions and 192 unmeasured bodies remain unchanged, with zero successful whole loads and zero complete verifier logs. Ninety-three host tests pass. This changes offline evidence reuse; no log buffer, verifier budget, bytecode or acceptance policy changed, and no missing verdict becomes a rejection or admission. The control is not a post-fix whole-image timing.

On 2026-09-20 [120d3fd1](https://github.com/eunomia-bpf/ebpfos/commit/120d3fd1) already identified ENOSPC from a fixed four-megabyte verifier log while loading a 142,473-instruction request. Log capacity is separate from program/state proof budgets. This historical diagnostic supports growing or reducing diagnostic output as needed; it does not justify raising verifier admission budgets or claiming the original Linux request was accepted.

On 2026-09-21 [cdd75815](https://github.com/eunomia-bpf/ebpfos/commit/cdd7581535213823761bf57713342c06424bc99e) repaired a related attribution error in the old JIT compiler loader. It first loaded without a log and retried a failure with logging; the second syscall could replace the original `errno`. The patch saved `silent_load_errno` and `diagnostic_load_errno` separately, reset `log_true_size` for the retry, reported both errors with buffer/true sizes, and restored the original error before its terminal failure report. The source establishes the repair, but this commit gives no named error-pair control, raw run or new passing KVM result. Inference: diagnostic-buffer failure can mask the primary load failure, so preserving both is stronger than choosing one unexplained errno. No verifier proof budget was changed. A retry that actually loads still has its own admission outcome; the recorded error-preservation branch applies when both loads fail.

The later [private-stack entry prototype](../../experiments/proto/private-stack-entry/README.md)
reproduced this at much smaller proof work: a 99-instruction entry finished
1,181 processed instructions but returned `ENOSPC` with a 1-MiB level-2
buffer. Run `results/px3-private-stack-entry-20261010-02/` retains the saturated
failure. An 8-MiB diagnostic buffer admitted unchanged bytecode and retained
1,065,384-byte logs for both loaded instances in run `-04`. Only buffer
capacity changed; no instruction/state budget was raised. The earlier failure
is not classified as a deterministic program rejection.

The [global-loop-bounds prototype](../../experiments/proto/global-loop-bounds/README.md)
showed that level 1 can also saturate a 32-MiB buffer while tracing a rejection.
Two eight-slot global loops reached 1,000,001 processed instructions but
returned ENOSPC. Re-loading only these objects with stock `BPF_LOG_STATS`
(level 4) and a 1-MiB buffer returned E2BIG, with the same instruction/state
counts and explicit budget diagnostic. Both KVM rounds are retained under
`results/proto-global-loop-bounds-20261010/`. Statistics-only output clarifies
this budget failure; it does not recover missing earlier named-function
checks or change WK's attribution requirements. Programs and budgets stayed
unchanged.

The [paired byte-counter prototype](../../experiments/proto/paired-byte-counter/README.md)
reproduced this distinction with a different stock budget: four u8 loops
retained exactly 8,388,607 bytes in 8-MiB level-one buffers and returned
ENOSPC while reporting an 8,193-jump sequence. Statistics-only re-loads of
only those four unchanged objects returned E2BIG, with identical processed
instruction/state counts, the same jump diagnostic and complete 196–261-byte
logs. This confirms the 8,192 pending-path limit before the million-instruction
budget; it does not recover the missing verbose prefixes. Both KVM rounds,
original return values and first-warning/terminal-error distinction are in
`results/proto-paired-byte-counter-20261010/` and the
[eight-row extract](../../experiments/proto/paired-byte-counter/results.csv).

On October 5 the [V form-origin report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/ABI-TYPE-PROPAGATION.md) retained early verbose guests that exhausted the 4-MiB log buffer or timed out while printing libbpf tables. Exact objects were retried at log level one with libbpf DEBUG output disabled; WARN/ERROR and verifier output remained. Raw `results/v-form-origin-20261005.tar.gz`. Later guests saved complete output in their guest filesystem and transferred it compressed; six corrupt transport blocks were replayed with printk retained separately. Saturation and transport errors were excluded from terminal rejection counts. Less verbosity reduces memory/time but can lose earlier named-function attribution; retaining compressed full output avoids flooding serial transport at orchestration effort. These are separate from verifier proof budgets and change neither program source nor stock acceptance policy. Check capacity, actual syscall outcome and complete case logs before calling a timeout or ENOSPC a semantic rejection.

U's [subtraction-loop differential](../../experiments/u-imports/subtraction-loops-20261010.md)
repeats this: the static execution wrapper returned ENOSPC with exactly
8,388,607 logged bytes and 10,322 processed instructions. Stock statistics-only
logging admitted it unchanged; the integrated wrapper subsequently admitted
at 10,318 processed instructions. This changes diagnostics only. The real
body's separate named-global verdict is retained with level-2 logging.
Raw: `results/u-subtraction-loops-20261010.tar.gz`, `execution-admission/`,
`execution-admission-stats/` and `integrated-canonical/`; its CSV retains the
failed and successful loads.

## Root cause

The V [type ABI regression checks](../../experiments/v-verifier/REGRESSIONS-20261010.md)
also found a rolling level-two buffer could lose an earlier named global
success while a later callee filled it. A diagnostic-only loader used the
stock `BPF_LOG_FIXED` flag (level `2 | 8`) at the same eight-MiB capacity to
retain the prefix. That establishes the named `regsafe`/`regs_exact` body
successes, not complete load success. The ACPI prefix still saturates before
admission; a statistics-only re-load of its unchanged object confirms the
million-instruction failure. Raw: `results/v-wk-regressions-20261010.tar.gz`.

The output buffer filled during verbose verification, independently of the instruction/state budgets.

## Options and trade-offs

Verbose logs preserve attribution but cost memory and can cause ENOSPC. A larger buffer or narrower log can suit a one-root performance control with setup effort; WK still requires all named global evidence. Do not raise verifier budgets or infer full load success from an earlier global success. Source semantics/performance measurements remain separate.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Record load errno and log capacity; distinguish buffer exhaustion from verifier rejection.

## Related lessons

The 2026-10-10 [guarded subtraction summary](guarded-subtraction-loops.md) keeps its independent body admission separate from the saturated execution-wrapper log. [Wrong saved-attempt selection](postprocessing-wrong-saved-attempt.md) owns the later host parser error; a saved-log selection fix changes no verifier outcome.

[global verification attribution](global-verification-attribution.md), [guest output attribution](guest-output-attribution.md).
