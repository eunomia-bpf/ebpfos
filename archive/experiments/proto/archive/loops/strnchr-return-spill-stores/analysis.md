# Defer a private return-value spill until the step returns

The new compiler question changes store placement after the previously
measured loop cut and local SSA reads on `strnchr`. WK's BusyBox worklist
`184705Z` records a verifier complexity failure on 841 overlapping paths.
No generic-cut or load-forwarding admission gain is recounted as new work.
Both compared forms use the same actual canonical source and record layout.

C++ identifies a saved cell with repeated predecessor stores, no remaining
record loads/escape and a definite definition on every active publication
path. It rejects definitions inside publication blocks. Only the return PHI
in word 15 qualifies. Its header NULL, comparison pointer and nonmatching
NULL writes become SSA assignments; write the final value once in pending
and once in completion, before the IR's original result/phase stores. The
back-edge cut stays `strnchr.bb.3 -> strnchr.bb.1`; next pointer/count copies
12->13 and 10->14 remain in the predecessor. Phase-1 reloads stay 9/13/14.
All 17 active words and 111 unused backing words keep their returned values.

`results/proto-strnchr-return-stores-20261014-preflight/` retains successful
source extraction, transformation and emission for every form, no KVM.
Before the final build, eligibility is narrowed to exclude definitions in
publication blocks; this source has none. All emitted native `.text` and
BPF `.text`/`syscall` sections match the preparation byte for byte.
`results/proto-strnchr-return-stores-20261014-01/` retains the final frozen
sources, generic-cut dependency, selected source bitcode/IR, BPF/native
objects, commands, separate KVM serial output, native read oracle, raw
verifier logs, cases and all returned records. Both first guest runs and
the first report pass; no source execution or report failure is omitted.
Raw outputs are compressed; `.gz.gz` payloads need two decompressions.

Both four-vCPU/1-GiB guests use Linux 7.1.8 #6, Ubuntu Clang/LLD 18.1.3,
SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the approved generic typed-store/global-argument extensions,
not a pristine upstream build. LLVM/BPF is 18.1.3/v3. The original loops
refuse with -E2BIG at 8,193 jumps and 61,461 processed instructions. Both
transformed steps and readers receive named independent checks at the
unchanged 1,000,000-instruction limit.

All 1,004 original native calls, observation clones and expected answers
agree. All 2,008 native/BPF comparisons preserve results, 192,440 ordered
reads and immutable inputs, zero errors. Source-based models independently
check all 128 backing words and two controls on all 192,712 snapshots:
190,704 pending and 2,008 complete. Corresponding records also match across
forms. Each form retains 95,352 pending returns, maximum 2,049, and all 120
positive count-exhaustion cases retain their final empty completion entry.
Matching NUL, wide/negative target conversion, full-width counts and the
zero-count wrapping decrement all remain covered. This is bounded fixture
evidence of semantic preservation, not a proof for every source input.

IR stores fall 18->17; word-15 emitted store sites fall three->two. The
source's native exit histories and those paths imply 288,107->96,356 writes
to this word over each form's cases. No store instrumentation or timing was
run. Proof work stays 112, total/peak states eight and BPF slots 97. The new
pending path also gains register setup; fewer stores do not imply fewer
instructions. JIT bytes fall 516->514. Record 136 bytes, map 74,768 bytes
and zero backend stack remain unchanged. The result supports store placement
without claiming a proof-cost, runtime-speed or original WK admission gain.

Exclusivity matters. Source/callee accesses cannot observe the private record
inside an entry; they only access separate input/trace/control storage. LLVM
reorders ordinary record stores: the measured pending BPF path writes phase
before word 15 despite the opposite IR order. All required contents exist
at return, which is the fixture's observation boundary. No concurrent reader
or phase-flag publication protocol is measured. General private-state alias
and effect inference, typed pointer lifetimes and compiled runtime resumption
remain open compiler obligations.

The README records every moved store and the unchanged cut/resume layout.
[Measurements](measurements.csv), [IR accesses](record-accesses.csv),
[emitted stores](emitted-spill-stores.csv), [store counts](store-counts.csv),
[full record audit](record-audit.csv), [boundaries](boundaries.csv) and
[attempts](attempts.csv) accompany [extract.py](extract.py). Each CSV is below
1 MB. Python is orchestration/reporting only. No product code, native
registration, KOperation or whole-image batch is added. No canonical IR/BTF
or image is copied; the runner removes both selected workspaces. No workstream
`.build` tree exists to retain.
