| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Prove used source/native fields through the existing scalar address ABI; whole 25-name pointer-layout entry group | Advanced 2, newly linked 2, lost 0; body admissions stay 4/4 | 64 compiled `__mark_reg_unknown` calls and 384 `mark_reg_invalid` calls; 416 BPF-load decisions per window match separate native Linux |

The shared source/verify/named-switch pipeline links both original entries, switches 2→0→2→0, checks 10 entry-byte states and restores both. Each of five compiled windows and one separate-native window accepts 224 programs and refuses 192, including stale-pointer controls. Another 192 procfs observations match. The frozen linked union grows 3,686→3,688; WK's per-function linked table independently includes both witnessed names at 3,688 ([readback](headline-readback.csv)); the containing compiler full run remains pending. [Functions](functions.csv), [runtime](live/functions.csv), [differential](differential.csv), [counts](counts.csv).

The compiler compares each accessed field's name, offset, width and complete leaf type, including through defined consumers. Changed unused children supply no accessed offsets. The native `bpf_verifier_env` name remains ambiguous; its address stays an integer, and every access still passes ordinary verification. No pointer capability or write authority is added. All 18 source inputs, body ELFs and authority tables match before/after. Dynamic offsets, pointer loads/escapes, bulk operations, recursive consumers and changed accessed fields retain their refusal.

The audit adds zero runtime checks. Restored closures retain 3/4 NULL comparisons and 43/59 root BPF slots plus a shared 5-slot reader; each private packet disappears. Cycles are unmeasured. [Costs](cost.csv). Controls: 96 field/typing checks, 25 packet controls with 29,477 native/compiled host state pairs, 36 forwarding checks and 17 transport checks. [Controls](control-counts.csv), [identities](identities.csv).

Regressions first: the newly reported `device_pm_move_to_tail` loss clears its undefined-operand NULL diagnostic through existing unmodified-C ABI preservation, then stops at missing `__srcu_read_lock`; admission is not recovered. [Readback](regression-readback.csv). The first arithmetic-only KVM run observes zero target calls and receives no target differential credit. [Retained stops](retained-stops.csv).

Raw: `results/v-entry-layout-proof-20261019/`. Canonical IR/BTF/images are borrowed. Hints remain paused; inferred/source-annotation/proposed hints: 0/0/0. No verifier, limit, kernel, KOperation or per-CPU changes.

Rule landed as `ece6f89cc`. All borrowed kit binaries match their saved pre-run hashes;[kit](baseline-kit-binaries.csv),[readback](borrowed-tool-readback.csv). Completed owned scratch was retired after this evidence push.

After ece6f89cc/088f1af0f and all32 report artifacts matched origin/main,retired the completed owned build/raw roots: 8092 regular files,82 symlinks,188157952 allocated path bytes(not net free space). No active reader or canonical input removed;owned build roots0. [Retirement](retirement.csv),[pushed readback](retirement-readback.csv).
