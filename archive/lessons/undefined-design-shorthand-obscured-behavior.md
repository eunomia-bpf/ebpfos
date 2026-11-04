# Undefined design shorthand obscured the actual behavior

Internal workload labels and compressed design terms can conceal which operation, object or correctness condition a statement means. Using a term before its definition also makes superficially consistent sentences imply different contracts.

## What happened

The 2026-07-10 [terminology review](https://github.com/eunomia-bpf/ebpfos/blob/54e1e038/docs/tmp/2026-07-10-iter-refine-writing-round-8-terminology-claim-tone.md) found W4 and in-model slice used before explanation and makes one lookup/readdir decision implying one global decision rather than one function invoked for each event. It named the actual source workload and clarified per-event invocation. The [July 12 review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/2026-07-12-iter-refine-writing-round-8-terminology-claim-tone.md) found mechanism sufficiency, boundary value and same-oracle before definition, overloaded component and drifting baseline terms; it supplied definitions and named the comparison roles. These were documentation repairs, with no kernel/ABI implementation change or new execution.

## Root cause

The documents assumed readers already knew the project’s internal vocabulary. The reviews directly identify both missing definitions and a changed invocation meaning.

## Options and trade-offs

Defining a useful repeated term once can shorten the design without losing its precise contract. Naming actual lookup events, objects, owners and compared observations is clearer for short explanations, at some extra words. Replacing every concept with a new abbreviation reduces text length but increases ambiguity and maintenance. Compiler and OS terms must retain distinctions among source behavior, pointer authority, stock admission and workload execution; a label cannot prove any of them. No performance result follows from prose cleanup.

## Decision and rule location

The historical prose was clarified. [Design](../../docs/design.md) owns today’s compiler and OS architecture; [AGENTS.md Rule hygiene and Safety invariant](../../AGENTS.md) owns one rule location and accurate claims. This is a recurring communication problem, not a reason to add a new policy or glossary gate.

## Notice it early

Read the first use without assuming project context. Replace ambiguous pronouns and labels with the actual function, object, event and outcome; check that one function does not accidentally become one invocation.
