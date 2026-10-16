# Ordinary overhead for the current 267 linked functions

Two independent native/compiled KVM pairs run BusyBox and fixed OS benchmarks
with no source-call observer. Both compiled versions are fresh copies of the
same current RT objects; neither contains the memory policy change. Ratios
are compiled/native median command time:

| Workload | Pair1 copy1 /copy2 | Pair2 copy1 /copy2 |
|---|---:|---:|
| BusyBox | 1.018 /0.996 | 0.959 /0.946 |
| getpid and pipe read/write | 0.999 /1.030 | 0.982 /0.954 |
| RR workers | 1.314 /1.351 | 0.434 /0.447 |
| getrusage and arithmetic | 1.572 /1.595 | 1.310 /1.570 |

Raw: `results/ev-eval-20261016-11/ordinary267-fixed/`.
[Every command](ready267-workloads.csv), [ratios with denominators](ready267-ratios.csv).
Each pair has eight native and four samples per compiled copy per job.
Outputs match native; work counts and checks stay fixed. Counted arms and
failed/wrong-image diagnostics remain labeled separately and supply no
ordinary performance credit.

The RR ranking reverses between independent guests: its native median is
8.05ms in the first pair and17.96ms in the second, whereas compiled medians
are7.79–10.87ms. The identical copies, independent source state, host activity
and small sample count remain visible. These are measured end-to-end costs,
not evidence that adding13 bindings causes a scheduler speedup. Accounting
still costs1.31–1.60x native in these pairs.

This cohort uses RT's matching native-complete image and updated resident
objects. Earlier EV254 overhead is a different image/object cohort; no causal
before/after compiler delta is assigned. The latest input-grouped per-call
spans remain the [separate one-entry memory measurement](state-analysis.md)
on its matching older image, with observer warming and10ns granularity.
No current267-wide per-call distribution or full-subsystem result is claimed.
Both images are Linux7.1.8/Clang18.1.3 partial-native systems with inherited
2,048-subprogram caps and unchanged million-instruction limits.
