# Integer parser loop split into returning steps

**Question.** Can cutting the backedge of the real `_parse_integer_limit`
admit finite steps without shortening the source parse or changing verifier limits?

**Setup.** C++ clones the selected LLVM 18 source function, spills values that
cross blocks, and replaces its loop backedge with a pending return. Separate
native and stock-JIT KVM guests run the original and the steps on 544 inputs.
Step groups contain one, four or sixteen calls. No whole-image batch runs.

**Result.** The unsplit control rejects at 8,193 pending jumps. All three step
forms load; all 1,632 completed results match native Linux, including overflow
and 4,095-byte inputs. Four-/sixteen-step groups receive named independent
global-function successes. Their verifier work is 963/3,783 processed
instructions; the one-step entry needs 217. The record occupies 264 bytes.

**What it teaches.** A backedge cut removes this branch-work failure while
retaining the parser's accumulator, count, overflow flag and source progress.
The record and re-entry costs remain substantial. Source reads use a diagnostic
nofault helper: this establishes scalar control-flow behavior on mapped inputs,
not typed pointer admission, arbitrary fault equivalence or a compiled runtime.
Zero whole-image admission credit; no product or verifier change.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native oracle](native.csv), [WK priorities](priority.csv).
Raw: `results/proto-integer-parser-verified-steps-20261011-03/`, compressed;
attempts `-01` and `-02` are retained separately.

```sh
python3 experiments/proto/archive/loops/integer-parser-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/integer-parser-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads WK's prepared IR and existing image in place. Python only
orchestrates and reports; the LLVM transformation and libbpf controller are C++.

## Exact compiler shape for U

The reused implementation is `cut()` in [shape.cpp](shape.cpp). After any real
helper inlining and promotion of private locals, LLVM LoopInfo supplies each
natural loop's header and latch-to-header edges. Each taken backedge goes to
a new block that saves that header's phase and returns **pending (0)**. The
untaken branch keeps its original successor. Source exits remain source exits;
there is no trip cap or shortened scan. Nested loops have distinct phases.

Before cutting, the prototype demotes cross-block values and PHIs to storage.
PHI predecessor stores execute before the pending return. It also demotes
cross-block uses of the new PHI loads, so resuming a nested header does not
depend on having traversed an outer header again. Every resulting temporary
gets an eight-byte record cell: integers widen unsigned and narrow back to
their original width, and diagnostic pointers retain their bits. This is a
conservative implementation, without slot sharing or encoding refinement.

Cells 0–3 retain the wrapper's source argument/output arrangement; cell 4 is
the phase, cell 5 the completed result, and spills start at cell 6. Phase 0
runs argument capture and the original entry. Phases 1 through the number of
headers jump directly to those headers and reload the saved values. A source
return stores its result and the terminal phase (header count plus one), then
returns **complete (1)**. That terminal phase returns complete without changes.
NULL records and other phases return **invalid (2)**. Signed/pointer source
results are converted by each wrapper before this common cut.

The group function contains a fixed sequence of ordinary calls and stops on
the first non-pending status. Its call count limits work in one entry; it is
not a completion bound. Reads in resumed source blocks execute again; source
writes before suspension remain visible in their original order.

For product use, diagnostic pointer bits/private maps supply no typed object
or writer authority. Live objects, locks, lifetime and legal compiled re-entry
remain separate obligations. The measurements check final values and ordered
access prefixes against original Linux in a separate KVM guest; they establish
the tested transformations, not general equivalence or a whole-image gain.
