# Named gains in the completed compiler/image transition

Raw: `results/wk-20261011T235356Z/named-context-delta/`. [CSV extract](wk-20261011T235356Z-named-context-delta.csv).

Streaming the two audited 20,965-original tables confirms **7 compilation gains, 13 own-body admission gains and 6 closure gains**, with zero losses in each metric. Compiler and verifier-image context change together; these names do not assign isolated rule or kernel-effect credit. The existing full KVM audit supplies the verdict evidence. This observer starts no compiler or guest and retains only compact state projections.

Admission gains are `ZSTD_checkContinuity`, `ZSTD_insertBlock`, `acpi_get_resource_memory`, `cppc_perf_ctrs_in_pcc`, `eprobe_dyn_event_match`, `get_total_entries`, `llc_count_cores`, the five `match_{hex,int,octal,u64,uint}` functions, and `perf_output_sample_regs`. All were already compiled. The seven newly compiled scheduling/PID-filter functions remain outside the admission-gain set.

Closures newly complete for `ZSTD_checkContinuity`, `ZSTD_insertBlock`, `acpi_get_resource_memory`, `get_total_entries`, `llc_count_cores` and `trace_total_entries`. The last root was already admitted; its gain is closure propagation, not a new own-body success. The CSV retains each previous normalized own-body failure or that already-admitted state.

An initial read assumed `function-delta.json.gz` existed; this cross-image report instead stores the comparison in `summary.input_transition`. A first projection then fell back to the compilation stage when the full tables had no saved `normalized_cause` field, masking prior verifier failures as “compiled.” Both recipes/outputs and the initial extract are compressed. The corrected reader applies the existing failure formatter to nonadmitted rows and keeps already-admitted bodies distinct from blocked closure. Every named gain/loss count matches the published transition; the 2,662-byte extract is below 1 MB. No verdict or full total changes.
