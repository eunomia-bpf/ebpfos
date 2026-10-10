# A larger printk ring does not prevent a long case record from being truncated

The [BEXTR prototype](../../experiments/proto/bextr-start-length-domain/README.md)
first runs 896 native pairs in real KVM with `log_buf_len=2M`. Raw at
`results/px3-bextr-start-length-domain-20261010-01/` retains every CASE and
the zero-failure RESULT, yet all 896 CASE messages stop at 1,021 characters.
The independent audit fails because fields after that boundary are absent.

All 896 folded timings, waits, context-error and timeout fields are missing;
855 first-control timings are missing. Flag-mask fields are absent in 89
cases and common flag differences in 228. A final numeric token can also
be only a prefix of its intended value. Counting retained cases and checking
an aggregate passing record therefore does not establish complete evidence.
Complete initial result/returned-flag prefixes still support independent
semantic recomputation, but no initial timing or individual error-column claim.

The frozen image revision's
[internal printk header](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/kernel/printk/internal.h#L51)
defines `PRINTKRB_RECORD_MAX` as 1,024 reserved bytes. Its
[record writer](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/kernel/printk/printk.c#L2310)
caps the requested reservation at that constant. This explains the observed
fixed boundary independently of the ring's total capacity.
`PRINTK_MESSAGE_MAX=2048` is a different output-buffer constant and does not
raise this per-record reservation. Small exact source excerpts are compressed
beside the initial raw, together with its original probe/runner/audit source
and the failed-audit note.

The corrected module emits CASE and TAIL records, repeating their case
coordinates for the extractor's join. The extractor refuses a mismatched
or duplicate tail and records missing suffixes instead of assuming success.
At `results/px3-bextr-start-length-domain-20261010-02/`, the maximum message
is 739 characters. All 896 cases retain their suffixes and all 1,794 raw
records match the joined CSV. The prototype README analyzes both runs; the
[adjacent 824,724-byte CSV](../../experiments/proto/bextr-start-length-domain/measurements.csv)
retains the initial blanks/truncated numeric tokens and its explicit
`log_truncation` record. Both original archives pass gzip checksums.

Choose shorter records or a binary output channel when a measurement exceeds
the actual record limit. Enlarging the ring solves whole-record eviction,
as in the earlier [printk-buffer loss](printk-buffer-drops-completed-cases.md),
but cannot solve per-record truncation. Missing fields must remain missing;
aggregate counters, parsed numeric prefixes and a zero guest exit cannot
substitute for the measurements that were not retained.
