# Literal bounds at known caller tables

This experiment measures a new compiler question on an already studied
BusyBox-path function: whether exact immutable table arguments allow source
peeling to replace its two saved loop boundaries. The earlier table prototype
already measured generic cuts. WK `184705Z` records `lookup_constant` as
`loop_bound`, on 842 overlapping closures. Current STATUS blockers/next layer
were checked first; U's newer source-state rule gains this caller's named
body but its real `strcmp` still rejects. None of that supplies an expected
gain for these specializations. The generic original remains open.

The complete canonical `lookup_constant` and `strcmp` bodies, three actual
Boolean/mount-option tables and fifteen literal globals are extracted in
place. C++ reads immutable initializers and the configured row layout.
Source sentinels bound table comparisons to 6/5/4 rows; source literal NULs
bound each comparison to at most 6/9/11 byte pairs, regardless of query length.
Ordinary LLVM peeling retains the residual loops until constant folding makes
them unreachable. No guessed count, early source return or progress annotation
is introduced. A remaining value load through a PHI of constant row pointers
becomes an i32 PHI with each predecessor's own source constant. The README
records that complete shape and the generic control's cuts/state/resumption.

Preparation evidence is retained under:

- `results/proto-constant-table-peeling-20261014-preflight/`: the C++ build
  names an unavailable debug-cleanup utility; no extraction or guest.
- `results/proto-constant-table-peeling-20261014-preflight-02/`: selected
  extraction succeeds; the shared C/C++ fixture header needs a `struct` tag;
  no guest.
- `results/proto-constant-table-peeling-20261014-preflight-03/` and
  `-preflight-04/`: the original and cut forms emit, but literal construction
  refuses a loop that is not in the form required by peeling. Table peeling
  before comparison inlining is retained; rerunning LoopSimplify/loop-closed
  SSA after cleanup repairs the subsequent utility precondition. These
  intermediate changes are not isolated causal pairs. No guest runs.
- `results/proto-constant-table-peeling-20261014-preflight-05/`: all loops
  disappear, but the selected-value load through a constant pointer join
  remains. This stops before specialized emission and KVM.

`results/proto-constant-table-peeling-20261014-01/` folds that final load
without changing predecessor selection. Separate native/BPF KVM completes
2,184 original cases and 4,368 compiled comparisons, all matching. The new
adapter inherits the source's hidden visibility; its load is checked in
caller context. It is not reported as independent step admission.

`results/proto-constant-table-peeling-20261014-02/` restores default adapter
visibility and preserves its actual record type. The same native cases and
compiled comparisons pass. All four final step objects and their checked
reader have named independent global successes. All five objects' BPF code
sections, including the rejected uncut control, are byte-identical to `-01/`.
Both pairs' on-disk BTF FUNC records say global; their ELF visibility changes
hidden→default. Libbpf's source handles hidden globals as static for loading;
the actual verifier logs establish the observed caller/global distinction.
The code/BTF/ELF comparison CSV keeps those facts separate. Limits remain
unchanged; visibility is not a source-memory or lifetime grant.

The final report independently reconstructs every original source read from
the literal bytes and query. Generic compiled steps match all 47,168 reads;
the three acyclic specializations match exactly the original's 17,324 query
reads. Table and literal-name reads are legitimately eliminated by source
constant folding, so their absence is explicit. All complete input images
match, including unused bytes. Every pending prefix and all 128 captured
words at 15,140 control boundaries match a separate cursor/result model.
There are no specialized pending returns. Completion/invalid re-entry and
result sentinels pass. Both original and observation clone use the real
source globals; name offsets are normalized by table-field origin so shared
native literal storage does not invent a source-object identity requirement.

Coverage includes 240 found and 1,944 absent cases, 60 explicit NUL-suffix inputs,
72 queries at least 1,023 bytes long, changed byte/NUL positions and query
bytes 127/128/255. Four fallback patterns include zero, -1, INT_MAX and
INT_MIN; 972 results have negative i32 bits. Longest queries are 2,047 bytes;
all native query offsets stay within the source-derived maxima, at most ten.
The fixture does not test mutable tables, live kernel objects, concurrent
mutation, faults or pointer authority.

The generic two-cut control uses 232 scalar bytes, 301 processed instructions,
204 BPF slots and 1,097 JIT bytes. The three specializations use a common
48-byte argument/result record with no cursor spills, 424/474/440 work,
242/298/277 slots and 1,202/1,487/1,390 JIT bytes. Their fixed diagnostic map
remains 15,392 bytes. The 1,000,000-instruction work limit is unchanged.
The uncut fixture rejects at 8,193 jumps after 73,747 processed instructions;
this differs from the selected historical loop rejection. No timing or
performance ranking is claimed.

All snapshots, build commands, small selected IR, source-derived fixture data,
objects, verifier logs, native/compiled histories, pending records, guest
outputs and identities remain compressed, with temporary work removed.
The reused KVM image is Linux 7.1.8 #6, LLVM/LLD 18.1.3,
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
with its already approved generic extensions and unchanged verifier/JIT.
It differs from historical/full and latest scoped WK images. Canonical IR,
BTF and images are never copied. No product edit, native entry, KOperation,
checker/budget change or whole-image batch is included. This is evidence for
known constant-table specializations, with zero generic-original admission,
WK gain or BusyBox closure credit. Live pointer contracts and compiled runtime
integration remain open.
