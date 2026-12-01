# A larger printk ring does not prevent a long case record from being truncated

An aggregate passing result and every expected case number can survive while
the fields at the end of every measurement record are lost. The 2026-10-10
BEXTR control hit a per-record limit, so preserving complete differential
evidence required shorter joined records. [Prototype analysis](../../experiments/proto/archive/native-abi/bextr-start-length-domain/analysis.md).

## What happened

The [BEXTR prototype](../../experiments/proto/archive/native-abi/bextr-start-length-domain/analysis.md)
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
[adjacent 824,724-byte CSV](../../experiments/proto/archive/native-abi/bextr-start-length-domain/measurements.csv)
retains the initial blanks/truncated numeric tokens and its explicit
`log_truncation` record. Both original archives pass gzip checksums.

## Root cause

The original control confused total ring capacity with a reservation limit
on one record. The frozen source constants and the identical 1,021-character
observations above explain that boundary. A parser can still accept a truncated
numeric prefix, so syntactic numeric validity cannot restore its missing suffix.
[BEXTR analysis and audit](../../experiments/proto/archive/native-abi/bextr-start-length-domain/analysis.md).

## Options and trade-offs

- Enlarge the ring: low effort and useful against record eviction, but the
  observed reservation cap remains. It cannot recover complete case fields.
- Split text into shorter CASE/TAIL records: the chosen modest repair preserves
  case coordinates and rejects ambiguous joins, at the cost of more messages
  and extractor work.
- Use a binary output channel: avoids this text limit but requires a new writer,
  transport and extractor. That extra effort may be justified for larger data.
  These are measurement choices, with possible instrumentation costs, rather
  than changes to Linux instruction semantics or stock BPF acceptance. The
  [design](../../docs/design.md) requires retained differential evidence; no option
  makes native timing an eBPF performance result.

## Decision and rule location

Choose shorter records or a binary output channel when a measurement exceeds
the actual record limit. Enlarging the ring solves whole-record eviction,
as in the earlier [printk-buffer loss](printk-buffer-drops-completed-cases.md),
but cannot solve per-record truncation. Missing fields must remain missing;
aggregate counters, parsed numeric prefixes and a zero guest exit cannot
substitute for the measurements that were not retained.
The concrete writer and extractor live beside the
[prototype README](../../experiments/proto/archive/native-abi/bextr-start-length-domain/analysis.md);
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns raw and CSV publication requirements.

## Notice it early

Check message lengths, required suffix fields and complete raw-to-CSV joins
before trusting the aggregate result. A fixed truncation length with retained
case numbers points to a record limit; absent whole records may instead reflect
ring eviction. This distinction is supported by the two retained BEXTR runs.

## Related lessons

- [Printk ring eviction loses completed cases](printk-buffer-drops-completed-cases.md).
- [BEXTR clipping and cleared flags](bextr-start-clipping-and-cleared-carry.md).
