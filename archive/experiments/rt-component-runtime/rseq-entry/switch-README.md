# Switching the original BusyBox rseq entry

Compiled C now publishes a second compiled version of the original
`__x64_sys_rseq` entry and waits for callbacks using the previous version to
finish. Eight switches run during real BusyBox copy/compare workloads in KVM.
A separate native Linux guest produces identical results for 512 explicit
syscalls and all eight workloads. All eight deliberately held callbacks keep
one version, while new-version calls complete before the held callback returns.
Forty refused updates leave the binding journal unchanged.

The component remains the RSEQ-disabled Linux stub selected in the
[first-entry step](README.md), WK original ID3894. Both versions retain its
unchanged `-ENOSYS` body. The separately compiled original is a direct BPF
subprogram call, independently checked by the verifier. The existing tracing
interface suppresses the native body for this checked nonzero return domain;
this is not a general replacement interface for successful or void entries.

`runtime/link/compiled/tracing.c` owns the publication journal. Existing
`BPF_LINK_UPDATE` gains a generic synchronous operation for non-sleepable
native tracing links in L1. The operation reuses the existing trampoline
builder and retirement machinery. It changes neither verifier semantics nor
JIT analysis and adds no KOperation, native function binding or whole-image
eBPF batch. A source callback keeps its original direct call throughout.

Publication is observed after a median 2.052 ms; synchronous update returns
after a median 258.813 ms, including the deliberately held callback and grace
periods. Instrumented ordinary syscall medians are 180 ns native and 190 ns
compiled. These include clocks, an observer and test counters and do not
isolate the cost of switching support.

[Analysis](switch-analysis.md), [65 checks](switch-checks.csv),
[switches](switch-switches.csv), [timings](switch-timings.csv),
[counts](switch-counts.csv), [refusals](switch-refusals.csv),
[operations](switch-operations.csv), [differential cases](switch-cases.csv),
[ordinary samples](switch-ordinary.csv), [program sizes](switch-programs.csv),
[verdicts](switch-verdict.csv), [loading regression](switch-loading-regression.csv),
[all attempts](switch-attempts.csv).

```sh
python3 archive/experiments/rt-component-runtime/rseq-entry/run_switch.py \
  --out results/NEW-RSEQ-SWITCH
python3 archive/experiments/rt-component-runtime/rseq-entry/extract_switch.py \
  --run results/NEW-RSEQ-SWITCH \
  --out archive/experiments/rt-component-runtime/rseq-entry
```

The runner reads the retained new image in place. To relink its two changed
native tracing objects into retained native Linux objects, use a new build and
raw directory, and an available BTF encoder:

```sh
python3 archive/experiments/rt-component-runtime/rseq-entry/build_switch_image.py \
  --build .build/NEW-RSEQ-IMAGE --out results/NEW-RSEQ-IMAGE \
  --pahole .build/v-native-register-packets-20261014/pahole-build/pahole
```

The image builder preserves the executed thin-link recipe. Canonical IR, BTF
and images are never copied. Python only prepares, orchestrates and reports;
the publication journal and loader execute as verified eBPF. Native Linux runs
separately as the differential oracle.

The next runtime work is a stateful group of admitted BusyBox functions with
complete caller, type and registration discovery. This one-entry code switch
adds no new WK admission or share toward the 80% denominator. Both versions
remain loaded through the trials; physical unloading, general source effects,
all-user layout migration and rollback remain separate obligations.
