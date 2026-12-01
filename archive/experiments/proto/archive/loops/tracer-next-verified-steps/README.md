# Tracer eligibility walk with a saved control decision

## Question

Can the compiler cut `t_next.7629` while retaining its earlier global-array
decision, reading each tracer's eligibility field at the source point, and
incrementing the caller's position exactly once?

This canonical `t_next` is the tracer iterator, distinct from the already
measured trace-event `t_next.8193`. WK's `wk-20261013T184705Z` records
`loop_bound` on **841 overlapping BusyBox paths** and includes the body in
its complete BusyBox worklist. Leading blockers already have prototype
READMEs; no prior README measured this tracer body. [Selection](priority.csv).

## Setup

Reuse the prior two-function scoped extraction from canonical LLVM 18.1.3
IR, which inspected `.7629` but did not execute it. Reduce it to this one
body and remove unused declarations. The native body keeps its Linux
instructions with an exported C boundary. A second native clone observes
its accesses. C++ LLVM code observes the same accesses in BPF and reuses
the unchanged generic SSA/PHI spill and loop-edge cut. Python only runs tools,
guests and reports. No product, native-set or KOperation change is made.

Native and compiled forms run in **separate four-vCPU KVM guests**, using
the existing image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, Clang/LLVM 18.1.3 and QEMU 8.2.2.
This differs from WK's recorded L1 image. Stock instruction analysis,
budgets and JIT are unchanged. Logs independently check `tracer_next_step`
and the sixteen-call `parser_group_16`.

Private objects use canonical layouts: `seq_file` 112 bytes, trace array 592,
tracer 160. Accessed offsets are `seq_file.private` 104, trace-array flags
264, tracer next pointer 128 and `allow_instances` byte 157. Chains contain
0/1/2/7/31/63 tracers in forward/reverse physical order. The **8,800 cases**
combine every previous tracer plus NULL, five eligibility patterns, flags
0/1/2/`0x80000001`, and initial positions 0/`2^63−2`. Eligibility bytes are
valid 0/1. All source pointers and accesses lie in the allocated fixture.
Native originals and observed clones match a separate fixture model on
return and all input bytes.

## Exact transformation for workstream U

Block numbers describe the source-order labels emitted by `shape.cpp`;
they do not select a product rule. The sole loop has header
**`t_next.7629.bb.3`** and latch **`t_next.7629.bb.4`**.

1. Phase 0 captures `m`, previous tracer `v` and `pos`. Source `bb.0` reads
   `m->private` and increments `*pos` once, even when `v` is NULL. A NULL
   previous tracer exits with NULL. `bb.1` selects `v->next`; a NULL successor
   also exits before reading trace-array flags.
2. For a non-NULL successor, `bb.2` reads flags **once** and tests the source
   global-array bit (`0x1`). A set bit returns that successor immediately,
   without reading its eligibility byte. Other flag bits do not change this
   decision. A clear global bit enters the eligibility loop.
3. Header `bb.3` reads the current tracer's `allow_instances` byte. A true
   value returns that tracer. A false value reaches `bb.4`, which first loads
   that rejected tracer's next pointer and tests it for NULL. NULL exits
   normally without suspension.
4. **Cut only the taken non-NULL `bb.4 → bb.3` edge.** Store the already
   selected successor into the cursor PHI, perform the source exit-PHI store,
   then store phase 1 and return pending (status 0). The position write
   remains visible and the caller's answer cell remains untouched.
5. Phase 1 dispatches directly to `bb.3`, reads the saved successor's
   eligibility byte, and continues the same filtered walk. It does not
   reread the rejected predecessor's link, recapture arguments, increment
   position or run the flags gate again. **The phase itself preserves the
   earlier branch decision**: phase 1 exists only for the source's global-bit-
   clear path. The flag value has no remaining SSA use and needs no saved
   cell. This does not replace the per-tracer eligibility reads with a
   captured value; those reads stay at each resumed header.
6. Source exit `bb.5` stores the returned tracer pointer or NULL in word 5,
   phase 2 in word 4, and returns complete (status 1). The direct global-array
   return and all NULL exits use the same original result PHI. Repeated phase
   2 and invalid phases return status 1/2 without changing state. NULL-state
   handling is present but was not separately executed.

