# Host BPF setup failed before verifier admission

A host compiler can complete request checks and still fail when it first creates a BPF map. That is a setup failure on the host kernel and privilege context, not a verdict from the intended guest verifier or evidence that the compiled Linux program executed. [September 30 report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/results/successor-gate-ab7bbbc2b-bridge-20260930/README.txt).

## What happened

The handoff headed September 6 was first committed on September 18 in [cf040f1d](https://github.com/eunomia-bpf/ebpfos/commit/cf040f1d725d3a4acef49be2a1a8b81c91d4e1cb). Its [whole initial snapshot](https://github.com/eunomia-bpf/ebpfos/blob/cf040f1d725d3a4acef49be2a1a8b81c91d4e1cb/docs/tmp/20260906-continuation-state.md) reports host 32 MiB arena creation returning EPERM without CAP_BPF, and directs admission to the KVM compiler guest. The document supplies no separate raw path for that host probe; the collection uses its retained commit date rather than assigning the heading's date to an independently dated run.

The whole [September 30 bridge report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/results/successor-gate-ab7bbbc2b-bridge-20260930/README.txt) records recurrence on host Linux 6.8.0-124-generic, without CAP_SYS_ADMIN/CAP_BPF: static request validation reached arena-map creation, which returned EPERM. Its retained [compiler log](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/results/successor-gate-ab7bbbc2b-bridge-20260930/compiler.stdout.log) contains phase=arena-map errno=1 log=none. The report also attributes EACCES to a fixed-address mmap probe and states no five-level paging. This review read those complete text records; it did not rerun the probes or load the binary request. The intended BPF_ARENA-capable ab7bbbc2b guest was still the next step, not a completed stock/KVM result.

## Root cause

The live compiler uses the executing kernel's BPF APIs. Compiling against another kernel's headers or knowing its BTF IDs does not grant host capabilities or make its arena facility available. EPERM alone cannot distinguish all privilege, policy and feature causes; the capability/configuration diagnosis is the report's attribution, not a new independent host audit. [Report and actual failure phase](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/results/successor-gate-ab7bbbc2b-bridge-20260930/README.txt).

## Options and trade-offs

Host-only generation and static request checks are fast diagnostics but stop before actual admission. Running the matching real KVM guest adds boot, memory and toolchain effort while reaching the intended kernel API; the old guest's modified verifier must still be named honestly. Requesting host privileges or changing its kernel involves infrastructure work and would still measure that host, with no automatic Linux-fidelity or stock credit. Treating setup refusal as a semantic rejection misdirects compiler repairs. None of these setup choices proves original behavior or performance. Today's [Design Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) require the actual stock-verifier subject and real execution scope.

## Decision and rule location

The historical handoff and September 30 report retained host failure as diagnostic and directed the next admission attempt to KVM. They do not establish that it later passed within this era. The arena route is retired; current [AGENTS.md](../../AGENTS.md) owns real-run evidence without requiring new host privilege gates. [Recorded next step](https://github.com/eunomia-bpf/ebpfos/commit/e40a3a1).

The [October 1 removal](https://github.com/eunomia-bpf/ebpfos/commit/6c54c86127220040998dd9c4a6e83c1cac71313b) removed the successor packer/compiler execution route before this collection can credit the September 30 proposed guest follow-up. This lesson records the inherited setup failure at retirement, not an October 1 host or guest run. The [September 30 bridge report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1f484f5857d094eb166edfbf06f835a1fd/results/successor-gate-ab7bbbc2b-bridge-20260930/README.txt) and its [one-line failure](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1f484f5857d094eb166edfbf06f835a1fd/results/successor-gate-ab7bbbc2b-bridge-20260930/compiler.stdout.log) remain the evidence: request validation passed on the host, program admission was unobserved. Current real-run requirements live in [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence); no extra capability gate or host-kernel change is required by this history.

## Notice it early

Identify the first live BPF syscall and its actual executing kernel. Preserve its phase and errno separately from generation checks and verifier logs; no verifier log at map creation means no program-verification verdict was obtained. Compare guest and host capabilities/configuration only when an observed setup failure requires it. [Retained one-line failure](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/results/successor-gate-ab7bbbc2b-bridge-20260930/compiler.stdout.log).
