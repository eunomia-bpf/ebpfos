# Zero-extent inputs at native entry

| Rule / whole class | Functions newly admitted | Differential test |
| --- | --- | --- |
| Reuse scalar address words for solely untrusted,zero-extent inputs;262 remaining argument refusals | Advanced1;body admitted0;newly linked1(`count_strings_kernel`);lost0. WK linked-table3699→3700 confirms the gain;scheduler gain0 | 22 host controls/1283 native state pairs match. Five real entry-byte checks pass;new body calls0. Representative KVM differential andWK full acceptance remain open. |

Raw:`results/v-entry-probe-words-20261019/`. Shared `rt.py source` compiles253/262 unmodified configured-C bodies andadmits248;entry preparation applies the rule to3 inputs. A sole `arg:untrusted` void/primitive input has0 memory extent. Preserve all uses,including generated loop state;ordinary verification checks the scalar ABI. Typed objects,stronger contracts andexisting compiled callers retain their interfaces. Of46 offered entries,the same45 load refusals remain;one cold refusal becomes a link. [Functions](functions.csv),[contracts](contracts.csv),[before](before/outcomes.csv),[after](after/outcomes.csv).

Shared named switches1→0→1→0 restore original bytes;288 ordinary workload observations match separate native,butnew-body execution isunwitnessed. Native-call body bytecode isidentical;the admission wrapper adds1 load slot. Added NULL/bounds checks0;cycles unmeasured. Source pin3f2ed0c4c,LLVM18.1.3/BPFv4,Linux7.1.8#6,4CPU/4GiB;inherited1M/2048 limits unchanged. Prior59 V loss names unchanged;current WK prefix0 complete losses. No hints,per-CPU,KOperation,kernel orverifier change;canonical assets borrowed. [WK link readback](wk-link-confirmation.csv),[cost](cost.csv),[controls](final-controls.csv),[regressions](wk-readback.csv),[retained diagnostics](retained-stops.csv),[identities](identities.csv).

Afterc4f2f7381 and all52 report artifacts matched origin/main,retired the completed owned build/raw roots: 48462 regular files,829 symlinks,763904000 allocated path bytes(not net free space). No active reader or canonical input removed;owned build roots0. [Retirement](retirement.csv),[pushed readback](retirement-readback.csv).
