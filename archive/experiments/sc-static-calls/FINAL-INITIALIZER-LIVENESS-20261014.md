# Final initializer liveness, October 14

| Rule / group | Size | Newly admitted | Differential test |
|---|---:|---:|---|
| Recompute initializer liveness after lowering; follow non-emitting witness dependency graphs | 24 native-initializer failures, including all 6 remaining compilation losses | 0; 1 compilation recovered | Not run; one original-body KVM load |

`arch_scale_freq_tick` newly compiles; libbpf stops before verification at
missing `disable_freq_invariance_workfn`. Five compilation losses remain.
The other 23 first failures are identical. [Every function and source reach](FINAL-INITIALIZER-LIVENESS-20261014.csv).

The existing liveness rule runs even without a new global read import.
Executable users, emitted owners, aliases and retention requests keep their
native-address obligations. 122 native-import controls and 194 initializer
assertions pass; the baseline fails the new unused-initializer control.

Frozen `a472e48b1` overlay over WK `140dbc3c1`, LLVM 18.1.3,
image `51a53f1c3344`, 4 CPUs/4096 MiB; limits unchanged. M2's existing
reachability tool gives overlapping source reach: 1576 CORE/14856 image/838
BusyBox, not predicted admissions. WK owns full barrier/closure acceptance.
Raw commands, failed preliminary checks, coherent source snapshots and the
complete KVM triplet: `results/sc-global-read-regressions-20261014b/`
(`evidence.tar.gz`, `normalization-only.tar.gz`, `kvm/`). No entry executes.
