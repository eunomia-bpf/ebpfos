# Completion delivery and the owner of result stores

Recorded from `results/px1-completion-result-owner-20261010a/`. A GCC 13.3.0 native module runs in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, with GNU ld 2.42 and QEMU 8.2.2. A small request carries completion, value, sequence and status. A producer captures the original request and parks before publication; the consumer then actually waits on its selected request.

The [case extract](px1-completion-result-owner-20261010a.cases.csv) compares unchanged ownership, redirected completion alone, and explicit whole-request reload before writing/signaling. Every signal is delivered, but notification-only redirection leaves the selected replacement fields at their initial values while the original holds the producer's finished result and status. Keeping result writes, signal and consumer reads on the same selected request preserves the configured outcome. Ordinary completion consumption and persistent `complete_all` behavior both retain their expected controls; completion count alone cannot certify the associated payload.

The [terminal verdict](px1-wait-transfer-pending-wake-20261010b.verdict.csv) passes the designed controls, including deliberate stale results. Transfer timings cover copy/publication under both completion locks; signal/read intervals include scheduling and diagnostic reads and may overlap producer signaling. They establish no replacement latency bound or ranking. The owner [analysis](../../../experiments/proto/archive/runtime/completion-result-owner/analysis.md) and [lesson](../../lessons/px1-completion-result-owner.md) preserve the source ownership boundary.

Current assessment: moving notification state does not move stores through a pointer saved on an old producer frame. The fixture keeps both objects, tasks and code resident, copies with the producer gated and tests no concurrent publication, waiter migration, freeing, rollback, external side effect or weak-architecture proof. No eBPF compilation, stock admission or general component replacement protocol is established.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
