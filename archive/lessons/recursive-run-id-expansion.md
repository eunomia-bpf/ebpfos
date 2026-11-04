# Repeated run-ID expansion could split host and guest outputs

A dynamically generated Make variable can produce different values at separate expansions. A run identifier must name the same experiment when the host creates output paths and the guest writes results.

## What happened

The [June 13 infrastructure report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-makefile-kvm-infrastructure-implementation.md) reports fixing RUN_ID to expand once per Make invocation so host and guest write the same result directory. The guest writes guest-smoke.jsonl, uname.txt, proc-version.txt and config-namei-ext.txt through the Make-owned invocation. The report identifies the repair but does not preserve a separately named failed pre-repair result or claim a lost execution.

## Root cause

The reported repair made invocation identity stable. Inference: reevaluating a timestamp-producing expression at separate host/guest uses could split paths; the report does not establish the exact contents of an earlier split run.

## Options and trade-offs

Computing the identifier once and passing it explicitly is cheap and retains the intended observation grouping. Renaming or searching newest result directories afterward risks mixing concurrent experiments. A global runtime identity gate would add unrelated machinery; the actual problem is orchestration path stability. This does not affect Linux semantics or stock verification. Correct grouping is necessary before attributing performance samples to a run.

## Decision and rule location

The old Make run ID was fixed to one invocation value. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest raw evidence and [design Measurement](../../docs/design.md) owns coherent experiment inputs/results.

## Notice it early

Inspect expanded host and guest result paths before launch. Use the same resolved identifier throughout the invocation, and do not infer matching runs from a shared filename alone.
