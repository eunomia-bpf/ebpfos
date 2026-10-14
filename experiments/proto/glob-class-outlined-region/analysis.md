# A multi-exit class span can be outlined, but costs more

The new question is a verification boundary inside `glob_match_str`, not its
previously measured generic cuts. WK's `184705Z` worklist records a complexity
failure on 841 overlapping BusyBox paths. The C++ prototype extracts the real
canonical leaf and compares the original loops, the three-cut control and
the same control with five finite class-span blocks outlined. The helper
uses the existing 784-byte record and returns one of three destination
selectors; the caller retains the pending return and resume dispatch.

`results/proto-glob-region-20261014-preflight/` contains the first source
extraction and successful control builds for graph inspection; variants 1
and 2 were still identical. No guest ran. In
`results/proto-glob-region-20261014-preflight-02/`, LLVM validation rejected
the new call without a debug location before BPF code generation for variant
2. No guest ran. Adding its caller location repairs IR construction, with
no source operation change. The failed attempt is retained, not credited as
a verifier refusal. The existing callable-metadata lesson records this recurrence.

`results/proto-glob-region-20261014-01/` contains the corrected frozen C++
and runner, unchanged generic cut, selected bitcode/IR, emitted BPF and native
objects, build logs, separate native and compiled KVM commands, serial output,
raw verifier logs, cases, native read oracle and all pending/completed records.
Large guest outputs are compressed before serial transfer; `.gz.gz` files
need two gzip decompressions. All raw outputs are ignored and compressed;
no canonical IR, image or BTF was copied and no `.build` tree was created.
The temporary selected build workspace is removed by the runner.

The original loops refuse with -E2BIG at 8,193 jumps, 221,196 processed
instructions. Both transformed forms receive named independent step/reader
checks; the outlined class helper receives its own named check. All budgets
are unchanged, including 1,000,000 processed instructions. The borrowed image
is Linux 7.1.8 #6, Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`;
both separate four-vCPU/1-GiB KVM guests use it. It includes the approved
generic typed-store/global-argument extensions, not a pristine upstream build.
The entry is syscall because this image has CONFIG_NET=n.

All 2,394 original native calls match fixture answers and their observed
clones. All 4,788 compiled comparisons preserve results, 168,654 ordered
source-byte reads, immutable input and pending/done/invalid behavior, zero
errors. Bounded ends supply zero without a text read. Both forms have 38,984
pending returns, with the same source phase counts and maximum 3,633.
The 82,756 snapshots form 41,378 equal pairs across all 256 backing cells
and eight controls, including 77,968 pending and 4,788 completed snapshots.
The argument/control prefix, unused tail, trace prefixes and results have
independent checks; internal spill words have pairwise equality, not an
independent native model. Fixture execution is bounded evidence, not a proof
of source equivalence for every input.

The region's 169 source LLVM instructions move once, without duplicating
forward source paths. Its 39 record reads and 35 stores keep their exact
block order and physical word numbers. The three exits preserve malformed
fallback, closing-bracket testing and phase-3 suspension. All 98 active
words, three loop cuts and saved results remain unchanged. Neither accepted
form needs backend stack bytes; the map stays 403,520 bytes.

Outlining increases processed instructions 737→781, total/peak states
39→45, BPF slots 541→557 and JIT bytes 3,190→3,303. It demonstrates a valid
multi-exit boundary but gives no optimization gain for this region. Additional
call, selector dispatch and helper guard are consistent with the added cost;
no individual cost attribution or runtime timing is measured. Retain the
inline span as this parser's control. U can use the recorded shared-record
interface when testing larger regions; no general region selection or product
integration is implemented here. WK totals and live-object contracts remain
unchanged by this prototype.

[Measurements](measurements.csv), [exact region](region.csv),
[record access order](region-record-accesses.csv), [exit selectors](region-exits.csv),
[all cells](saved-values.csv), [record comparisons](records.csv),
[native edges](native-edges.csv), [cases](cases.csv) and [attempts](attempts.csv)
are produced by [extract.py](extract.py). Each CSV is below 1 MB.
