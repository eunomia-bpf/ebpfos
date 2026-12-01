# Trace-event iterator with separately verified steps

## Question

Can a compiler split the filtered list walk in `t_next.8193` while preserving
the caller's single position update, the three short-circuit filters, and the
already selected next link across resumption?

This is `t_next` in `kernel/trace/trace_events.c`, not the other canonical
functions with that name. WK's completed `wk-20261013T184705Z` rejects it with
`loop_bound: infinite loop detected at insn #`; it occurs on 841 overlapping
BusyBox paths. The leading blockers already have prototype READMEs; no prior
README measured this function. [Selection](priority.csv). It is a list
iterator, with no memory-copy routine or new KOperation.

## Setup

The scoped extractor reads the canonical LLVM 18.1.3 kernel IR in place.
The initial inspection extracted two `t_next` bodies; subsequent compilation
retains only `.8193`, removes unused declarations and strips debug records
from source functions. The native body keeps its Linux instructions; its
export name and C calling boundary let the private controller call it. A
second native clone observes source loads/stores. C++ LLVM code replaces
those accesses with ordered fixture observation calls for the BPF copies,
then uses the existing generic SSA/PHI spilling and loop-edge cut. Python
only runs tools, transfers guest output and extracts reports.

The native and compiled forms run in **separate four-vCPU KVM guests** using
the existing diagnostic image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63; Clang/LLVM 18.1.3 and
QEMU 8.2.2. This image differs from WK's recorded L1 image. Stock instruction
analysis, limits and JIT stay unchanged. Named verifier logs independently
check `event_next_step` and, for the group, `parser_group_16`.

Private fixtures contain a `seq_file`, its trace array, circular doubly
linked event lists and their call/class records. Sizes and field offsets
come from this IR: `seq_file.private` 104, `trace_array.events` 352,
`trace_event_file.event_call` 16, `trace_event_call.class` 16,
`trace_event_class.reg` 24 and `trace_event_call.flags` 88. Their structure
sizes are respectively 112, 592, 96, 120 and 72 bytes. The registration
pointer is NULL or a real native fixture function; only its NULL test is
executed. The BPF fixture uses a normalized opaque value for that pointer.

The 6,288 cases combine list sizes 0/1/3/7/17/33/63, forward/reverse physical
order, every starting entry plus the list sentinel, three initial positions
(0, 2^31−1, 2^63−2) and eight filter patterns. Patterns cover each individual
rejection, all accepted, mixed filters, first/last accepted and mixed ordering.
Unrelated high flag bits are present on alternating entries. All links and
non-NULL object pointers are valid; the native controller never calls an
empty-list iterator with NULL `v`.

## Exact transformation for workstream U

Blocks below are numbered in source order by `shape.cpp`; their names do not
select a product rule. The loop header is **`t_next.8193.bb.1`** and its latch
is **`t_next.8193.bb.4`**.

1. Phase 0 captures `m`, `v` and `pos`. Source block `bb.0` reads `m->private`,
   reads and increments `*pos` once, computes `&tr->events`, then reads
   `v->list.next`. A link equal to the head completes with NULL immediately.
2. `bb.1` reads the selected entry's `event_call` and its class. `bb.2` reads
   `class->reg` only for a non-NULL class. `bb.3` reads flags only for a
   non-NULL registration pointer; a clear `0x4` mask returns that entry. No
   registration callback is invoked. A failed filter reaches `bb.4`.
3. **Cut only the taken `bb.4 → bb.1` edge.** `bb.4` first loads the rejected
   entry's next link and compares it with the saved head. The next-link PHI
   stores and the source exit PHI store execute before the cut. If the next
   link is the head, the ordinary source exit returns NULL without suspension.
   Otherwise store phase 1 and return pending (status 0). The source's
   position write already happened and remains visible.
4. Phase 1 dispatches directly to `bb.1`, loading the cursor PHI from word 14.
   It reads the already selected entry's `event_call`. It does **not** repeat
   argument capture, `m->private`, the position increment or the preceding
   entry's next-link load.
5. Source exit `bb.5` writes its entry pointer or NULL into word 5, stores
   phase 2 and returns complete (status 1). Phase 2 returns complete without
   changing state. Other phases return status 2 without changing state.
   NULL-state handling is present but was not separately executed.

