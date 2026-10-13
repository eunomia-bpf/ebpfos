# Completing functions with several proved finite loops

**Original `memcmp` now admits in scoped KVM: 375 processed instructions,
32 total / 37 peak states, with its source body and all real global helpers
checked.** The prior compiler rejects the same selected source at the
8,193-jump limit. This is one isolated compiler gain; containing WK acceptance
and BusyBox closure gain remain pending. All 2,048 complete representative
calls match the same canonical Linux function built natively and run in a
separate KVM guest. No whole-image batch was started.

The C++ rule now proves every natural loop in a function. It sums each loop's
maximum backedges per entry multiplied by the maximum containing entries.
Independent loops add; nested loops multiply their entry counts. Checked
128-bit compiler arithmetic prevents overflow of aggregate counts, including
one more visit than UINT64_MAX. The existing synchronous stock `bpf_loop`
composition retains at most three levels and ordinary helper count limits.
Every cut saves source progress; every source return stops all containing
levels. Unknown bounds, excessive counts or unsupported state leave the
source unchanged. No source operation is truncated. The end-state rule and
soundness argument remain in [constant-loop-counts.md](../../docs/idioms/constant-loop-counts.md).

`memcmp` has a word scan and a byte scan, with maximum backedge counts
2^61−1 and 2^64−1. Their conservative sum is 20,752,587,082,923,245,566;
three callback levels cover the additional return visit. The first extension
clears the jump limit but rejects at 141 processed instructions: a pointer
restored from private state is a scalar. The generic correction recognizes
acyclic pointer joins between loops only when every incoming address has the
same exact original root. It saves an offset PHI and rebuilds the pointer from
that original typed root. It introduces no pointer-to-integer cast, pointer
permission, non-null fact, field read or source effect. Different roots,
NULL alternatives, cyclic joins, address-space changes and captured loads
remain unsupported. The corrected wrapper uses 120 bytes of private stack,
including three original arguments; its independent scalar state is 96 bytes.

Final nine-function group, one four-CPU / 4,096-MiB guest:

| Original | Emitted slots | Processed | Result |
|---|---:|---:|---|
| `memcmp` |262|375|Admit; isolated new gain.|
| `__bitmap_intersects` |178|206|Admit with the earlier callback rule; before/after objects are identical, so no new-rule credit.|
| `_find_first_and_bit` |153|204,796|8,193-jump limit; source maximum unproved.|
| `_find_last_bit` |242|505|Prior admission retained; all real globals checked.|
| `_find_next_zero_bit` |147|66|Infinite loop; source wrapping index remains unproved.|
| `pcpu_chunk_refresh_hint` |341|53|Infinite loop; actual child bodies retained.|
| `ktime_get_coarse_real_ts64_mg` |56|57|Infinite loop; retries remain unproved.|
| `strcmp` |37|37|Infinite loop; source termination/extent remains unproved.|
| `__lookup_mnt` |70|117|Infinite loop; chain progress remains unproved.|

The six requested functions were regenerated together with the new compiler;
all six objects and field tables are byte-identical to the preceding step.
Their original-function gain is zero. `memchr` has a proved finite loop but
returns a pointer, which this ordinary-call rule still refuses; it was prepared
but not loaded here. Two other selected functions have unproved loops, and a
strlen caller needs its actual dependency; these source diagnostics contribute
no admission. PX2's returning forms remain useful measured shapes, but bounded
returning-step admission alone does not complete an unbounded source call.
These remaining originals need source progress, bounds, publication or caller
continuation facts; none inherits a guessed maximum.

Execution uses the actual selected canonical `memcmp` IR, not a rewritten
implementation. The fixture invokes its ordinary interface with private
buffers and compares the exact integer result, whole buffers, one-time prefix
and guard words. All 2,048 calls match separate native Linux and a local byte
expectation: 106 zero-length calls (79 with a NULL alternative), 48 UINT64_MAX
counts with an immediate mismatch, differing byte positions, word/byte tails,
unaligned offsets 0–7, and equal lengths through 256. The BPF fixture admits
at 928 processed instructions, 101 total / 105 peak states. An initial fixture
rejected an unbounded buffer offset before reaching the function; constraining
its controlled offset to 0–7 fixes that entry. That failure and the failed
pointer-state compiler candidate remain compressed in raw. No live kernel
buffer operation, complete ordered-read trace, performance or boot claim is
made from these executions.

Host diagnostics: 108 existing bounded comparisons plus two NULL calls;
four complete nested calls with matching volatile effects; eight unchanged
refusal bodies, including an unknown inner loop and counts exceeding three
helper levels; 2,400 existing cursor/effect comparisons, 800 source-loop joins,
200 duplicate-edge and 200 distinct-root cases; 1,200 shared returning-step
cases; call/recursion/escaping-output, identity/alignment and 3,000 nullable
caller cases pass. A loaded source field is still captured once and a
variable-stride cursor still retains typed pointer storage. Host checks are
compiler diagnostics, not KVM execution evidence.

Measurements use LLVM 18.1.3 and frozen `025513Z` preparation products, plus
the changed C++ rule. Verifier: matching registered-L1 Linux image SHA256
`11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`, stock
verifier semantics and 1,000,000-instruction budget, with the previously
approved generic contracts. This is not an unchanged upstream image. The
separate native oracle image is SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Initial 8/16/32-MiB full logs remain failures; the loader retries the same
objects for complete diagnostics. No kernel change, native-set entry or
KOperation is added. **Annotations: +0 manual, 1 existing total.** The existing
private scalar-state contract is generated automatically; all-writer field
nullability tables and source pointer contracts gain no fact.

Raw: `results/u-multiple-bounded-loops-20261013/`, compressed commands,
verifier/serial logs, record files, and failed candidates. The
[2,078-row extract](multiple-loop-callbacks-20261013.csv) is below 1 MB.
`compiler-and-selected-inputs.tar.gz` retains directory-complete compiler
sources, selected inputs, frozen preparation products, objects, fields and
executors. Canonical IR, BTF and both images stay in place and are not copied.
Restore the archive into `.build/u-multiple-bounded-loops`, then use the
[scoped runner](multiple-loop-callbacks-20261013.py) with `build --frozen`,
`controls`, `prepare`, `group_prepare`, `fixture`, `native`, `bpf`, `scope`
and `readback`. WK owns the next whole-image measurement; its active
`084455Z` run predates this change. No full-run increase is claimed here.
