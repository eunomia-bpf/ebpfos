# Retained census option reliance

Question: how many verified definitions rely on options A–F, individually and
in combination, in04-isolation census1802 and03-filesystems census1899?

Setup: kernel c6426300d8. Both normal BPF_PROG_LOAD censuses used the frozen
6144MiB/4-load-worker/60CPU-second settings.1802 has31,692 entry rows and
20,980 accepted entries;1899 has30,738 rows and20,539 accepted entries.
[config.json](config.json) names their raw diagnostics. The shared `tiers`
reader reuses `runtime_scopes.record_runtime_scopes` and source-name decoding;
it counts named notes on the entry separately from notes anywhere in its
loaded program. It does not infer reliance from function names, compiler
metadata, a rejection class or another function's diagnostic.

Host-only job1926/trial1795317729614249501 returned0. Initial1922 failed at
the evaluation dispatcher's top-level module import, before reading inputs;
5752d5a450 fixes the import. The existing measurement-I/O node1927 passed1
in2.59s, including an actual CLI invocation on a fixture where missing notes,
verified named notes and notes on a rejected body must stay distinct. No new
unit-test node, verifier load, guest or build was added to this measurement.

| Option |04 accepted entries with an explicit entry-use note|03 accepted entries with an explicit entry-use note|Actual reliance counts|
|---|---:|---:|---|
|A|0|0|unknown|
|B|0|0|unknown|
|C|0|0|unknown|
|D|0|0|unknown|
|E|0|0|unknown|
|F|0|0|unknown|

| Accepted-entry combination record |04-isolation|03-filesystems|
|---|---:|---:|
|Unrecorded|20,980|20,539|
|Complete empty combination established|unknown|unknown|
|Any complete named combination established|unknown|unknown|

These zeros count **observed notes**, not functions that use the options.
Every accepted entry has a retained diagnostic, stored log_level0 and no
truncation flag, but its log contains verification statistics rather than the
named verbose option-use trace. The loader/exporter's statistics-level
success path does not record that trace; the existing failed-load diagnostic
retry does. Absence of a note at this verbosity establishes neither an empty
combination nor independence from an option. All exact-reliance cells therefore
remain blank in each `options.csv`, rather than reporting zero or assigning all
accepted functions to the empty set. No complete option record exists in these
retained census rows.

The parser does find named notes in non-accepted logs. For example:

| Observed combination on rejected load |04-isolation|03-filesystems|
|---|---:|---:|
|A|195|167|
|B|1,474|1,394|
|C+D|1,003|954|
|A+B|319|301|
|A+C+D|185|162|
|B+C+D|1,288|1,203|
|A+B+C+D|774|731|
|No named note recorded|2,927|2,810|

The full `combinations.csv` files retain rejected, incomplete, budget and
infrastructure rows separately. These notes describe visited parts of failed
loads, possibly including private subprogram copies; they are not accepted
definition counts and are never transferred to the successful population.

Option B's source-invariant metadata is present on12,318 accepted04 entries
and12,007 accepted03 entries, matching each census receipt. This is a
compiler-metadata presence count. The receipt explicitly states that presence
is not a visited-use count, so it does not fill the B reliance cell.
The `verified-*.csv` pages preserve every accepted object's name, diagnostic
row, stored log level, known notes and metadata flag; each page is below1MB.

Conclusion: the requested successful-definition A–F reliance counts and
combinations are **not recoverable from these saved logs**. The recorded-note
counts, complete missing population and metadata-only B counts are published
without upgrading them into reliance or an unconditional safety proof. No
kernel instrumentation, gate, replay or paper/design/benchmark change was
made; the six official coverage definitions and rows are unchanged.

## Job1937 measurement error and flag correction

The restored-set reload1937 completed collection, but all2,098 direct calls returnedEINVAL(-22), with no direct-load log; all2,098 unchanged exporter controls verified. This is not2,098 body refusals or zero reliance on A-F. Its original raw diagnostics remain at raw/option-use-isolation-20261122.

The measurement used21=1|4|16 because the fixed-log bit was assumed to be16. The frozen c642 kernel's bpf_verifier.h actually defines BPF_LOG_FIXED=8 and BPF_LOG_KERNEL=16;21 is invalid for this userspace log request. Correct requested verbosity+statistics+fixed-buffer flags are13=1|4|8. This changes no proof budget, sample selection, load parallelism, guest size, log allocation or kernel/exporter binary. The Python direct loader default and the successful-fixed-log projection were corrected in b8e766e8a8. Diagnostic-free failed direct calls also retain incomplete status rather than becoming a classified verifier refusal.

Both corrected commands in log13-plan.json have genuine CLI previews0. A first shared sample object is prepared for an actual KVM check; the full2,098-entry replay remains prepared until that evidence is consumed. This is experiment verification discipline, not a loader admission gate. Job1967's existing census-batch node passes; its shared I/O node failed only because one expected tuple still said21 after its fixture changed to13. That fixture is corrected; the failed raw receipt/log stay. No native/kernel/image/tool build, gate, or paper edit.

Calibration1969/trial1795349798025133267 reloaded the first sampled object
with log13: the direct syscall and unchanged exporter control both verified
(`trace_raw_output_initcall_start`, program type26, expected attach59).
The1937 mismatch was log21 containing the unsupported bit16: the frozen
kernel's BPF_LOG_FIXED is8 and its user mask is15. Its2098 direct EINVALs
therefore describe invalid logging requests; all2098 exporter controls verified.

Log13 is valid, but the frozen verifier resets successful logs unless LEVEL2
(bit2) is set (`kernel/bpf/verifier.c` pop_log and bpf_vlog_reset). Its
successful statistics-only calibration log proves the matched verdict, and
leaves option reliance unknown. Full replay is prepared with15=1|2|4|8,
retaining the same16MiB buffer, load arguments, BTF, objects and frozen
6144MiB/4-loader/60CPU-second settings. The reader requires LEVEL2 and FIXED
before calling an untruncated successful option history complete. This is
measurement completeness, with no change to admission or the built exporter.

Final restored-isolation replay1971 and corrected host projection1977 now
publish [matched sample results](04-log15/analysis.md):2098 original controls
verify,2089 detailed loads verify and9 exhaust the fixed log. The complete
logs establish A–E observed-use counts. F has no emitter in the frozen
verifier, so F and the zero-A–F count stay unknown. This supersedes the
original saved-log availability limit for the sampled isolation population;
the original03-filesystems saved-log limitation remains.
