# A migration probe read only the field written after migration

A staged migration test can succeed by reading a newly written constant without observing any state copied from the live old object. Resuming the unchanged native object after abort tests retention, but does not fill that gap in the candidate-state measurement.

## What happened

At 09:39 UTC on October 4, 599dde51 reported an eventfd trial that staged a 48-to-56-byte object migration, wrote 305419896 to the added field and read that value from an admitted BPF probe. Aborting and resuming native execution returned the original eventfd count 17. At 10:26 UTC, 3a47f500 changed the workload to check BTF-selected count 17 in both exported and migrated storage, then made the BPF probe return count XOR added field, 305419881. The generator required the observed field to be a copied eight-byte integer and emitted its actual old/new offsets. The report and source establish the earlier observation gap and the corrected bounded KVM check; they report no old-state copying defect. Historical raw directory: `results/m3-component-version-20261004/`. [Original whole trial](https://github.com/eunomia-bpf/ebpfos/blob/599dde51/experiments/m3-components/VERSIONED-UPGRADE.md), [copied-state repair](https://github.com/eunomia-bpf/ebpfos/commit/3a47f500), [corrected whole trial](https://github.com/eunomia-bpf/ebpfos/blob/3a47f500/experiments/m3-components/VERSIONED-UPGRADE.md).

## Root cause

The original candidate probe depended only on a field initialized by the workload after migration. Inference: it could return its expected value even if retained-field copying were absent or wrong. The final native read observed the preserved donor, not the migrated candidate. [Original whole trial](https://github.com/eunomia-bpf/ebpfos/blob/599dde51/experiments/m3-components/VERSIONED-UPGRADE.md), [copied-state repair](https://github.com/eunomia-bpf/ebpfos/commit/3a47f500), [corrected whole trial](https://github.com/eunomia-bpf/ebpfos/blob/3a47f500/experiments/m3-components/VERSIONED-UPGRADE.md).

## Options and trade-offs

Reading only a new scalar is simple and tests candidate addressing. Checking old nonzero source values before and after migration, then reading them through the admitted candidate, adds small fixture effort and tests the claimed copy. Byte comparison can also find omitted copies but does not establish field meaning, pointer relocation, external references or source-method behavior. The corrected typed scalar probe leaves Linux methods and stock checking unchanged; it measures no migration latency. Today's compiled migration must preserve abstract state and test subsequent operations, beyond this historical native export/abort fixture. [Original whole trial](https://github.com/eunomia-bpf/ebpfos/blob/599dde51/experiments/m3-components/VERSIONED-UPGRADE.md), [copied-state repair](https://github.com/eunomia-bpf/ebpfos/commit/3a47f500), [corrected whole trial](https://github.com/eunomia-bpf/ebpfos/blob/3a47f500/experiments/m3-components/VERSIONED-UPGRADE.md).

## Decision and rule location

The fixture gained an explicit copied-state observation. [AGENTS.md Execution evidence](../../AGENTS.md) owns measured scope; [Design Safety](../../docs/design.md) owns abstract-state preservation. Successful candidate probing and native abort retention remain separate from publication of a replacement provider and complete compiled migration, which remain open. [Original whole trial](https://github.com/eunomia-bpf/ebpfos/blob/599dde51/experiments/m3-components/VERSIONED-UPGRADE.md), [copied-state repair](https://github.com/eunomia-bpf/ebpfos/commit/3a47f500), [corrected whole trial](https://github.com/eunomia-bpf/ebpfos/blob/3a47f500/experiments/m3-components/VERSIONED-UPGRADE.md).

## Notice it early

Trace each expected probe result to an old-object value that migration must preserve. Use nonzero/distinct retained fields and read the candidate after migration; do not count a constant written afterward or an unchanged donor read as observation of copied state. [Original whole trial](https://github.com/eunomia-bpf/ebpfos/blob/599dde51/experiments/m3-components/VERSIONED-UPGRADE.md), [copied-state repair](https://github.com/eunomia-bpf/ebpfos/commit/3a47f500), [corrected whole trial](https://github.com/eunomia-bpf/ebpfos/blob/3a47f500/experiments/m3-components/VERSIONED-UPGRADE.md).
