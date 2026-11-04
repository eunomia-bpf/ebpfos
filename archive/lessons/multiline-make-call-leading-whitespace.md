# Multiline Make arguments gained leading whitespace

A multiline Make call can pass indentation as literal argument bytes. A shared runner may then render a directory or executable path that differs from the intended pathname.

## What happened

The July 29 [external-inventory helper](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-external-inventory-capture-helper.md) records an independent review finding leading whitespace in directory and bpftool arguments. The repair applied Make strip to all three helper arguments and expanded an indented call in a regression test to check the exact command. Rendered guest shell syntax and shared host tests passed. This was a review/rendering defect; the record claims no newly failed or repaired KVM inventory run.

## Root cause

Make retained formatting whitespace at the call boundary; the helper assumed the argument already contained only the intended value.

## Options and trade-offs

Normalize interface-format indentation once at the helper boundary, with little effort and no guest cost. Rewriting every call site can work but repeats fragile formatting assumptions. Trimming arbitrary user path bytes would be a different contract and could alter legitimate names; the historical interface accepted ordinary generated paths. This orchestration repair changes no Linux operation or stock verifier rule and demonstrates no runtime performance gain.

## Decision and rule location

The historical helper normalized its documented arguments. [AGENTS.md Rule hygiene and Execution evidence](../../AGENTS.md) owns one definition and honest diagnostic scope; [design Measurement](../../docs/design.md) owns actual command identity.

## Notice it early

Inspect the expanded command from an indented multiline call. Compare argument bytes, not just whether Make parsed the recipe.
