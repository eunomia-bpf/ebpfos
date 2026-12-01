# m3-vq-owner-scan-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-vq-owner-scan-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 1,187,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtqueue-owner-scan-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtqueue-owner-scan-summary.md):

> All **9/9** callbacks with saved Kbuild commands bound one owner path:
> `control_intr`, `in_intr`, `out_intr`, `virtblk_done`, `skb_recv_done`,
> `skb_xmit_done`, `virtscsi_ctrl_done`, `virtscsi_event_done`, and
> `virtscsi_req_done`. The three remaining inventory entries lacked compiled
> closures in this shared config (`virtio-rng` and two `mac80211_hwsim`
> callbacks); virtio-rng separately bound and passed live KVM takeover using
> its enabled isolated build. Raw table and per-callback logs:
> `results/m3-vq-owner-scan-20261001/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-vq-owner-scan-20261001/owner-bindings.tsv`: 12 data rows; columns: source, callback, result
- `m3-vq-owner-scan-20261001/drivers/char/virtio_console/in_intr.tsv`: 0 data rows; columns: in_intr, 32, 840
- `m3-vq-owner-scan-20261001/drivers/char/virtio_console/out_intr.tsv`: 0 data rows; columns: out_intr, 32, 840
- `m3-vq-owner-scan-20261001/drivers/char/virtio_console/control_intr.tsv`: 0 data rows; columns: control_intr, 32, 840
- `m3-vq-owner-scan-20261001/drivers/scsi/virtio_scsi/virtscsi_ctrl_done.tsv`: 0 data rows; columns: virtscsi_ctrl_done, 32, 840
- `m3-vq-owner-scan-20261001/drivers/scsi/virtio_scsi/virtscsi_req_done.tsv`: 0 data rows; columns: virtscsi_req_done, 32, 840
- `m3-vq-owner-scan-20261001/drivers/scsi/virtio_scsi/virtscsi_event_done.tsv`: 0 data rows; columns: virtscsi_event_done, 32, 840
- `m3-vq-owner-scan-20261001/drivers/block/virtio_blk/virtblk_done.tsv`: 0 data rows; columns: virtblk_done, 32, 840
- `m3-vq-owner-scan-20261001/drivers/net/virtio_net/skb_recv_done.tsv`: 0 data rows; columns: skb_recv_done, 32, 840
- `m3-vq-owner-scan-20261001/drivers/net/virtio_net/skb_xmit_done.tsv`: 0 data rows; columns: skb_xmit_done, 32, 840

The extract contains 22 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vq-owner-scan-20261001.tar.gz.key-001.csv](m3-vq-owner-scan-20261001.tar.gz.key-001.csv).
