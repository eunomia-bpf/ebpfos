# A generated entry section did not identify a loadable BPF program

An ELF containing source instructions is not necessarily a program the loader can submit. The generated `syscall/ebpfos_component_call` section was unrecognized by the guest's libbpf, leaving the entry without a BPF program type before stock verification. [October 2 report](https://github.com/eunomia-bpf/ebpfos/blob/8a4514957e191d49ca04ccd87082fb578e079029/archive/experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md), [retained loader diagnostics](../history/data/u-imports-typed-entry-20261002.tar.gz.diagnostics.csv).

## What happened

The October 12 [scheduler-clock prototype](../../experiments/proto/archive/loops/sched-clock-verified-steps/analysis.md)
emits a generated record adapter cloned from `native_sched_clock`.
Its inherited `.noinstr.text` is still a native function section, not a
libbpf BPF subprogram section: the guest reports `bad call relo against
'clock_step' in section '.noinstr.text'`, return -4005, before any verifier
analysis. Moving only the generated adapter to `.text` lets stock checking
reach the actual body. The original native section stays intact. A later
diagnostic-reader rejection remains separate; the final fixture admits both
returning forms and matches 3,304 native-recorded comparisons. This does not
establish the original kernel no-instrumentation context or a typed GS import.
[Attempts CSV](../../experiments/proto/archive/loops/sched-clock-verified-steps/attempts.csv)
retains raw `results/proto-sched-clock-verified-steps-20261012-02/` through
`-04/`, including the loader's empty verifier logs.

On October 2 at 04:04 UTC, [8a451495](https://github.com/eunomia-bpf/ebpfos/commit/8a4514957e191d49ca04ccd87082fb578e079029) recorded the typed file-entry trial. The earlier three-object package had no submitted program: `bad_file_open` was an untyped `.text` entry, and the debugfs/tracefs objects contained maps only. Compiling the source read/write callbacks and frame wrappers supplied entries, but libbpf reported the generated section unrecognized and the program type missing. Raw: `results/u-imports-guest-c-kvm-20261002/guest.log` and `results/u-imports-typed-entry-20261002/kvm/guest.log`. [Whole trial report](https://github.com/eunomia-bpf/ebpfos/blob/8a4514957e191d49ca04ccd87082fb578e079029/archive/experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md).

Diagnostic objects used the supported `syscall` section with the same source methods and frame code. Four-vCPU KVM on Linux `7.1.8-00193-g72237ebe70b9-dirty`, built with Clang/LLD 18.1.3, admitted the debugfs and tracefs read/write adapters after 51 processed instructions each. Neither was called or installed as a native method; external `noop_llseek` and the unpublished open adapter stayed outside the package. P's source BTF and the later guest image differed, so no layout-identity or complete replacement claim follows. Raw: `results/u-imports-typed-entry-20261002/kvm/guest-syscall.log`. [Original scope](https://github.com/eunomia-bpf/ebpfos/blob/8a4514957e191d49ca04ccd87082fb578e079029/archive/experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md), [recovered analysis and both attempts](../history/data/u-imports-typed-entry-20261002.tar.gz.md).

## Root cause

The compiler's generated entry label was outside the section vocabulary recognized by the actual loader. Instructions, maps and an entry-like name did not establish a program type. Inference: the generated section convention had been assumed to transfer to that guest's libbpf. This is a loader setup failure, distinct from a verifier rejection of an otherwise submitted program. [Missing-type diagnostics and corrected loads](../history/data/u-imports-typed-entry-20261002.tar.gz.diagnostics.csv).

## Options and trade-offs

Using a section supported by the actual loader is a small emission-metadata change and lets existing stock checking examine the real program. Guessing another program kind may change the legal context or helper contract; its type must match the intended entry. Adding private loader recognition would cost another maintained interface and would still need to map to a real supported kernel program type. Neither approach establishes missing source callbacks, state ownership or lifetime. The historical section repair changed no BPF instruction or verifier rule, and measured no runtime-performance effect. [Recorded repair and limits](https://github.com/eunomia-bpf/ebpfos/blob/8a4514957e191d49ca04ccd87082fb578e079029/archive/experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md).

Today's C++ emission and libbpf loading must agree on actual typed entries and their execution context under [Design Compilation, Verification and Loading and linking](../../docs/design.md). Recreating the retired native file-frame route would reduce prototype work while violating complete compiled ownership. Suppressing the loader error or counting a map-only object as admitted would conceal the observed defect; compiling the actual caller/callback closure costs more effort but preserves Linux's interface. [Current architecture and honest evidence](../../CONTRIBUTING.md), [historical package boundary](../history/data/u-imports-typed-entry-20261002.tar.gz.md).

## Decision and rule location

The trial used the existing `syscall` section for diagnostic submission and retained the failed original attempt. Today's [design](../../docs/design.md) owns compiler-emitted entries and real program contexts; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest load/execution claims. The observed section mismatch was repaired in the two-adapter trial. Complete source/runtime layout agreement, compiled file-method closure and execution remain **open**; no native coexistence route is restored. [Trial decision](https://github.com/eunomia-bpf/ebpfos/blob/8a4514957e191d49ca04ccd87082fb578e079029/archive/experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md).

## Notice it early

Inspect which programs libbpf discovers and their actual program types before a cohort load. Keep ordinary `.text` subprograms, map-only objects, unrecognized entries and valid submitted programs separate. Preserve loader diagnostics and the later stock verdict; `F_GUEST_END` or a carrier exit only says the harness finished. [Both saved attempts and outcomes](../history/data/u-imports-typed-entry-20261002.tar.gz.diagnostics.csv), [source package scope](https://github.com/eunomia-bpf/ebpfos/blob/8a4514957e191d49ca04ccd87082fb578e079029/archive/experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md).

## A loop helper inherited a tracing entry section, October 14

The [RT native-import candidate/CSVs](../archive/experiments/rt-component-runtime/native-entry/random-analysis.md) encounters the same section boundary after loop outlining. A generated rt_random_after.bounded.step retains fexit/randomize_page; libbpf refuses its relocation before checking the observer. The product C++ context packager now moves defined non-root functions with inherited sections to .text, preserves declared program roots, and leaves native .ksyms declarations intact. The focused regression fails with the old packager on the member section and passes with the repair, alongside existing reader/type/pointer checks. Actual native observers then load and run in KVM; the five live BusyBox groups also pass with the repaired packager.

Raw results/rt-busybox-random-20261014-01/ retains the original loader failure; -07/ retains the successful section repair and later native-import context refusals. Recognized sections let checking reach the intended body; they do not supply an execution-context contract or establish admission of a replacement entry. No verifier rule changes.

The [October21 pipe/BTF batch](../experiments/rt-live/pipe-trace-batches-20261021/analysis.md) retains a native diagnostic refusal: a raw tracepoint program cannot call bpf_btf_find_by_name_kind. The query now uses the supported syscall program type and its normal zero-repeat test-run interface; vmlinux lookup returns a type ID with no module descriptor. The corrected pair matches 50 lookups per execution. This repairs the fixture context, changes no verifier rule and establishes no calls to the newly published BTF body: its sampled entry count remains zero. The initial native-only boot stays separate from the passing native/compiled pair.
