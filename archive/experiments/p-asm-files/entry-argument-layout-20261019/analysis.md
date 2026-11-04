| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Audit unused nested pointers as scalar address registers | Admitted 0; advanced 1; newly linked 1: shmem_writeout; lost 0 | 20 host controls; 24,576 KVM native/scalar ABI pairs match |
| Build current entry tools with shared pipeline aliases | No new rule credit for lookup_one_common | 11 prior links retained; 13 active together and restored; 65 byte checks |

Raw: `results/p-entry-argument-layout-20261019/`. All 7 admitted caller objects reverify unchanged; 4 prepare and 2 link. The published 3,695-name baseline already includes lookup_one_common, so only shmem_writeout adds a whole-image name. This is not 3,696 jointly active functions. [Headline](headline.csv), [outcomes](outcomes.csv), [audits](audits.csv), [readback](live/readback.csv), [family](family.csv), [identities](identities.csv), [tested code](tested-code.csv).

The rule requires an unused i64 formal and matching nominal/qualified pointer chains. It adds no instructions, memory extent or pointer capability. Current checked-forwarding headers clear 3 older audit refusals; the existing builder preserves all 5 targets and KERNEL_SRC, adding 2 pipeline aliases. Its final 3 consumed binaries match the KVM-tested binaries exactly.

Two sleepability refusals and 3 argument-zero refusals remain. [Runtime stops](runtime-refusals.csv), [setup failures](setup-failures.csv), [controls](controls.csv), [regressions](regressions.csv). The ABI family compares independent x86 native/scalar executables in KVM; individual eBPF replacement-root execution/equivalence and cost remain unmeasured. PoCs 2/4 are unaccepted. No kernel/verifier/context/budget change. Canonical inputs were borrowed; raw stays until evidence push.

After f81076f26b analysis/CSV push, retired 512 completed raw/build paths and 5439488 allocated path bytes (not net freed). All 43 retained hashes and the 13-link/65-byte-check readback pass; canonical inputs are untouched. [Retirement](retirement.csv), [retained readback](retained-readback.csv).
