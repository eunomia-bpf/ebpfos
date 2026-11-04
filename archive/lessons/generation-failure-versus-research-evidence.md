# A failed review generator was treated as a weak design direction

Failure to obtain a generated design review is missing evidence about that direction, rather than evidence that the direction is weak. Conflating the two can silently discard an option before its compiler or OS obligations are examined.

## What happened

The [undated reconsideration committed July 18](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/12-合作者反驳后的重审-框架之争.md), admission of error 3, reports that a kernel branch-view perspective failed five structured-output retries in an earlier review workflow. The earlier conclusion called it weak and unimportant; the reconsideration explicitly retracts that attribution because no design analysis had been produced. The earlier doc10 workflow and raw retry transcripts are not retained in this package, so its precise generation failure remains undiagnosed. [3022791a](https://github.com/eunomia-bpf/ebpfos/commit/3022791a) committed the reconsideration with the rest of the review package; no precise drafting date is supplied.

## Root cause

The author identifies an inference from a tool’s output failure to the merit of the intended OS design. Nothing in the retained record connects the generator failure to that design’s implementability.

## Options and trade-offs

Recording the missing perspective preserves uncertainty at little effort. Retrying with a simpler output form or manually examining the concrete operations may recover useful analysis at review effort. Dropping a candidate can be reasonable for a declared time/resource budget, but that is a process decision rather than a technical refutation. Today a real compiler failure, stock rejection or differential mismatch can evaluate an implemented option; an absent review cannot substitute for those facts. No performance or Linux-fidelity conclusion followed from these retries.

## Decision and rule location

The attribution was withdrawn in the retained reconsideration; the underlying output failure remains unresolved. [AGENTS.md Safety invariant and Rule hygiene](../../AGENTS.md) owns honest failures and historical records; [Design Measurement](../../docs/design.md) owns actual compiler/admission evidence. This lesson introduces no requirement to add review agents or retry gates.

## Notice it early

Give every intended perspective a status distinguishing completed analysis, rejected hypothesis and unavailable output. Read the actual refusal/error before recording a technical verdict, and retain the failed output if it matters to the decision.
