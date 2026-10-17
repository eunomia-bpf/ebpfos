# Resume a saved-command scan after its one-time position write

**Question.** Can the unchanged generic loop cut admit Linux
`saved_cmdlines_next`, preserving the initial pointer skip, one position
increment and exact returned slot while scanning empty entries? WK `140427Z`
records this loop-bound failure on **841 overlapping BusyBox paths**.
No existing prototype README measures this function. [Selection](priority.csv).

**Setup.** Extract the original canonical LLVM 18.1.3 body, with its actual
`savedcmd` global. There is no external callee or selected assembly. Reuse the
parser's [C++ cut](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate four-vCPU, 1-GiB native/eBPF KVM guests execute 2,447 plans: tables
through 1,025 slots; initial/middle/end/past-end pointers; six position values
including all-ones and both signed-range boundaries; four sequence counts;
first/middle/last/missing entries; duplicate valid entries; zero/high-bit PIDs;
and NULL sequence pointers hidden by a nonzero initial position. Original and
observed native results and final positions match an independent scan model.
The native original runs from fresh state; that state is restored before the
observed native call so the position write is not applied twice.

**Result.** Unsplit rejects its loop at instruction 59 after 358 processed
instructions. Step and grouped form admit independently with the instruction
limit unchanged at 1,000,000. All **4,894 compiled comparisons** preserve results,
**398,374 ordered reads**, **4,894 writes** and all source bytes outside the
position cell, zero errors. Every pending prefix matches native: the result
sentinel remains unpublished while the position already holds its single
increment. Done and invalid phases leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 209 / 1,104 | 367 / 25 | 187,957 |
| 16 | 272 / 1,389 | 430 / 33 | 11,051 |

Both retain eleven conservative full-width spills in a 136-byte record. The
encoding is unchanged. The private map also holds original-layout source
objects and ordered observations. No timing improvement is inferred.

**What it teaches.** Put the position write and source-global sampling in the
initial path, before the saved scan header. Re-entry must read the next slot
without repeating that write, initial pointer skip or table-header reads.
The source increments position once per call, independently of how many empty
slots it visits. A position wrap to zero must not change an already decided
initial skip. An entry containing PID zero is a valid returned slot: only
32-bit all-ones is empty (`-1` and `NO_CMDLINE_MAP` are the same value here).

## Exact compiler shape for U

There is one conditional backedge in the retained `PRE_CUT` listing:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `saved_cmdlines_next.bb.5` → `saved_cmdlines_next.bb.4` | `%39` is the next slot pointer after advancing four bytes past an empty slot; its unsigned comparison against sampled end `%32` passed. Assign it to cursor PHI `%34`. The position write has already occurred. | Read this saved next slot. Do not repeat the position read/write, initial skip or `savedcmd`/table/count reads. |

Entry captures sequence-file, initial slot and position-cell pointers. It
reads position first. A nonzero value advances the initial slot without
reading `m->count`; a zero position reads that count and advances only when
it is nonzero. The two paths join in `bb.3`. This block computes the 64-bit
position plus one, stores it once, then loads `savedcmd`, its table pointer
and its 32-bit count, in that order. It computes the end pointer from the
zero-extended count and checks the chosen initial cursor against it. Empty
or already exhausted scans therefore still increment position and sample
the table header before completing NULL.

The saved header reads one 32-bit slot. Any value except all-ones completes
with that slot's address before advancing. An empty value reaches `bb.5`,
which advances four bytes and checks the original sampled end. Reaching the
end completes NULL; only a remaining in-range slot returns pending. The bound
is sampled once for the entire original call, not on every resumed step.
The shared cut stores predecessor PHI values before pending. Its exact cells,
using `PRE_CUT` value numbers, are:

| Record word | Saved value |
|---:|---|
| 6 / 7 / 8 | Original sequence file `%3`; initial slot `%6`; position-cell pointer `%9`. |
| 9 | Position `%11` sampled before the increment. |
| 10 | Initially advanced slot `%17`. |
| 11 / 12 | Sampled end pointer `%32`; later advanced slot `%39`. |
| 13 / 14 / 15 | Initial chosen cursor PHI `%18`; scan cursor PHI `%34`; final returned-pointer PHI `%41`. |
| 16 | Cross-block copy of the demoted scan cursor, used for the returned address and four-byte advancement. |

Words 0–2 hold initial arguments; word 4 selects entry (0), the saved header
(1), or complete (2). Word 5 publishes the normalized original pointer only
at `saved_cmdlines_next.bb.6`. Status is pending 0, complete 1, invalid phase/null
record 2. The source position cell is distinct from this published result.
The wrapper calls at most sixteen finite steps and stops on completion; it
imposes no scan-length cap. An independent native-history parser recovers
**187,957 taken backedges** and reproduces both forms' pending counts. A complete
1,025-slot empty scan returns pending 1,024 times in the single-step form.
[Boundary](boundaries.csv).

Source layout checks cover 112-byte `seq_file` (`count` 24) and 131,096-byte
`saved_cmdlines_buffer` (`map_cmdline_to_pid` 131080, `cmdline_num` 131088).
Native relocates the original global storage to the controller's external
pointer variable `probe_savedcmd_native`, initialized to the private original
layout. The observed native reader records that actual global load at private
offset 8; eBPF relocates the same global-address operand to the corresponding
private pointer cell. Other pointers normalize between native addresses and
source objects. Neither body calls a replacement getter or operation. The
checked writer allows only the original eight-byte position cell; all other
source bytes and the native global remain unchanged.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Compressed raw:
`results/proto-saved-command-next-20261013-01/` and the preceding host-only scoped
inspection `results/proto-saved-command-next-inspect-20261013/`.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
its verifier/JIT semantics and budgets are unchanged. WK uses its recorded L1
context. Private checked accesses leave trace-table lifetime/concurrency, typed
authority and same-context compiled re-entry open. Past-end pointers, NULL
hidden arguments and extreme positions are source diagnostics, not live
sequence-file validity claims. No product edit, original WK gain, native-set
entry, KOperation or whole-image batch.

```sh
python3 experiments/proto/archive/loops/saved-command-next-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/saved-command-next-verified-steps/extract.py --raw results/<fresh-run>
```

`--wk-report` selects a completed ranking report. Canonical IR, libbpf and
image are read in place. C++ transforms LLVM and controls libbpf;
Python orchestrates and reports.
