| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain inputs preserved by all seven existing bit-update proof/native recipes | 0 originals claimed; WK pending | 32,780 KVM/native comparisons, 524,480 complete result words, zero differences; both unbounded-index controls refuse |

JIT **147→141 instructions, 566→548 bytes**: six redundant copies into the bit-index argument register disappear. [Every instruction](jit-instructions.csv), [counts](counts.csv), [checks](checks.csv), [BPF code](bpf-code.csv), [identities](identities.csv). The eight-recipe family includes the unchanged bit-test control. All 984 field/register/default-ABI controls and four focused MC test methods pass. Ordinary calls retain their clobbers. Existing scratch poststates, pointer checks, recipes, verifier and native image are unchanged.

The selected `init_rt_rq` diagnostic retains identical 37-slot BPF code; no original execution/admission gain is inferred. Duplicate-counter reuse, a latch rewrite and a range assumption also save no instructions there and are discarded. The counter and latch controls each have 32,780 matching KVM comparisons; the range-assumption check is host-only. These are discarded diagnostics. No timing study or whole-image/module batch ran.

Raw `results/p-loop-counter-reuse-20261016/` includes those initial diagnostics, the component-map ownership refusal (zero checked instructions), and final `bit-arguments-ordinary` evidence. Final credit uses ordinary syscall loads, LLVM18.1.3/v4 and the borrowed P7321 L1 image `7619d6a242d9`; its historical 2,048-subprogram setting is unchanged. This one-program family does not establish upstream-stock equivalence or scheduler activation. Reproduce the bit family with `run.py --work … --raw … --kernel-build … --libbpf …`.

After publication `f94848d2c`, retired 213 inactive files / **86265856 allocated bytes**, with zero open readers. [Receipt](retirement.csv). The [private-index refresh](git-index-refresh.csv) is host Git housekeeping, separate from guest results.
