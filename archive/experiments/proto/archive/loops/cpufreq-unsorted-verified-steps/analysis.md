# Measured answer

The existing loop split independently verifies the unsorted frequency-table
scan at 642 processed instructions and its sixteen-step group at 822.
The unsplit control rejects after 32,790 instructions with the raw diagnostic
`The sequence of 8193 jumps is too complex.` Both accepted forms retain the
1,000,000 limit. This is one extracted original function, not a full WK run
or an original admission gain.

Separate native and eBPF KVM guests complete 2,268 original Linux calls and
4,536 transformed comparisons. Every result, ordered read, pending prefix
and unchanged input matches; all error columns are zero. The independent
fixture expectation also agrees with the original and observed native
clone. Extraction replays each native history to identify 106,587 source
backedges and 6,212 equal-distance tie reads. Single-step pending counts equal
those backedges; grouped counts equal integer division by sixteen. The
largest input has 257 records and needs 257 single-step pending returns.

The useful compiler boundary is after candidate merges and the 12-byte/one
index advance, with all incoming header PHI stores complete. Re-entry reads
the next frequency; it retains the table base sampled once, both candidate
index/score pairs and the four scalar search arguments. Equal-distance
comparison freshly reads the best record's frequency. Directional searches
can replace equal candidates; closest search requires a strictly higher
frequency. The [README](README.md) and [saved-state CSV](saved-state.csv)
record the exact blocks and conservative 360-byte frame for U.

Raw outputs are compressed under:

- `results/proto-cpufreq-unsorted-20261013-preflight/`: scoped source
  extraction and measured source offsets; no KVM execution.
- `results/proto-cpufreq-unsorted-20261013-01/`: emitted LLVM/BPF and failed
  native host link. Unused external kernel declarations caused the hidden
  `__tracepoint_amd_pstate_cppc_req2` symbol failure. It supplies no verifier
  or execution verdict.
- `results/proto-cpufreq-unsorted-20261013-02/`: corrected ordinary LLVM
  global-declaration cleanup, frozen C++/reader/controller sources, compiler
  diagnostics, emitted IR/objects, image hash, owned KVM commands, serial
  outputs, original/native read histories, three verifier logs and complete
  comparisons. Cleanup changes no selected source instruction. The report
  reader streams WK rows rather than retaining the full table.

[measurements.csv](measurements.csv) extracts admission/work/frame counts;
[cases.csv](cases.csv), [native.csv](native.csv) and
[native-edges.csv](native-edges.csv) retain the small per-input observations.
[attempts.csv](attempts.csv) distinguishes the pre-guest failure from the
completed pair. The existing image reports
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, build #63; compilation is LLVM
18.1.3 and BPF v3. Its verifier is the existing diagnostic kernel's stock
analysis with unchanged limits; it is not WK's current L1 image. No new
KOperation or verifier change is used. Private checked reads and userspace
fixture re-entry do not establish live policy-object admission, concurrency
equivalence, compiled-runtime completion or CPU frequency changes.