The actual conservative record is **15 eight-byte words / 120 bytes**,
including nine SSA/PHI spills. [Every emitted cell](saved-state.csv):

| Word | Meaning |
|---|---|
| 0 / 1 / 2 | `m` / previous tracer or NULL / position pointer arguments |
| 3 | Unused |
| 4 / 5 | Phase / source returned tracer pointer or NULL |
| 6 / 7 / 8 | Captured `m` / previous tracer / position pointer |
| 9 | Trace-array pointer sampled in the prefix |
| 10 / 11 | Initial next tracer / next tracer loaded at the latch |
| **12** | **Cursor PHI: word 10 initially, word 11 at the cut** |
| 13 | Source result PHI for the original exit choices |
| 14 | Cross-block reload of the cursor PHI |

At the boundary, the required carried loop value is the selected successor
pointer, plus phase/result cells. Phase identifies the continuing source
control path; it does not encode a new lookup policy. The measured record
keeps conservative prefix/exit temporaries too. A smaller record is unmeasured.

Each step has no loop. The group contains sixteen ordinary calls to the
independently checked step and stops on non-pending status. Re-entry continues
until the source exit; neither sixteen nor the fixture lengths cap traversal.
The controller's 65,536-call diagnostic ceiling reports failure rather than
returning a partial result. Live compilation must preserve typed tracer
pointers, lifetime and the source `trace_types_lock` context across the whole
call. Concurrent flag/eligibility changes and live scheduling are unmeasured.

## Result

| Form | Stock fixture result | Processed instructions | Comparisons |
|---|---|---:|---:|
| Unsplit control | Infinite loop at instruction 61 | 105 | Unexecuted |
| One saved step | Admitted | 317 | 8,800 |
| Sixteen saved steps | Step and group independently admitted | 384 | 8,800 |

The processed-instruction limit stays 1,000,000. All **17,600** compiled
comparisons preserve **322,680** ordered accesses, **17,600** single position
writes and all final input bytes, with **zero errors**. Every pending trace
and input matches the native prefix; the answer sentinel survives until exit.
Final return, repeated completion and invalid-phase controls pass.

The native stream independently yields **56,576** back edges, equal to
single-step suspensions. The group suspends 2,496 times. Maximum observed
suspensions 61/3 describe the fixtures, not a general source bound.
Global-array cases make zero eligibility reads and zero suspensions, even
when every tracer disallows instances. NULL previous/successor cases make
zero flag reads. Unrelated flag bit `0x2` retains filtering; the high bit in
`0x80000001` does not prevent the global-array return. [Coverage](coverage.csv).

[Analysis](analysis.md), [measurements](measurements.csv),
[cut](boundaries.csv), [native edge extract](native-edges.csv),
[comparisons](cases.csv), [attempts](attempts.csv).

## What it teaches

A saved resume label can retain an already taken source branch without
storing the predicate value. Place the cut after selecting the non-NULL
successor and resume at its eligibility read. That preserves both the
once-only caller prefix and the difference between a captured gate and
fields read during traversal.

These are admission/execution results for bounded private observation
storage. Scalar fixture addresses supply no proof for live typed objects
or locking. Original admission, closure and BusyBox boot gains are **zero
measured**. No verifier semantics or budgets change, no KOperation is built,
and WK remains the only whole-image-run workstream.

## Reproduce

```sh
python3 experiments/proto/archive/loops/tracer-next-verified-steps/run.py \
  --out results/proto-tracer-next-new \
  --linker /path/to/current/wk/linker
python3 experiments/proto/archive/loops/tracer-next-verified-steps/extract.py \
  --raw results/proto-tracer-next-new
```

The final pair is retained in `results/proto-tracer-next-20261013-01/`.
It uses `--source
results/proto-tracer-next-20261013-preflight/source.bc.gz`, reduced from the
earlier scoped two-function extraction. Canonical IR/BTF/images are read in
place. Raw sources, selected IR/objects, tool and guest output remain
compressed under the cited result directories. No whole-image batch runs.
