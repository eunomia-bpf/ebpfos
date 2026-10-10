# New result fields broke formatting and literal-order consumers

A generated report can fail even after the tested operation succeeds if its format arguments or consumers’ literal field sequences are out of sync.

## What happened

On 2026-09-21 [commit 926b35b8](https://github.com/eunomia-bpf/ebpfos/commit/926b35b8) records a runtime probe TypeError: a new format specifier lacked its tuple argument, while the unit test generated source without running the report. [commit a2f08013](https://github.com/eunomia-bpf/ebpfos/commit/a2f08013) moved new fields out of an adjacency-checked substring. On 09-22 [commit d082932d](https://github.com/eunomia-bpf/ebpfos/commit/d082932d) records the same adjacency failure in stage markers and checks nine field-name sequences. The reported successful probe is historical scope; this review ran no guest.

## Root cause

The reporting producer and consumers encoded a positional format contract not exercised by generation-only tests. This is separate from printk interleaving, which changes transport bytes.

## Options and trade-offs

Appending fields preserves brittle existing consumers with little effort. Parsing keyed fields makes ordering flexible but must retain required values and duplicate/error handling. Running actual formatting catches missing arguments cheaply. None of these choices improves Linux semantics, stock admission or runtime speed; honest reports are prerequisites for assessing those properties.

## Decision and rule location

[AGENTS.md execution evidence/check hygiene](../../AGENTS.md) and [design Measurement](../design.md) own actual observations and useful checks. The historical formatting defects were repaired.

## Notice it early

Execute the generated reporting path and feed it to the real consumer after adding a field. Distinguish a report exception from the operation’s verdict.
