# Fresh and resumed tails cost more when duplicated

WK STATUS's BusyBox blockers/next layer and existing prototype READMEs were
checked before selection. The BusyBox worklist `184705Z` records `strnchr`
as verifier_limit on 841 overlapping paths. Its generic loop cut, local SSA
forwarding, count-exit placement and return-spill store placement are already
measured. The new question here is finite tail duplication **inside the same
verified function**, without the separately verified phase calls of the
prior xattr experiment. Both compared forms include local SSA forwarding;
neither includes the count-exit or store-sinking changes.

C++ clones the five-block region rooted at `strnchr.bb.1`, ending in the
existing pending/completion returns. It requires single-entry domination,
no escaping SSA values and a loop-free cut function. Resume dispatch reads
words 9/13/14 and now enters `.1.resume`; fresh capture retains `.1`.
The target/pointer/count header PHIs select their incoming values in each
copy. Internal successors and result PHIs are remapped normally. Record
addresses and guard/dispatch blocks remain shared. No function, call, field,
source predicate, bound or pending return is added.

The cut remains `.3 -> .1`, after a nonmatching, non-NUL byte: save next
pointer 12->13 and decremented full count 10->14, retain NULL return-PHI
assignment, publish phase 1 and pending. The resumed copy has identical
stores and a separate pending block. Both forms keep the same 17-word /
136-byte record and final zero-count empty completion entry. The README
records every field, cut, copied block and resume path for U.

`results/proto-strnchr-tail-duplication-20261014-preflight/` contains the first
successful source reduction, all transformations and native/BPF emission,
without KVM. `results/proto-strnchr-tail-duplication-20261014-01/` contains the
frozen C++/C/Python inputs, generic-cut dependency, selected source IR,
objects, commands, separate native/BPF KVM serial/results, native read
oracle, raw checker logs and every returned record. The first KVM pair and
first report pass. The final report source/log are retained compressed.
Both preparations emit identical executable sections; original/shared-tail
and native sections also match the preceding published control. Raw
`.gz.gz` payloads require two decompressions.

Both four-vCPU, 1-GiB KVM boots use Linux 7.1.8 #6, Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
This includes the approved generic typed-store/global-argument checker
extensions; analyses and budgets are unchanged. LLVM/BPF is 18.1.3/v3.
The uncut fixture refuses with -E2BIG at 8,193 jumps / 61,461 processed
instructions. Both transformed steps/readers receive actual named
independent checks, with the 1,000,000 processed-instruction limit intact.
Historical WK and this private fixture are different compiler/image recipes.

All 1,004 original native calls, observation clones and independent expected
answers agree. All 2,008 BPF comparisons preserve results and 192,440 ordered
reads, zero errors. Inputs remain unchanged after every invocation. Each
form returns pending 95,352 times, maximum 2,049, and preserves all 120
final zero-count resumes. Source-based models independently recover all
128 backing words and two controls on all 192,712 snapshots; all 96,356
corresponding pending/completed pairs also agree exactly. Matching NUL,
wide/negative target conversion and counts through UINT64_MAX remain tested.
Completed/invalid-phase calls preserve the entire fixture. These finite
cases are differential evidence, not a proof of all source behaviors.

The negative result is clear: processed instructions 112->168 (+50%),
BPF slots 97->128 and JIT bytes 516->657. Total/peak states rise 8->11.
IR load sites stay seven; store sites rise 18->30, with twelve stores copied
but only one copy traversed per invocation. Both forms retain zero backend
stack, 136 record bytes and 74,768 map bytes. Removing three PHI joins does
not make this proof cheaper. Keep the shared tail for this shape; no runtime
cycles, general duplication policy or new admission gain is inferred.

Private state is exclusively owned and disjoint from source/reader effects.
General compiler alias/effect inference, live source memory authority and
compiled runtime resumption remain open. No product code, native
registration, KOperation or whole-image batch is added. Canonical IR/BTF
and images stay in place; the selected source module is a few compressed
kilobytes. Both temporary workspaces are removed, and no workstream `.build`
tree is created. [Measurements](measurements.csv), [record audit](record-audit.csv),
[copied blocks](duplicated-blocks.csv), [boundaries](boundaries.csv),
[code controls](code-control.csv) and [attempts](attempts.csv) are small CSVs;
[extract.py](extract.py) rebuilds the report from compressed raw evidence.
