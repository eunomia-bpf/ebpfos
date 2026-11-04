# Original safe MSR boundary

Raw: `results/p-native-msr-20261012/` (compressed, retained).
[Pairs CSV](native-msr-20261012.csv), [summary CSV](native-msr-20261012-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve selected functions' original call ABI; register `native_read_msr_safe` | 0 original admissions claimed; WK pending | 4,096/4,096 read/status pairs match; NULL, four-byte and read-only outputs reject |

The original header body retains its trace branch and exception recovery.
Each guest returns 3329 for 2,048 EFER reads, zero/`-EIO` for 2,048 invalid
reads. The separate oracle uses the existing native RDMSR service; enabled
tracing and unsafe APIC reads are untested. BTF remains `int (u32, u64 *)`.
Sixteen host controls pass; the original safe SMP callback imports. Its
admission and argument-bearing inline-frame restoration remain SC/WK work.

Image `.build/p-native-msr-20261012/image` (`63e42c10b9c3`) is an incremental
native link with a frozen fifteen-entry list, excluding concurrent CLI work.
Original objects are reused in place; fourteen prior contracts and CR4
instructions are unchanged. Registration `b2935796c` is pushed. Four
four-CPU/1-GiB guests, including two earlier candidate diagnostics, were
reclaimed under owned 240-second bounds. Final candidate controls supply the
CSV; seed words do not prove adjacent writes. No whole-image batch ran.

Existing [ABI](../../archive/lessons/bpf-call-abi.md) and
[input-path](../../archive/lessons/measurement-identity-drift.md) lessons record
the two fixes and retained failures; earlier loader stops remain distinct
from final verifier rejections.
