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

The October 5 [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md) distinguishes the earlier wrong-operation admission from the later cmp_mask rejection. Producer d93 encoded INVLPG 29797 and compiler_barrier 29794; the rebuilt 6566 image used INVLPG 29800 and compiler_barrier 29797. Loading the unchanged flush_tlb_one_user object on 6566 returned LOAD_RESULT 0 after eight verifier instructions, but its old INVLPG operand now selected compiler_barrier. No provider was bound or executed. The [whole a306 update at fb16b8db](https://github.com/eunomia-bpf/ebpfos/blob/fb16b8db9b850bcd6164b7b70350175e08f45bbf/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md) identifies a306's old 29797 as cmp_mask, with EINVAL and zero processed instructions. Raw: results/m2-repin-6566-20261005/current/ and results/m2-repin-a306-20261005/current/flush_tlb_one_user.log. These are different rebuilt images and different outcomes, not one wrong operation accepted and later executed. The [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md) retains another unchanged 758-object comparison: 983 and c775 each admitted nineteen, while all 26 operation-permission first failures became nonfunction-BTF failures. Objects still encoded instrumented a306 IDs 33675/33672/33674 against c775's 33032/33029/33031. Raw: results/m2-repin-c775-20261005.tar.gz, including descriptor-movement.json. Equal totals did not establish stable bindings or improved permissions.

## Root cause

Inference: numeric identity was treated as a stable API across image changes. Type/prototype and actual descriptor binding were the relevant semantics.

The actual inventories explain the semantic failure: a valid registered function at the old integer was a different operation. Later integer reuse named another function or a nonfunction record. Stock rejection or acceptance checked the bytes and bindings it received, without establishing that the producer intended that instruction. No verifier weakening or executed wrong-operation behavior is asserted. [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole a306 update at fb16b8db](https://github.com/eunomia-bpf/ebpfos/blob/fb16b8db9b850bcd6164b7b70350175e08f45bbf/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

## Options and trade-offs

Frozen numeric IDs are cheap within an unchanged image but invalid across rebuilds. Resolving descriptors through actual BTF/name/prototype at compiler preparation costs orchestration and can expose missing operations honestly. A checksum-only label cannot repair the wrong binding. This check catches an observed semantic bug and fits P1/P4; it must not become a redundant runtime provenance gate or a performance claim.

Reloading old bytes cheaply measures compatibility diagnostics but may test a different instruction or fail before body verification. Regenerating the small operation inventory and compiling against the final instrumented image costs preparation/codegen work and preserves actual Linux instruction semantics without copying canonical images. Patching ELF operands after compilation would lose that source-to-operation correspondence and is outside today's compiler path. A name/count label alone cannot repair the binding. These controls measured no runtime cost; permission changes and numeric drift must remain distinct under [Design KOperations and Measurement](../design.md). [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

## Decision and rule location

WK's prepared stock/L1 workflow now freezes the compiler artifacts but
recompiles each arm against its matching descriptor BTF/image. Both original
verdicts and named gains/losses are retained; the image delta includes other
L1 changes and is not isolated typed-store attribution. The [comparison
host control/CSV](../history/wk-runs/wk-20261010T073245Z-kernel-comparison-controls.md)
records 99 passing host tests and a refusal to label the actual two stock
rounds as a stock/L1 pair. U's rule and decisive control were still unfinished
at that observation; this is prepared orchestration, not new KVM admission.

[AGENTS.md](../../AGENTS.md) requires actual identities; [design P4 and KOperations](../design.md) require the emitted operation’s semantics to match its proof.

The reports excluded the +1 raw admission from source/compiler/composition gains and required fresh compilation with the executed image's descriptors before composition. [Design KOperations and Compilation](../design.md) owns operation semantics, while [AGENTS.md](../../AGENTS.md) owns honest identities and failures. This addresses the observed wrong binding without adding a redundant product gate. [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

## Notice it early

On an image change, inspect every actual KOperation descriptor and ABI before reusing objects. Keep raw loader admission distinct from validated source meaning.

Compare the operation name/prototype behind the actual encoded number on both images, including the final instrumented runtime. Keep zero-instruction metadata failures and same-count outcome exchanges visible before describing permission or semantic progress. [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole a306 update at fb16b8db](https://github.com/eunomia-bpf/ebpfos/blob/fb16b8db9b850bcd6164b7b70350175e08f45bbf/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

## Related lessons

[changed vmlinux](changed-vmlinux.md), [measurement identity drift](measurement-identity-drift.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
