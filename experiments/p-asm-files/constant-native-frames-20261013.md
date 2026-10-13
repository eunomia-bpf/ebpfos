# Constant native-frame arguments

Raw: `results/p-native-constant-frames-20261013/` (compressed).
[Key data](constant-native-frames-20261013.csv), [callers](constant-native-frames-20261013-callers.csv),
[paired observations](constant-native-frames-20261013-pairs.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Specialize original native effect frames to constant arguments; preserve discarded effects | WK pending; 94 additional imports across 58 callers, no previously restored call-count loss | 4,096 separate-native observations match after three constant faulting writes and a discarded faulting read per case; 71 host groups pass |

The single scoped cohort remains 344 real Linux callers. Restored frames rise
702→796; 254 partial or incompatible frames retain the existing path. Debug
constants propose substitutions; the executable graph must match after LLVM
constant folding. Undefined values refuse. Identical unfolded graphs remain
supported. Only pure, non-trapping result tails without escaping intermediates
may disappear; effects, attributes, clobbers, source identity and BTF ABI stay checked.
Computational assembly keeps its existing lowering. No new KOperation or image.

Both owned four-CPU/1-GiB KVM guests finish and exit with independent 240-second
limits. Original WRMSR/RDMSR recovery warnings are retained. Guards and buffers
match; LSTAR comparison covers its upper 32 bits because entry addresses differ
between images. This tests faulting writes and continuation, not valid MSR writes.
The initial discarded-read refusal and obsolete unused-result host expectation
remain in raw. The published compiler reproduces the executed object exactly.

Saved WK rows for these 58 callers contain 40 compiled bodies, 14 indirect-call
stops, three segment recovery stops and one RDPMC stop. These are prior first
stops, not current admission results. WK measures the next batch; image
`1cebc9028178` and its 125 registrations remain the handoff.
