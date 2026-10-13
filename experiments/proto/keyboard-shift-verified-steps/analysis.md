# Keyboard shift-state scan result, 2026-10-13

`do_compute_shiftstate` clears its fields once, captures `key_maps[0]`, then
iterates selected bits with its real `_find_next_bit` helper. The two cuts
retain the selected-key cursor and empty-word cursor, the captured table
pointer and the caller's shift accumulator through nested resumption. Writes
already performed remain visible. [Exact edges and state](README.md),
[all 27 cells](saved-state.csv). Selection is WK's `wk-20261013T184705Z`
`loop_bound` body on 841 overlapping BusyBox paths. The helper alone has an
earlier bitmap prototype; this measures the real mutable-field caller.
[Priority](priority.csv).

Raw **`results/proto-keyboard-shift-20261013-preflight/`** retains root
inspection, real-helper extraction and exact global sizes. Raw
**`results/proto-keyboard-shift-20261013-01/`** retains frozen C++/C/controller
sources, the shared cut, selected LLVM IR, objects, existing compiler plugins,
tool logs and separate native/compiled KVM output. The existing MC and
zero-count passes lower one original instruction/intrinsic; no new operation
or native entry is introduced. The original native body/helper keep their
instructions and receive private backing for their actual globals. The
observation clone inlines the real helper and records source operations.

The first complete guest pair passes. The initial report then shadows the
`raw` directory path with an integer key symbol and fails with a TypeError
while reading the later verdict table. Renaming that local to `encoded`
extracts all CSVs from the same completed guest output, without another KVM
run. `extract-initial.py.gz` and `extract-initial-replay.log.gz` retain the
report-only recurrence and its replay; that replay is not guest execution.
The final report source is retained separately. [Attempts](attempts.csv).

The retained Linux #63 diagnostic image, LLVM 18.1.3 and QEMU 8.2.2 are
identified in `context.json.gz`, compiler logs and both guest command/serial
records. WK's L1 image differs. The unsplit fixture processes 1,000,001
instructions and rejects at the unchanged 1,000,000 limit. One step and its
group independently admit at 751/814. WK's original loop-bound failure and
this fixture's instruction-limit failure remain separate. No original
admission delta is inferred.

The native guest runs 5,376 originals and observed clones on identical private
inputs. Their final fields and all input bytes match the independent fixture
model. The separate compiled guest executes both admitted forms:
**10,752 comparisons, 544,780 accesses and 176,264 observed writes**, zero
errors. Pending traces and entire memory prefixes match native replay, the
completion sentinel survives until exit, and final bytes, repeated completion
and invalid phases pass. The nine-byte initialization is observed as one
non-atomic LLVM source operation; native stores inside it are unmeasured.
The source returns void, so word 5 is a diagnostic completion cell rather
than a claimed Linux return value. [Measurements](measurements.csv),
[comparison extract](cases.csv).

The report independently decodes the native read/write stream to recover
**59,856 outer / 9,312 inner edges** and exactly matches single-step phase
counts. The group suspends 3,104 times. Maximum suspensions 256/16 describe
the fixtures only. [Cuts](boundaries.csv), [per-case edges](native-edges.csv),
[coverage](coverage.csv). Dense matching keys retain eight-bit wrap and the
independent accumulated shift bit; source bits 256–767 stay outside the
original 256-bit scan. Both initial counter states are checked.

This establishes the compiler cut for private observation storage. Typed
live global/table access, `kbd_event_lock` lifetime and compiled continuation
scheduling remain open. No product/native-set/verifier changes, whole-image
run, original admission, closure or BusyBox boot gain is claimed.
