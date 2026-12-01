# p-prototype-guests-20261012.tar.gz

Recorded 2026-10-10 from `results/p-prototype-guests-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/p-inline-asm/guest-prototypes-20261012.md](../../archive/experiments/p-inline-asm/guest-prototypes-20261012.md):

> # Prototype guest ownership
>
> Raw: `results/p-prototype-guests-20261012/` (compressed, retained).
> Path CSV and
> check counts.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Adopt the existing owned guest launcher throughout the remaining prototype cohort | 0; harness repair | 91 modified paths pass syntax/timeout checks; eight host lifecycle checks and six actual consumer collection controls pass |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-prototype-guests-20261012/orphaned-kvm-guests.md.gz`: marker amplify this failure. A timeout subprocess alone is insufficient:
- `p-prototype-guests-20261012/initial-test-extraction.log.gz`: python3 runtime/tests/test_guest_consumers.py: Ran 3 tests; FAILED (errors=1).
- `p-prototype-guests-20261012/orphaned-kvm-guests.md.gz`: # A controller timeout did not own its KVM guest
- `p-prototype-guests-20261012/orphaned-kvm-guests.md.gz`: `PR_SET_PDEATHSIG(SIGKILL)` separately in the timeout supervisor and QEMU,
- `p-prototype-guests-20261012/initial-test-extraction.log.gz`: Native family control selected outer TemporaryDirectory block, causing SyntaxError: 'return' outside function at rep-movs-fault-side/run.py:76. This was test extraction, not changed controller source.
- `p-prototype-guests-20261012/initial-source-audit.log.gz`: rg -l qemu-system-x86_64 --glob '*.py' without a search path inherited the piped controller stdin and returned 1. The audit stopped; rerunning with explicit '.' found 272 Python reference files. Two raw Popen candidates were a WK compiler reader and retired initramfs cpio, not QEMU. The retired script's separate timeout-only subprocess.run QEMU launch was then repaired.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 195 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-prototype-guests-20261012.tar.gz.001.csv](p-prototype-guests-20261012.tar.gz.001.csv).
