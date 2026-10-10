# Donor publication did not establish a zero-C kernel

Publishing new code or continuing briefly after a donor cut does not show that all CPUs, live objects, hardware entries and future loads are independent of native Linux.

## What happened

The [June–September phase record](../history/2026-06-to-09-phases.md) traces the 2026-08-21–26 tiny-target and four-CPU publication work: commit `5f98933`, raw `results/selfhost-successor-publication-authoritative-20260825a/`, reported `execution_ready=0`; `c4dd078` recorded bounded nolibc continuation. The [zero-C donor architecture](../history/before-end-state/zero-c-architecture.md) required retirement of native text/data and hardware roots. The [core design study](../history/before-end-state/core-design.md) explicitly marked donor-assisted verifier/JIT service, CR3, interrupt and scheduler ownership, and self-hosting as assumptions. BusyBox success was absent in the [successor retrospective](../history/successor-retrospective.md).

The phase distinction was corrected explicitly on 2026-09-05 by [e96c11e9](https://github.com/eunomia-bpf/ebpfos/commit/e96c11e9e2c111846162500134dd38dac93c4c19). The previous TODO expected compiler-gate `status=pass` plus an echo; the replacement states that the upstream-JIT gate's `status=completed` and artifact are compiler-only. The BusyBox oracle instead requires actual guest UART `EBPFOS`, continued execution after `exit_group`, and the BusyBox publication-monitor result supported by serial output and `busybox-oracle.json`. It also corrects an allegedly absent local session log to a retained path. These are documentation/evidence-scope repairs, not a new application success. [Whole TODO correction](https://github.com/eunomia-bpf/ebpfos/commit/e96c11e9e2c111846162500134dd38dac93c4c19).

On September 6 [31a02971](https://github.com/eunomia-bpf/ebpfos/commit/31a02971f3de6de267b7396d7496ba24f651022a) changed the publication shell's oracle branch: with BusyBox echo selected, it requires `EBPFOS_SELFHOST_SUCCESSOR_BUSYBOX_ECHO_KVM_PASS` and the BusyBox oracle file; otherwise it requires the generic publication marker/file. The evidence branch reports BusyBox exec/exit survival only for the former and canonical post-publication execution/application migration for the latter. It still records `execution_ready=0`. The patch supplies no new passing serial/monitor dataset. Its broad shared stage markers therefore retain their historical stage scope rather than becoming evidence that BusyBox or the complete kernel ran. [Whole runner patch](https://github.com/eunomia-bpf/ebpfos/commit/31a02971f3de6de267b7396d7496ba24f651022a).

The complete September 23 [9dee93c4 build patch](https://github.com/eunomia-bpf/ebpfos/commit/9dee93c495a0f58c8415aa6a43ed0115d20f0559) records a concrete missing integration: the role set and continuation manifest existed, but Make passed no JIT artifact into runtime placement, so the old root still ran through its private executor. It wires one export and explicitly refuses a larger set. The following [d31f1e3f patch](https://github.com/eunomia-bpf/ebpfos/commit/d31f1e3f7b147c794e5ba938cd932351866e3413) places every member in a separate RX segment and reports the real kswapd placement still non-enterable, with two unbound operands and one uninstalled fault fixup. Its committed multi-member fixture checks distinct bases, original alignment and blocked-entry accounting. Neither commit supplies a new KVM execution or a BusyBox result. Inference: a complete publication inventory did not imply the image contained executable dependencies, and placement did not imply those dependencies were ready.

## Root cause

Inference from those explicit assumptions: the publication protocol was tested before its complete execution graph and hardware ownership were established. A donor compiler service is still an external dependency even if it owns no syscall path.

The repair separates compiler completion, code publication and application execution. Inference: the old TODO conflated different consumers' status conventions and artifacts, while a generic publication oracle could not answer the selected BusyBox question. A retained log path can support an attributed host result, but only the workload's actual guest output and post-exit observations address its execution contract. [TODO correction](https://github.com/eunomia-bpf/ebpfos/commit/e96c11e9e2c111846162500134dd38dac93c4c19), [oracle selection](https://github.com/eunomia-bpf/ebpfos/commit/31a02971f3de6de267b7396d7496ba24f651022a).

## Options and trade-offs

A donor can cheaply bootstrap experiments and retain native fidelity, but ongoing native execution fails the all-eBPF end state and introduces lifetime obligations. A private successor executor gives control over handoff but violates the stock verifier/JIT architecture. A one-time loader followed by compiled runtime, verifier and JIT fits design P1/P8; it requires substantially more compilation and bootstrap work, and its performance is still an experimental question.

Matching the selected workload's actual monitor/output is a small reporting repair that catches this concrete phase confusion. It adds orchestration effort without changing Linux code or stock verification. A generic publication control remains useful for publication; real BusyBox needs the compiled closure, hardware/context ownership and actual execution, substantially more work than producing an artifact. Neither marker nor a changed shell predicate measures runtime performance. The old donor/private runtime is retired; today's separate native oracle and all-eBPF kernel milestone live in [design Measurement/Bootstrap](../design.md). [Historical choices](https://github.com/eunomia-bpf/ebpfos/commit/e96c11e9e2c111846162500134dd38dac93c4c19), [runner repair](https://github.com/eunomia-bpf/ebpfos/commit/31a02971f3de6de267b7396d7496ba24f651022a).

Refusing a multi-member set until every member can be placed protects the actual missing-code limitation at reduced experimental coverage. Separate placements simplify each export's alignment, internal relative calls and fault state at extra padding; the [d31f1e3f commit](https://github.com/eunomia-bpf/ebpfos/commit/d31f1e3f7b147c794e5ba938cd932351866e3413) asserts that shared packing would break these, but its fixture only checks independent placement. Inference: it demonstrates this chosen layout, not impossibility of a correctly rebound shared layout or a measured packing cost. Today's [Design Bootstrap/Compilation](../design.md) requires actual stock-JIT compiled components and their complete runtime closure; [AGENTS.md](../../AGENTS.md#safety-invariant) forbids reintroducing this private executor and transplanted-code cache route.

## Decision and rule location

[Design Bootstrap](../design.md) permits a loader that stops running after handoff. The runtime, verifier and JIT thereafter are compiled components; [AGENTS.md](../../AGENTS.md) excludes a project-specific interpreter, JIT or code cache.

The historical runner used the workload-specific branch but remained execution-unready; this audit credits no new BusyBox PASS. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own the current distinction between compilation, stock admission, closure completeness and kernel/application execution. The full compiled boot/application obligation remains **open**. [Recorded phase-specific decision](https://github.com/eunomia-bpf/ebpfos/commit/31a02971f3de6de267b7396d7496ba24f651022a).

## Notice it early

Follow every entry, callback, CPU PC/SP, device root and future component-load dependency. Report bounded continuation and publication separately from a kernel that boots and runs BusyBox.

Trace a status word to the program that emits it and the phase it completed. Compare compiler artifacts, publication monitor samples, actual BusyBox UART output and survival after the application's exit. Keep generic publication and selected workload verdicts separate even when both evidence files share stage markers. These are proposed detection steps derived from the repairs, not a fresh workload test. [Actual TODO correction](https://github.com/eunomia-bpf/ebpfos/commit/e96c11e9e2c111846162500134dd38dac93c4c19), [shell oracle branch](https://github.com/eunomia-bpf/ebpfos/commit/31a02971f3de6de267b7396d7496ba24f651022a).

## Related lessons

[successor verifier frontier](successor-verifier-frontier.md), [native imports](native-imports.md), [switching proof scope](switching-proof-scope.md).
