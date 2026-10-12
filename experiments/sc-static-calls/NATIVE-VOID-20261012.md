# Original void inline boundaries

Raw: `results/sc-native-void-20261012/` (compressed, retained).
[Key CSV](native-void-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Restore complete zero-argument void inline source frames | 0; scoped KVM pending | Prior compiler refuses the void boundary; 56 shared host checks pass, including seven altered/incomplete/escaped-frame controls |

The original source checksum, void prototype, full instruction graph, effects
and nonescaping intermediate values must match the retained native body.
Surrounding caller instructions remain compiled. No opcode/name-specific rule,
new KOperation, verifier change or execution is claimed. A separate image build
for the original IRQ-disable entry is in progress; WK's queued images stay fixed.
The four historical delay regressions and APIC's eBPF target sets remain open.
