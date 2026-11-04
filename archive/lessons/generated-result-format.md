# New result fields broke formatting and literal-order consumers

A generated report can fail even after the tested operation succeeds if its format arguments or consumers’ literal field sequences are out of sync.

## What happened

On 2026-09-21 [commit 926b35b8](https://github.com/eunomia-bpf/ebpfos/commit/926b35b8) records a runtime probe TypeError: a new format specifier lacked its tuple argument, while the unit test generated source without running the report. [commit a2f08013](https://github.com/eunomia-bpf/ebpfos/commit/a2f08013) moved new fields out of an adjacency-checked substring. On 09-22 [commit d082932d](https://github.com/eunomia-bpf/ebpfos/commit/d082932d) records the same adjacency failure in stage markers and checks nine field-name sequences. The reported successful probe is historical scope; this review ran no guest.

The earlier [June 15 attach-window report repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-attach-window-report-gate-fix.md) found the same producer/consumer drift at a raw-output boundary: parent/table compile outputs grew from four hash entries to six when strace logs were added, but report still required four. The repair updated actual output handling and independently recomputed the 16/40 sampled ratio from raw traces. `results/phase1/20260615T-w4-attach-window-optrace-gatefix/` passed the KVM target and report-equivalent checks; a full phase1 report was still required later. This repaired an observed format mismatch, rather than justifying arbitrary fixed provenance counts in today’s product.

The full September 21 patches establish the exact sequence. [dae6397c](https://github.com/eunomia-bpf/ebpfos/commit/dae6397cecd38e48825fcb5ba7ab5d7161908cd6) added entry-state and access-count placeholders but removed the existing `portal_abi` tuple value. [926b35b8](https://github.com/eunomia-bpf/ebpfos/commit/926b35b82a23ed05134228f3207f4cb078d866fe) restored that value; its body attributes the TypeError to an actual relocated-executor probe and says the unit test generated source only. It names no raw exception run, so the passing operation/error is attributed to that report, not newly reconstructed. The source shows a Python summary-format failure rather than a C compiler error or verifier refusal.

After formatting was repaired, [a2f08013](https://github.com/eunomia-bpf/ebpfos/commit/a2f080136c489813af5ee22aa02e16c5d258a37b) moved the three fields after the contiguous portal fields and changed the shell consumer's exact substring accordingly. A keyed record can be semantically unchanged while this consumer rejects a new order; that is a source-supported explanation, not a new replay. The original [CPU fix's test](https://github.com/eunomia-bpf/ebpfos/blob/dae6397cecd38e48825fcb5ba7ab5d7161908cd6/tests/target-source-closure/test_target_successor_executor.py) asserts generated C fragments, so its pass does not run the Python summary or consume it through the stage shell. [CPU lifecycle and later workload frontier](cold-entry-on-online-cpu.md) remain separate.

## Root cause

The reporting producer and consumers encoded a positional format contract not exercised by generation-only tests. This is separate from printk interleaving, which changes transport bytes.

## Options and trade-offs

Appending fields preserves brittle existing consumers with little effort. Parsing keyed fields makes ordering flexible but must retain required values and duplicate/error handling. Running actual formatting catches missing arguments cheaply. None of these choices improves Linux semantics, stock admission or runtime speed; honest reports are prerequisites for assessing those properties.

Restoring the missing tuple element and appending fields preserves the old consumer with little orchestration work. Key-based parsing can avoid adjacency sensitivity but must still reject missing or conflicting required values; emitting and consuming one real report catches this observed defect more directly than asserting additional source fragments. Such a diagnostic control costs host effort and gives no compiled Linux execution or performance result. The [actual fixes](https://github.com/eunomia-bpf/ebpfos/commit/926b35b82a23ed05134228f3207f4cb078d866fe) and [consumer repair](https://github.com/eunomia-bpf/ebpfos/commit/a2f080136c489813af5ee22aa02e16c5d258a37b) change observation only; today's [design measurement](../../docs/design.md) still requires the real admission/execution outcome.

## Decision and rule location

[AGENTS.md execution evidence/check hygiene](../../AGENTS.md) and [design Measurement](../../docs/design.md) own actual observations and useful checks. The historical formatting defects were repaired.

## Notice it early

Execute the generated reporting path and feed it to the real consumer after adding a field. Distinguish a report exception from the operation’s verdict.

When extending a probe, check format arity and the actual consuming command together. Keep the operation result available when printing fails, and distinguish missing output from a rejected program. These are proposed diagnostic checks derived from the [two repairs](https://github.com/eunomia-bpf/ebpfos/commit/a2f080136c489813af5ee22aa02e16c5d258a37b), not a new formatting test or KVM run.
