| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Project literal NULL formals, then pack only the scalar tail | WK pending;2 actual native interfaces exported | KVM8,192 complete return/store pairs,7,424 alias cases,0 differences |

The generic exporter applies to both remaining wide interfaces, `perf_trace_run_bpf_submit` and `do_proc_dointvec`. It copies their actual native instructions with the selected pointer fixed to NULL and leaves original bodies intact. Scalar packing keeps live pointers in four typed registers and creates no native forwarding call. Matching register ABIs stay unchanged. [Exports](exports.csv), [checks](checks.csv), [identities](identities.csv).

The compiler accepts only literal NULL at every rewritten slot, checks original/projected BTF prototypes and retained parameter identities, and refuses unknown or dependent contracts, non-NULL/poison/undef, incompatible ABI attributes and missing prototypes. The ordinary final native importer and verifier still check the actual registered interface. This mechanism is not yet a registered image or scheduler admission;18 perf callers remain WK work until the matching image/source import is supplied. [Counts](counts.csv).

Raw `results/p-native-null-formals-20261016/` holds compressed generation/control logs and the real KVM family output. The family runs the native adapters in guest userspace, not scheduler bodies. No timing study, full admission batch, new KOperation or verifier change. Canonical IR/BTF/images are borrowed. The old packet image is only the family host; RT must retain its current L1 substrate.
