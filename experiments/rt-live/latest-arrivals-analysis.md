# All later complete-load arrivals through the named entry point

Raw: `results/rt-unused-marker-20261018-01/arrivals-runtime/`.

After the [frozen1,453-offer gap](gap-analysis.md),join the completed20,965-root
census against its attempted names and the current checked3,378-name union.
Exactly45 later complete-load admissions remain. The join uses
`load_verification=admitted`,not the own-body flag:79 own-admitted roots still
have a refused complete object. All45 real units and their owning writer
tables materialize through `python3 tools/rt.py intake`;none is filtered by
module,entry size,earlier refusal or expected execution.

The common `compile` stage emits2 entries and refuses43. `batch --interface
named` offers both emitted entries in one switch point and links both:
`is_string_insn` and `read_current_timer`. The whole-image checked union is
**3,378→3,380**. This is a union across scoped runs,not3,380 simultaneous
activations. [Headline](../../archive/experiments/rt-live/latest-arrivals-data/headline.csv),
[all45 outcomes](../../archive/experiments/rt-live/latest-arrivals-data/outcomes.csv),
[checked bindings](../../archive/experiments/rt-live/latest-arrivals-data/live/functions.csv).

All refusals have an actual reason:29 missing trace sites,7 unsupported
pointer/nonscalar results,3 emitted argument-zero contracts,3 unestablished
runtime target sets and1 poison-control refusal. No load refusal follows the
2 successful emissions. No guessed entry or execution-context exception is
introduced. [Classes](../../archive/experiments/rt-live/latest-arrivals-data/refusal-classes.csv).

Separate native/compiled KVM boots use the shared named runtime. The command
sequence links2,unlinks2,rolls back to2,and rolls back to native;all10 entry-byte
checks match. Every one of the6 workload windows passes536 deterministic
file/pipe/memfd/copy checks,3,216 total,with byte-identical native output. The
run has no probes or new timing study. Calls,individual function differentials
and per-call costs remain unmeasured,not zero.

The target remains the L1-capable Linux7.1.8#6 image from the preceding file
replay,bzImage SHA256
`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`,
4 vCPUs/2GiB. Source bindings use WK runtime358 BTF;LLVM/Clang18.1.3 tools,
prototype/context checks and verifier limits are unchanged. No compiler,
verifier or kernel rule changes in this batch. This finishes entry attempts
for every currently complete-load-admitted census name outside the linked
union;it does not turn refusals into links. PoCs5/6 remain unaccepted.

The shared `tools/rt.py report-batch` command checks all receipts and writes
the committed tables. Exact inputs,tools and outputs are CRC-checked in
`results/rt-unused-marker-20261018-01/arrivals-inputs.zip` and
`arrivals-outputs.zip`;[archive counts/hashes](../../archive/experiments/rt-live/latest-arrivals-data/archives.csv).
The active same-input compiler repair is separate;its incomplete measurements
supply no result for this batch.


After `38755c98a` was pushed,retirement removes2,028 expanded files and
19,587,072 summed allocated path bytes,not measured net free space. Shared
report replay from the checked archives reproduces every table after deletion.
[Receipt](../../archive/experiments/rt-live/latest-arrivals-data/retirement.csv). Only the separate active
compiler-repair build remains;no canonical/other-workstream inputs are removed.
