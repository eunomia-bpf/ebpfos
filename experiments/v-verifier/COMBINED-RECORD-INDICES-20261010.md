# Bounds for combined record indices

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain the fixed-array row bound when LLVM combines row and constant integer-field indices in one GEP | WK `20261010T222602Z`: `ntp_clear` and `ntp_adjtimex` newly admitted and closure-complete. Scoped stock checks reproduce both gains | Generic integer-record exports: 8,192 separate native/eBPF KVM pairs, zero differences; all three rows and 381 distinct results |

The existing rule missed combined field stores in the actual one-element NTP
array. The extension requires the exact initialized allocation, an entirely
integer record, one variable row term, a constant field displacement and
complete scalar accesses inside the row. It retains original stores, loads,
widths, volatility and ordering. Vector accesses, escaping addresses, crossing
fields, wrapping scales and per-CPU storage remain excluded. No pointer/write
contract or verifier change.

Scoped stock loads change `ntp_clear` from 31 to 26 body slots and reject→accept;
`ntp_adjtimex` changes 470→428 and reject→accept. Stock verifier work is
12→29 and 32→823 processed instructions respectively. WK's containing L1 run
has +11 admissions/+9 closures overall, zero admission losses and 29
compilation losses; the shared totals have no exclusive per-rule attribution.
Its named delta records the two NTP gains. Only these two affected bodies
received scoped load checks here. WK owns whole-image verification.

LLVM 18.1.3/BPF v3; scoped stock/native Linux 7.1.8 #10, separate eBPF execution
image #108. WK uses the approved L1 image (`094d11884`, SHA256 `2c01257669ea…`).
The test driver configures scalar record storage through its compiled writer
export before reading it. Host controls: 909 pairs, 39 exclusions, repeat
stability and native-target preservation; the scalar-storage suite also passes
11 pairs/12 exclusions. An initial vectorized fixture rejected, a volatile
retry was interrupted, and the final comparison completed; all attempts remain
separate in the evidence.

Raw `results/v-combined-record-indices-20261010/`, compressed as
`results/v-combined-record-indices-20261010.tar.gz`, retains frozen compiler
artifacts, derived units, objects, commands and guest logs. Canonical IR/BTF
and images are referenced in place. [Key CSV](COMBINED-RECORD-INDICES-20261010.csv),
[paired output CSV](COMBINED-RECORD-INDICES-20261010-cases.csv).
