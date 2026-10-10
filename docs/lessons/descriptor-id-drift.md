# Stale BTF IDs could bind the wrong KOperation

Numeric BTF function IDs are local to an image. Reusing a frozen object against a rebuilt image can resolve an old KOperation ID to a different function.

## What happened

The [unified round history](../history/m2-busybox-unified-rounds.md) and [M2 archive](../history/2026-10-10-m2-busybox-set-rounds.md) record `flush_tlb_one_user` carrying an old INVLPG ID 29797 that later named `cmp_mask`. One round’s wrong-descriptor raw admission was explicitly not a semantic gain; another rejected EINVAL before instruction verification. [U archive](../history/2026-10-10-u-imports-rounds.md) records 127 frozen objects with stale IDs after rebuilding registrations. These are October 2026 matching-image lessons.

The same failure was observed before October. On 2026-09-19 [e947950b](https://github.com/eunomia-bpf/ebpfos/commit/e947950b) records a rebuilt kernel turning old ID 23563 into bpf_dynptr_write instead of the intended KOperation. On 09-20 [68a16395](https://github.com/eunomia-bpf/ebpfos/commit/68a16395) found the request’s recorded kernel hash matched while its header still carried a stale ID naming a FUNC_PROTO. [4be1e33b](https://github.com/eunomia-bpf/ebpfos/commit/4be1e33b) found another stale ID that named a valid FUNC with the wrong semantics. Resolving the actual name/type and header-to-call binding addressed these observed defects; a matching identity label or merely any FUNC did not. Historical preflight audits do not authorize today’s retired provenance gate machinery.

The 2026-10-10 U control,
[6e1e4d20](https://github.com/eunomia-bpf/ebpfos/commit/6e1e4d20),
also separates missing image descriptors from an
unimplemented lowering. WK's canonical image lacks the frame descriptors;
104 frozen rows stop at RETURNADDR. With the same frozen passes and clean
L1 image #32 (`c8da94d59`, canonical configuration), three core bodies emit.
Four-vCPU KVM resolves actual descriptor IDs 28053/28022, admits and executes
both scalar observations, and rejects both attempted dereferences. JIT output
contains the specified MOV instructions. Raw: `results/u-frame-image-20261010.tar.gz`.
This is neither source-PC equality nor a WK admission gain; selecting this
image requires fresh bindings and compilation, not reuse of canonical objects.

On 2026-10-10 P compiled the BTC family against its new L1 BTF but accidentally selected the canonical image for eBPF execution. Stock KVM rejected `kernel btf_id 32672 is not a function` before executing any case. Selecting the matching L1 image passed 1,024 separate native/eBPF pairs; the native oracle stayed in canonical Linux. Raw failed and corrected logs remain in `results/p-btc-20261010/differential-image-mismatch/` and `differential/`, summarized in the [P CSV](../../experiments/p-asm-files/btc-20261010.csv). A correct compilation BTF does not select the execution image automatically.

The September 8 [per-CPU store review](https://github.com/eunomia-bpf/ebpfos/blob/f46c9103/results/canonical-percpu-store-execution-20260908/review.md) already exposed configuration-bound kfunc IDs: v62 used the networking-enabled diagnostic kernel and failed at zero processed instructions because a changed BTF ID was not the registered KOperation. The request rebuilt for the matching compiler kernel in v63 progressed to the actual scalar current-task rejection after 472 instructions. Raw adjacent results/upstream-jit-busybox-compiler-20260908-percpu-writes-v62/ and -v63/ are distinct attempts. Resolving the actual interface against the booted configuration preserves its identity; numeric ID reuse cannot grant a call or justify a new redundant product gate.

## Root cause

Inference: numeric identity was treated as a stable API across image changes. Type/prototype and actual descriptor binding were the relevant semantics.

## Options and trade-offs

Frozen numeric IDs are cheap within an unchanged image but invalid across rebuilds. Resolving descriptors through actual BTF/name/prototype at compiler preparation costs orchestration and can expose missing operations honestly. A checksum-only label cannot repair the wrong binding. This check catches an observed semantic bug and fits P1/P4; it must not become a redundant runtime provenance gate or a performance claim.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) requires actual identities; [design P4 and KOperations](../design.md) require the emitted operation’s semantics to match its proof.

## Notice it early

On an image change, inspect every actual KOperation descriptor and ABI before reusing objects. Keep raw loader admission distinct from validated source meaning.

## Related lessons

[changed vmlinux](changed-vmlinux.md), [measurement identity drift](measurement-identity-drift.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
