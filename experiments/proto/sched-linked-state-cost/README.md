# Costs of linked scheduler state bodies

Question: with RT's complete scheduler object already linked and calls bound
directly, what do object writes, real global reads and native lock calls cost?

Setup: ten previously untimed originals from RT's unchanged 135-function ELF;
all ten also appear as admitted in WK's completed `142559Z` scheduler table.
The fixed RT object is retained from `093420Z`; these are not measurements of
WK's newer 206-member emitted set. Separate native/compiled KVM guests use one
image and TSC, three resident copies, original native functions and the same
inputs. Thirty-two independent native C objects keep destructive calls' inputs
identical inside each batch. No private map replaces a Linux global.

Medians of three copy medians, ns/source call in 32-call windows:

| Body/input | Native | Compiled |
|---|---:|---:|
| `__init_swait_queue_head` | 3.13 | 3.44 |
| `__init_waitqueue_head` | 3.13 | 3.75 |
| `init_cfs_rq` | 3.44 | 3.75 |
| `init_dl_bw` | 7.81 | 8.13 |
| `init_dl_rq_bw_ratio` | 15.00–15.31 | 15.31 |
| `avg_vruntime`, four scalar states | 4.06–7.19 | 4.38–7.50 |
| `completion_done`, nonzero count | 9.06 | 9.06–9.38 |
| `try_wait_for_completion`, nonzero count | 9.06–9.69 | 8.75 |
| `housekeeping_enabled`, four valid types | 2.81 | 4.06–4.38 |
| `sched_clock_stable` | 2.81 | 4.38 |

Result: **three complete-object admissions, 45,120 matching timing windows,
506,400 timed calls**. Full object bytes match the original native oracle after
every mutating call; logical outputs also match across the separate guests.
Every original independently checks, 15,517 processed under the unchanged
1,000,000 limit, with all 842 source-write rows retained.

What it teaches: the two new largest small-body gaps have ordinary JIT
address-range guards on kernel-record global reads. These are visible in the
generated machine code, rather than compiler-inserted NULL branches. Completion
functions retain the same two direct native lock calls as native code and show
no large boundary overhead on these inputs. Code size alone predicts neither
latency nor a native-call penalty. Removing a guard needs a representation that
the existing verifier can check; deleting emitted machine instructions is not
a compiler fix.

[Analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[medians and tails](comparison.csv), [per-copy distributions](latency.csv),
[code shapes](code.csv), [input/results](inputs.csv), [coverage](coverage.csv).
Raw: `results/proto-sched-linked-state-cost-20261015-01/`.

Together with the earlier scalar study, 73 of RT's 135 originals have body
measurements; 62 remain untimed. The two studies use different diagnostic
images. No real Linux entry or BusyBox scheduler path is switched here; RT owns
that publication, quiescence and rollback journal. A whole-set cost ranking and
the requested real-entry milestone remain open.

Reproduce: `run.py --out results/<unique-run> --stage build`, `image.py --out
...`, then `run.py --stage native` and `--stage compiled` with that output.
`report.py --out ...` checks the recorded arms; `audit.py --out ...` checks
native code and BTF retention. All transformation/metadata work is C++; Python
only builds, launches KVM and extracts reports. No product/kernel source,
verifier, JIT or budget change.
