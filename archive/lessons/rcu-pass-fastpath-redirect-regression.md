# A PASS fast path made real redirects slower

Optimizing the no-change policy path can add duplicate work to the path that actually redirects. Improvement in a control does not imply improvement in the claimed workload.

## What happened

The 2026-06-15 [RCU fast-path report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-rcu-pass-fastpath-negative-result.md) records two real KVM trials. Running policy during RCU lookup then restarting REDIRECT in reference walk improved the maximum PASS/native batch-p99 ratio from 1.71 to 1.48, while policy/native worsened from 1.77 to 2.49. Reusing the decision through try_to_unlazy improved PASS to 1.38 but policy remained 2.43. Both attempts were withdrawn. Raw `results/phase1/20260615T-kvm-bench-rcu-pass-batch64-v1/` and `...rcu-redirect-unlazy-batch64-v1/`. The report identifies duplicate policy execution as a likely cause, not a proven attribution.

The same day’s [context-initialization split](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-ctx-init-split-poc-implementation.md) supplied another mixed outcome: zeroed name/output tails and UAPI fields were preserved while full-context memset was split. The maximum PASS/native batch-tail ratio fell to 1.0946, but maximum policy/native was 1.8124 and minimum policy/FUSE speedup was 1.6385. Raw: `results/phase1/20260615T-kvm-bench-ctx-init-split-batch64-v1/` and `results/eval-osdi/paper/20260615T-eval-comparison-ctx-init-split-batch64-v1/b2-performance/`. It was retained only as a possible low-risk cleanup, without full remediation credit. The report interprets context setup as part of residual cost; these comparisons do not isolate a universal cost or establish a causal redirect regression from this single change.

The July 27 [RCU decision record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-rcu-decision-implementation.md) adds a semantic reason to avoid replay: a decision program may update a map or emit an event. Repeating it after fallback changes observable behavior even when the eventual selected path is identical. The repaired route made the decision once at that hook point, validated the action, and attempted unlazy before applying it; failed unlazy returned ECHILD without using invalid nameidata. This source-specific decision placement is not a universal exactly-once guarantee for every Linux retry or stock BPF program.

## Root cause

Inference: the first optimization reduced RCU downgrade cost for PASS while potentially running BPF twice for REDIRECT; the second trial still had other dominant costs.

## Options and trade-offs

Keeping the original path costs more on PASS but avoids the demonstrated workload regression. Decision reuse requires correct RCU lifetime and retry semantics, plus paired tests of real policies. Merely improving the control or changing a threshold is insufficient. Current compiled Linux must preserve the complete retry/context protocol under the stock verifier; no general compiler speedup follows.

## Decision and rule location

The namei_ext route was retired. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) require evidence for the operation actually measured; these historical numbers do not establish present compiler performance.

## Notice it early

Count decisions and retries on PASS and REDIRECT separately. Compare all affected real workloads, with the same sampling method and raw failures retained.
