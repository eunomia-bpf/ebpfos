# Opening an alias did not test its updated contents

A pathname can remain accessible while resolving to stale data. Stat, access, open and directory enumeration do not establish that an update became visible to readers.

## What happened

The [June 15 baseline review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-external-baselines-review-revision.md) found the initial external-baseline smoke updated tool contents but measured only stat/open/access/exec/readdir/tree walks. Open did not read bytes, so stale aliases could pass that oracle. The repair added read_tool_content and compared against tool-updated. All four baselines passed the corrected KVM smoke under `results/eval-osdi/baselines/20260615T-kvm-external-baselines-content-v1/`, each with one content row and zero failures. This identifies an oracle gap; the record does not report a separately observed stale alias in that initial run.

## Root cause

The operations tested reachability but omitted the changed property: the selected file’s post-update contents. The review directly identifies that mismatch.

## Options and trade-offs

Reading and comparing the changed bytes adds bounded I/O but preserves the update’s actual semantics. Metadata-only probes are cheaper and useful diagnostics, with narrower scope. Replacing the file with a synthetic marker simplifies diagnosis but cannot establish arbitrary application state fidelity. Today’s complete Linux/native differential oracle must observe the requested effect; stock admission alone cannot establish visibility or update performance.

## Decision and rule location

The historical baseline smoke acquired a content oracle and retained its single-sample scope. [Design P4/Measurement](../design.md) owns source behavior and matching outcomes; [AGENTS.md Execution evidence](../../AGENTS.md) owns honest bounded checks.

## Notice it early

For each update, name the property that must change and identify the operation that observes it. Keep an accessible-but-old-content control distinct from a missing-file control.
