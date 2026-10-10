# docs-cleanup-epoll-oneshot-state-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-epoll-oneshot-state-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/epoll-oneshot-state/README.md](../../../experiments/proto/epoll-oneshot-state/README.md):

> Compressed logs/commands/analysis; image read in place, temporary executable/initramfs removed. No whole-image batch. Full report, reproduction and next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: **Result:** all 80 cases pass their stated checks, including 48 unwanted events.
- `original-report.md`: suppresses that replay but leaves an active hangup/error watch; closing a pipe
- `original-report.md`: **Limits:** native Linux diagnostic; zero eBPF functions admitted. The retain
- `current-report.md`: **Result:** all 80 checks pass, including 48 unwanted events. References remain quiet until explicit rearm.
- `current-report.md`: ADD/MOD force `EPOLLERR | EPOLLHUP`: original masks immediately replay unread `EPOLLIN`; observed masks suppress read replay but activate hangup/error reporting. Closing pipe writers produces the eight hangups per observed-mask policy. Replay policies disable again after delivery; retained watches stay disabled. Cookies match policy; retain keeps its old cookie until rearm.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |

The extract contains 17 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-epoll-oneshot-state-20261010.tar.gz.001.csv](docs-cleanup-epoll-oneshot-state-20261010.tar.gz.001.csv).
