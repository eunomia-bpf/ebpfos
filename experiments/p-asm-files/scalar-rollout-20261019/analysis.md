| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Infer source-typed Boolean scalar native contracts; apply to the complete saved import cut | Advanced 2, admitted 2, lost 0 in matched 15; **newly linked 2** | Shared 15→0→15→0, 75 byte checks, six native-equal KVM BusyBox windows; 31 scalar-family host cases |

Raw: `results/p-scalar-rollout-20261019/`. [All 15 outcomes](outcomes.csv): `bpf_allow_tail_call_in_subprogs` and `bpf_verifier_inlines_helper_call` newly link; all 13 linked controls retain. Frozen historical union 3,612→3,614, not simultaneous residency. Both new bodies have **0 observed calls**; function-level equivalence and per-call cost remain unmeasured. [Live receipts](live/readback.csv), [counts](counts.csv).

All [222 saved objects](saved-objects.csv) expose [67 missing function imports](native-import-audit.csv). The generic scalar rule now accepts LLVM i1 only through the existing original-source Boolean ABI check. Two helpers qualify; the other 65 remain refused. [Catalog](registry-parity.csv) grows 89→91 records without loss; both actual native C bodies compare unchanged ([parity](body-parity.csv)). [31 family cases and 65 ABI controls](test-suites.csv) pass, including non-Boolean source-width refusal. The final tested, frozen and image-producing source hashes match ([identities](identities.csv)).

Captured JIT has plain direct native calls to both new helpers ([all caller calls](direct-calls.csv)); two existing memory-read subprogram calls remain per caller. This is code inspection, not a cost or execution measurement. Kernel7bd, verifier/context checks and budgets stay unchanged; no new KOperation or separate whole-image batch. The nine current P/V regressions remain covered by the [pushed recovery evidence](../xdp-regression-20261019/current-regressions.csv); no new regression execution is claimed. PoCs 2/4 remain unaccepted.

Before this build, two previously pushed P receipt archives were retired (495,404,069 bytes); their analyses and extracts remain, while those historical archive members are no longer available ([retirement](old-archive-retired.csv)). Current raw outputs were retired after this analysis and its extracts were pushed; the checked compressed archive remains.

After 2111f0912 analysis/CSV push, retired 16733 owned raw/build paths (642,068,480 allocated path bytes, not a net freed-space measurement); 2851 retained source/payload hashes and the 15-entry/75-byte-check readback pass. Both KVM arms remain in one checked compressed archive; two P roots remain below 3 GB. [Retirement](retirement.csv), [archive](retained-archive.csv), [readback](retirement-readback.csv).

After both evidence and retirement extracts were pushed, the compressed raw archive was retired to fit the next ABI-class step. The analysis/CSVs and reusable image/payloads remain; these historical raw members are no longer available. [Retirement](../record-imports-20261019/old-archive-retired.csv).
