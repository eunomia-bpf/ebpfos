# Wait registration operands and cleanup paths — 2026-10-07

**86 registration-candidate calls and 85 cleanup calls in 84 original IR functions.** 76 registration sites have a same-function cleanup with identical cast-stripped head and entry operands; 51 have an individual matching cleanup that CFG-postdominates the registration site. Neither observation proves an inverse effect, complete retirement or a safe restart.

## What is measured

The read-only C++ LLVM18 pass `ebpfos-wait-effects` records thirteen declared wait/swait APIs on the saved canonical linked IR. The API prototypes take the head at argument0 and entry at argument1. Casts and aliases of called functions are resolved structurally; compiler suffixes stay in output. Registration APIs are candidates: `prepare_to_wait_event` can remove the entry and return an interruption error, rather than register it. The report never treats every call as one new runtime effect.

Pairs are intraprocedural, from the same wait or swait family. Both pointer operands must be exactly the same LLVM Value after pointer-cast stripping. Equal base hints, distinct GEPs, loads or repeated runtime values are not substituted as identity. Base hints record LLVM underlying-object observations only; alloca bases are neither escaped-lifetime nor live-object proofs. Identical SSA operands reused across loop iterations can designate different runtime registrations; the report has no temporal operation identities.

CFG postdominance uses LLVM PostDominatorTree plus instruction order for same-block pairs. Registration dominance is reported separately. These are normal CFG facts, not eventual cleanup, termination, atomicity or cancellation invariant proofs. Multiple alternative cleanups may jointly cover exits without any single one postdominating a registration. An interrupted/suspended prefix can still hold a live entry before its recorded cleanup.

Inlined registration/unlink operations, callbacks, assembly, indirect calls, interprocedural matching, object publication, lock/IRQ state, wake races, wait predicates and pending output are outside this census. Missing nominal pairs are unresolved accounting obligations, not evidence of a Linux leak. No ledger, continuation, runtime/lowering or admission is generated.

## Declared API call sites

| API | Original IR call sites |
| --- | ---: |
| `__finish_swait` | 2 |
| `add_wait_queue` | 9 |
| `finish_swait` | 3 |
| `finish_wait` | 79 |
| `prepare_to_swait_event` | 3 |
| `prepare_to_wait` | 12 |
| `prepare_to_wait_event` | 61 |
| `prepare_to_wait_exclusive` | 1 |
| `remove_wait_queue` | 1 |

## Candidate dependency envelopes

These are the published incomplete callback envelopes with known MC dependencies. Rows overlap, and counts are static sites rather than runtime events or admitted closures.

| Candidate | Registration sites | Cleanup sites | With nominal pair | With individual postdominant pair | Alloca entry-base hints | Unmatched sites |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pipes | 24 | 28 | 22 | 16 | 24 | 2 |
| ramfs file operations | 13 | 17 | 12 | 9 | 13 | 1 |
| tmpfs file operations | 14 | 18 | 13 | 10 | 14 | 1 |
| tty line discipline + console write | 21 | 23 | 18 | 12 | 21 | 3 |
| ramfs construction + lifecycle | 22 | 26 | 20 | 15 | 22 | 2 |
| tmpfs construction + lifecycle | 24 | 28 | 22 | 17 | 24 | 2 |
| tty + console construction + lifecycle | 31 | 31 | 25 | 17 | 30 | 6 |
| eventfd | N/A | N/A | N/A | N/A | N/A | N/A |

## Pipe and tty source examples

| Function | Register / instruction | Head operand kind / entry base hint | Matching cleanup instructions | Individual postdominant cleanup |
| --- | --- | --- | --- | --- |
| `do_wait` | `add_wait_queue` / 35 | getelementptr / argument | None in this census | False |
| `anon_pipe_read` | `prepare_to_wait_event` / 331 | getelementptr / alloca | 373 | False |
| `anon_pipe_write` | `prepare_to_wait_event` / 480 | getelementptr / alloca | 533 | False |
| `pipe_wait_readable` | `prepare_to_wait_event` / 94 | getelementptr / alloca | 136 | False |
| `pipe_wait_writable` | `prepare_to_wait_event` / 100 | getelementptr / alloca | 153 | False |
| `n_tty_read` | `add_wait_queue` / 296 | getelementptr / alloca | 625 | False |
| `n_tty_write` | `add_wait_queue` / 61 | getelementptr / alloca | None in this census | False |

Recorded traced roots contain 13 registration and 10 cleanup sites; 10 registration sites have a nominal pair. This is a source-site join against names in the prior BusyBox trace, not evidence that each registration executed.

## Switching consequence and checks

A same-operand cleanup is not sufficient to rebind or retire a callback. Restart state must retain the actual registration, head/entry lifetime, pending wake event and completed progress, including waiter stack state owned outside the replaced subsystem. The cleanup may restore task state or touch shared locks; an inverse needs those semantics and context proofs in a compiled closure. The original wait and caller SSA censuses remain complementary partial observations.

Eight focused host controls check wrong heads/entries, cleanup order, branch exits, alternative cleanups, aliases, wait/swait separation, repeated static loop sites and byte-identical fixture IR. Canonical input digest is unchanged. These checks are analysis diagnostics; no KVM execution or concurrent switch is claimed. At census time admission is 67/21,462; this census adds no credit to idiom/milestone/partition counts. complete subsystem admissions / concurrent KVM switches remain **0 / 0**.

[STATUS.md](STATUS.md), [caller state](WAIT-CALLERS.md), [switching design](../../docs/idioms/component-switching.md), [effect catalog](../../docs/idioms/effect-ledger-catalog.md).

Reproduction:

```sh
python3 -m unittest discover -s experiments/m2-busybox-set -p test_wait_effects.py -v
python3 experiments/m2-busybox-set/wait_effects.py \
  --out results/m2-wait-effects-20261007
```

Raw: `results/m2-wait-effects-20261007.tar.gz`, including per-site operand and pair records, source/fixture snapshots and logs. Archive payloads are read back and hash-checked before expanded own output is removed. Python only invokes C++ LLVM and reports JSON; no source/IR text parsing.
