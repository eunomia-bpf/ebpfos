# Shared thread defaults were mistaken for an impossible mount view

A default shared mount namespace does not establish that two threads can never obtain different mount views. An absolute impossibility claim can exclude a valid Linux comparison before its privilege and filesystem-state requirements are examined.

## What happened

The June 26 [technical introduction](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/01-namei_ext-技术系统介绍与背景.md) repeatedly said mount-based per-thread views were structurally impossible. The [July 8 explanation and July 10 correction](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/20-通俗解释-FaaS与三重点与BranchFS与agent定位.md) explicitly withdrew that statement after a reported Linux 5.15 probe: a privileged thread obtained a private mount view; an unprivileged setup prepared before multithreading also succeeded. The [July 11 concern record](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/25-给合作者-当前仓库方向技术担忧清单-2026-07-11.md), section on thread views, repeated the correction and separated mount-table copying, global locking and loss of shared filesystem state from impossibility. These are historical author-reported host probes; the retained review supplies no raw result path or complete reproduction source for them, and this lane ran no new probe. [3022791a](https://github.com/eunomia-bpf/ebpfos/commit/3022791a) committed the review package on July 18.

## Root cause

Inference: the reviews promoted the usual shared thread setup into an invariant across all legal namespace operations. Privilege, setup order and the separate shared cwd/root state were omitted from the original premise.

## Options and trade-offs

Keeping a shared namespace is simple and preserves shared cwd/root behavior. A private thread mount view requires the relevant Linux permissions and filesystem-state arrangement, and can add copying and mount-management cost; the archived correction does not establish a universal cost. Per-task selection avoids some setup at policy/runtime effort but changes the mechanism and needs its own semantic argument. A valid existing alternative need not be fastest to refute impossibility. Today compiling the actual Linux namespace and task operations preserves these distinctions; stock admission of one program proves no competitor impossible.

## Decision and rule location

The historical capability claim was withdrawn; its proposed cost advantage remained a measurement question. [Design P4/P7/P10](../../docs/design.md) owns faithful task/namespace behavior and context-specific views; [AGENTS.md Execution evidence](../../AGENTS.md) owns the host/KVM distinction. The old pathname hook is retired.

## Notice it early

Write down sharing flags, privileges, user-namespace preparation and the exact operation. Try the smallest permitted counterexample before claiming no Linux mechanism can express a view; retain source and actual errors.
