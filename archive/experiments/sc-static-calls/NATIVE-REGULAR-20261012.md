# Original regular clock family

Raw: `results/sc-native-regular-20261012/` (compressed, retained).
[Key CSV](native-regular-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Shared-list registration of original `ktime_get`, `ktime_get_ts64`, `ktime_get_real_ts64`, with actual BTF prototypes | `__hrtimer_cb_get_time`, scoped KVM | Identical original caller object rejects on fifteen-entry image, loads on eighteen-entry image; twelve output/import controls pass |

Saved WK `212637` ranking (overlapping reach, not gains):

| Barrier | CORE roots | Original roots | BusyBox roots | Compiled roots blocked |
|---|---:|---:|---:|---:|
| `fwnode_property_read_int_array` | 1584 | 14978 | 843 | 12871 |
| `ktime_get_real_ts64` | 1586 | 14974 | 845 | 12867 |
| `ktime_get` | 1586 | 14972 | 844 | 12866 |
| `ktime_get_ts64` | 1584 | 14972 | 843 | 12866 |

Six original callers checked, without invented callees: scheduler timing still
needs `sched_clock`; clock dispatch needs `ktime_get_raw_ts64`; polling needs
`set_normalized_timespec64`; input timestamps reject map ownership; gettimeofday
retains user-access assembly. The first broad guest records nine failed expected
acceptances; the focused identical-object comparison passes. No rejected code
or clock call executes. Four historical delay losses and APIC eBPF closure stay
open. WK alone measures whole-image admission and closure.

Kernel registration `36c6e2e77`; unchanged original timekeeping object, LLVM
18.1.3, four-vCPU/1-GB KVM, unchanged limits/configuration. Image `8655aaeb5158`
uses frozen source `f48f3ed6b` and fifteen existing entries plus the three clocks;
it excludes the later safe-MSR registration and concurrent uncommitted RDMSR.
[Per-entry stock-interface choices](../../docs/native-set.md#existing-interface-choices).
Incremental thin relink reuses retained objects; canonical IR/BTF/images were
not copied. Handoff: `/var/tmp/sc-native-regular-20261012-image`, matching frozen
list `.build/sc-native-regular-20261012/native-set.def` and base image's libbpf.
