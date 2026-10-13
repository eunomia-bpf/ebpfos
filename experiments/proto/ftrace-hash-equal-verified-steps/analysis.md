# Preserve a left entry through an unfinished right lookup

`results/proto-ftrace-hash-equal-20261013-01/` retains frozen C++ source,
controller, fixture, unchanged shared cut, derived units/objects, commands and
compressed native/eBPF serial and guest reports. Both four-vCPU, 1-GiB KVM guests
complete with zero exit status and no host reclamation. Native runs 403 original
calls and 403 observed calls, matching the independent count/membership model.
All 806 compiled comparisons preserve 208,922 ordered reads, the complete input
image and Boolean result, zero errors. The read-history extract independently
recovers all three loop visits, while the controller compares every accumulated
pending prefix with the separate native history. [Measurements](measurements.csv),
[coverage](coverage.csv), [native edges](native-edges.csv).

WK `084455Z` records the original as compiled but rejected at the 8,193-jump
limit; its BusyBox table lists 838 overlapping blocked paths. This is dependency
reach, not an additive admission prediction. The top and recorded next-layer
loop candidates already have published prototypes, so this comparison extends
the remaining BusyBox loop/limit set. No earlier README measures `ops_equal`.
The original WK body remains rejected; [priority.csv](priority.csv) gives no
original admission credit to the diagnostic forms.

The unsplit private form rejects after 95,637 processed instructions, 1,022
states and 8,193 jumps. Its split primitive and sixteen-call group admit after
416/479 instructions and 31/39 states, with independent named checks of the
primitive, group and checked reader. Limits stay 1,000,000. Their ordinary BPF
code uses 257/320 slots and JIT text 1,360/1,645 bytes. Both use the same 256-byte
record, with 26 existing full-width spill slots. The 21,776-byte diagnostic map
also holds two private hash images and a bounded observation buffer; it is not
a runtime state-size or timing measurement.

The README gives U the exact three edges and saved values. The source samples
the left exponent once before scanning buckets. For each nonempty left bucket,
it samples the right exponent and bucket pointer, then reuses them through that
left chain. A failed right key comparison returns before reading that node's
next link. Resumption must retain the left key and entry as well as that right
node. The generic predecessor stores preserve these nested PHIs. All 51,403
one-call pending returns divide exactly into 13,119 outer bucket advances,
3,039 left-chain advances and 35,245 right-chain advances. Grouped pending counts
equal each source backedge count divided by sixteen, rounded down. Every answer
sentinel survives pending returns; completed and invalid-phase calls change
nothing. [Boundaries](boundaries.csv).

Valid pairs exercise different hash exponents, reordered identical sets,
first/middle/last missing-key construction, 63-entry chains, NULL and empty
classification, the modified bit and pointer aliases. Keys include zero,
UINT64_MAX and the top bit. Collision fixtures force repeated traversal of a
single right bucket. Duplicate-left diagnostics retain the source's inclusion
and count test, which can return true despite missing values present only in
the right table; they do not establish equality for malformed multisets.
Inconsistent count/flag fixtures are also diagnostics. No source visit limit
is inserted: finite fixture capacities bound observations only.

Preparation succeeds on its first complete run. One initial scoped extraction
under `results/proto-ftrace-hash-equal-20261013-preflight/` has no execution.
The final runner extracts the leaf freshly, checks complete 48-byte hash,
32-byte entry and 16-byte list-node source layouts, then removes debug metadata,
unused declarations and unrelated translation-unit assembly. The selected
function has no assembly or external callee. Native code remains the real
optimized Linux leaf; no native operation supplies a compiled source effect.

LLVM/Clang 18.1.3 emits both forms. QEMU 8.2.2 runs the existing GCC 13.3.0
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 image, whose SHA256 is in the README
and raw context. Its verifier/JIT semantics and limits are unchanged; WK uses
its separately recorded L1 context. This private test leaves real hash lifetime,
RCU/locking, typed access authority and same-context compiled re-entry open.
There is no product compiler change, new native-set entry or KOperation,
carried-state refinement, full batch or original admission gain.
