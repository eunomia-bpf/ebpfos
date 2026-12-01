# A provider load mode rejected the calls its source required

Program type and image-specific load mode determine which callees are available. Source compilation or a result labelled stock does not establish that the measured provider uses an unchanged upstream execution contract.

## What happened

On 2026-10-01, 2fd155b3 retained `results/e3-provider-20261001T084437Z/`, rejected before instruction one with “eBPFOS provider programs cannot call kernel functions”. The later 557ca443 run on effect-scoped substrate kernel `3edb90a78` loaded V1 with seven L1 effect kfuncs at `results/e3-provider-20261001T091921Z/`. Its loader selected syscall, sleepable and `EBPFOS_BPF_F_COMPONENT`, activated the old policy interface and supplied seven BTF-ID relocations. Its printed `verifier=stock` label describes that substrate run; it is not evidence for an untouched upstream image or a completed source closure. No publication or live-object execution followed. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [later status](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/STATUS.md), [actual loader](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/provider-load.c).

## Root cause

The first provider’s required effect calls were disallowed by its measured mode/image. The later diagnostic changed the substrate contract and image; admission movement cannot be assigned to compiler lowering alone. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [later status](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/STATUS.md), [actual loader](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/provider-load.c).

## Options and trade-offs

Using registered native effects can unblock a historical bounded provider with modest registration work, but retains native locking, copying and waiting implementations and their boundary costs. Dropping required calls changes Linux behavior. Weakening verifier checks is excluded. Today’s solution compiles the real callee/runtime implementations and uses only policy-free single-instruction KOperations where required; stock type/context checking still decides admission. This requires more closure work, and no performance result was measured here. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [later status](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/STATUS.md), [actual loader](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/provider-load.c).

## Decision and rule location

The record kept the initial rejection and identified the later image. [Design Not part of the design](../../docs/design.md) retires native provider routes and service imports; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires real compiler/verifier identities and unchanged verifier semantics. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [later status](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/STATUS.md), [actual loader](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/provider-load.c).

## Notice it early

Record actual program type, flags, permitted callees and image before interpreting a load. Preserve the first rejected call; do not treat a diagnostic’s stock label as proof of unchanged image or execution context. [Whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md), [later status](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/STATUS.md), [actual loader](https://github.com/eunomia-bpf/ebpfos/blob/557ca443/experiments/e3-replace/provider-load.c).


## Historical provider-availability guest

The [October 5 archive review](../history/data/lk-provider-availability-20261005.tar.gz.md) retains Linux #1 built by Clang/LLD 18.1.3, guest libbpf v1.8, `LK_COMPONENT_FLAGS 1024` and `EBPFOS_COHORT_OWNER native_bindings=976`. The historical component-admit.c selects BPF_F_EBPFOS_COMPONENT through its L1 option. Its “stock admission” summary therefore does not establish an unchanged upstream image: [actual guest records](../history/data/lk-provider-availability-20261005.tar.gz.guest-verdict.csv) identify the retired component/native-binding substrate. The actual cputime_adjust load fails with scalar-versus-frame-pointer argument mismatch; no source body executes. Plans, equal objects and a guest diagnostic exit of zero do not replace that rejection. This is the same mode/image attribution trap, with no new verifier experiment.


## Scheduler native-call context, October15

P's [timed-entry context comparison/CSVs](../../experiments/p-asm-files/timed-entry-context-20261015.md)
finds two stock `arch_bpf_timed_may_goto` calls after verification in RT's
108-body graph. Its original bytecode helper list cannot describe these
post-verification fixups. They use initialized slots in the current BPF frame,
without a run-context frame. Recognizing this one stock internal target in
the cold eligibility scan allows all105 ABI-compatible entries in one
unpublished journal; other helpers, private-stack and ABI restrictions remain.
The same object and59-row authority table independently verify on both images.
The stock-loop family checks counter refresh and timed escape without removing
either check. Cold readiness is not activation or source execution. Raw:
`results/p-timed-entry-context-20261015/`.

The [PX2 same-object native-context prototype/CSVs](../experiments/proto/archive/native-abi/sched-native-context-subset/README.md) reuses RT's exact135-original ELF and image. Its previous sleepable syscall admission does not imply non-sleepable native replacement admission: the latter refuses ud2_terminal32777 before instruction analysis, with unchanged budgets. An explicitly selected88-original component loads at5,054 processed, every retained source bytecode extent unchanged. This is a smaller declared component, not a hidden error-path removal or a repair of the complete interface. Source globals remain their real typed Linux storage.85 cold ABI candidates become81 after discarded init sections are excluded; seven current stored-call cells do not establish81 published entries. No root/source execution or new timing is claimed. The complete L1 instruction context remains RT/P work.

The [October19 RQ2 bulk-initializer pilot](../experiments/eval/overhead/typed-bulk-initializers/analysis.md)
repeats the distinction at the actual native entry. Two successful syscall-body
admissions then refuse the terminal descriptor when the archived controller
uses FENTRY; workload success has zero active replacements. The same object
and authority bytes load under the committed REPLACE context, followed by four
separate native/compiled boots with real calls and equal admission decisions.
Read the consumed source archive, not the now-restored shared file, when
explaining that difference; retain the zero-active attempt without timing or
compiled-execution credit. No descriptor registration or verifier change is needed.