The actual conservative record is **17 eight-byte words / 136 bytes**, with
11 SSA/PHI spills. [Every emitted word and stored value](saved-state.csv):

| Word | Meaning |
|---|---|
| 0 / 1 / 2 | Original `m` / previous entry or sentinel / `pos` arguments |
| 3 | Unused |
| 4 / 5 | Phase / source returned entry pointer or NULL |
| 6 / 7 / 8 | Captured `m` / previous entry / position pointer |
| **9** | **Sampled list-head address: `m->private + 352`** |
| 10 | Initial next link loaded in `bb.0` |
| 11 / 12 | Current event-call / class pointers |
| 13 | Following link loaded in `bb.4` |
| **14** | **Cursor PHI; word 10 initially, word 13 at the cut** |
| 15 | Source result PHI: current entry when accepted, zero on list exit |
| 16 | Cross-block reload of the cursor PHI |

The loop's required carried values are the typed list-head address and the
already selected entry pointer, plus phase/result cells. The measured record
also keeps all conservative temporaries; a smaller record is unmeasured.
No source list-size bound is invented. One step has no back edge. The group
contains sixteen ordinary calls to the independently checked step and stops
on any non-pending status. Re-entry continues until the source exit; neither
sixteen nor the tested list sizes cap the source traversal. The controller's
65,536-call diagnostic ceiling reports failure, never a truncated result.

Live compilation must retain typed pointer provenance and the source
`event_mutex` protection from the surrounding sequence iterator across the
whole call, including every suspension. Re-entry must preserve that context
and the objects' lifetime; releasing the mutex or restarting from `v` would
change Linux behavior. This fixture does not implement that live runtime.

## Result

| Form | Stock result | Processed instructions | Compiled comparisons |
|---|---|---:|---:|
| Unsplit source control | Infinite loop at instruction 56 | 129 | Unexecuted |
| One saved step | Admitted | 330 | 6,288 |
| Sixteen saved steps | Admitted; step and group checked separately | 345 | 6,288 |

The unchanged processed-instruction limit is 1,000,000. All **12,576**
compiled comparisons agree with the separate native originals, preserving
**742,464** ordered accesses and **12,576** position writes, with zero errors.
After every pending return, the entire input matches replay of the native
write prefix, the access trace matches its native prefix and the answer cell
remains a sentinel. Final return, every final input byte, repeated-completion
and invalid-phase controls agree. Recovered native back edges total
**80,592**, exactly matching single-step suspensions. The group suspends
3,324 times. Maximum observed suspensions are 62 / 3, respectively; these
are test coverage, not a general source bound.

[Analysis](analysis.md), [measurements](measurements.csv),
[cut](boundaries.csv), [filter coverage](coverage.csv),
[native edge recovery](native-edges.csv), [comparison extract](cases.csv),
[attempt history](attempts.csv).

## What it teaches

A filtered list walk can resume after its next-link load while preserving
the once-only caller position update and all short-circuit reads. Keeping
the selected cursor and sampled sentinel is sufficient to avoid replaying
the source prefix. The generic conservative cut makes the proof small without
changing any verifier check or discarding rejected entries.

This establishes admission and execution for the private memory fixture.
Its bounded observation adapters and scalar address records supply no proof
for live typed kernel objects, locking, callback dispatch or original WK
admission. WK remains the owner of full runs; original admission gain and
BusyBox boot gain are **zero measured**. No product path or native-set entry
changes, and no KOperation is built.

## Reproduce

```sh
python3 experiments/proto/archive/loops/trace-event-next-verified-steps/run.py \
  --out results/proto-trace-event-next-new \
  --linker /path/to/current/wk/linker
python3 experiments/proto/archive/loops/trace-event-next-verified-steps/extract.py \
  --raw results/proto-trace-event-next-new
```

The committed measurement uses the retained reduced source via `--source
results/proto-trace-format-20261013-preflight/source.bc.gz`; the scoped
extractor's canonical input and selected members are in its compressed log.
Canonical IR, BTF and guest images are read in place. All raw sources, IR,
objects, guest output and logs remain compressed under the cited result
directories. No whole-image batch is run.
