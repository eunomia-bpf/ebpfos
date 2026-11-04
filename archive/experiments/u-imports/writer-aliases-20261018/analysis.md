# Keep replaceable alias writers unresolved

**New original admissions 0; new links 0; annotations added 0 (total 1).**
The largest loaded-pointer class remains open: the preceding complete spinlock
comparison retained 206 trust refusals. Checking its every-writer prerequisite
exposed a compiler correctness bug. Stripping all aliases before examining a
call erased a weak alias's replacement point. Its currently available body
could then incorrectly close pointer-field and global-pointer-cell writer facts.

The generic [source-call rule](../../../../tools/componentizer/idioms/source_memory_effects.h)
now checks every alias binding before following it. Replaceable or unavailable
bindings remain unresolved writers. Fixed aliases, fixed alias chains and
equivalent weak-ODR bindings retain the existing exact prototype/body checks.
Call-site `memory(none)` and `memory(read)` cannot waive a replaceable writer.
This changes compiler proof accounting; it changes no source operation,
write permission, verifier rule, kernel configuration or budget.

| Check | Result |
|---|---|
| Nine field-writer controls | Three unsupported candidates withdrawn; 36 authority/report tables unchanged |
| Global cells and argument inference | 81 checks pass; old classifier fails the three replaceable-alias cases |
| Other host controls |18 call-effect,55 pointer-field and11 existing-hint cases pass |
| Retained original functions, fresh KVM |8/8 independently admit with their global roots |
| Separate native/compiled private records |2,048 exact matches;0 differences;1,024 results change under linker replacement |

[Field controls](field-controls.csv), [host checks](checks.csv),
[named regressions](regressions.csv), [every differential case](differential.csv).
The old classifier also fails the direct weak-alias regression. A read-only
query of the canonical source finds 8 aliases, one replaceable, and 0 direct alias
calls. It changes 0 observed source calls and predicts no admission gain from
this repair. This is not a new whole-image compilation/admission batch.
[Source query](source-query.csv), [counts](counts.csv).

The representative fixture compiles the same C record update and its strong
linker-selected writer to native code and BPF. The selected writer conditionally
stores NULL; the local weak-alias body does not. Independent models check
pointer identity/NULL, counters, payload and surrounding words. The configured
ordinary syscall BPF entry admits at 193 processed instructions under the
unchanged 1,000,000 limit. These are private records, not original Linux entries
or a proof of arbitrary object lifetime. The eight original regressions replay
retained ELF/authority inputs; they are not fresh compiler outputs.

All execution uses real four-vCPU KVM and the same Linux 7.1.8 #6 admission image;
native Linux runs separately. LLVM 18.1.3/BPFv4; the image retains its approved
typed-store/global-contract extensions and inherited 2,048-subprogram allowance
(upstream 256). No allowance changes here. [Actual identities](identities.csv).
There are six boots including failed/transport attempts. Two initial socket
loads return EINVAL before verification on CONFIG_NET=n, with both the older
and freshly built libbpf. Changing the fixture to the configured syscall type
admits; rebuilding libbpf alone did not repair the failure. The first native
serial export is damaged by a shutdown notice despite its zero-error summary.
A fresh native guest with a flush interval supplies all 2,048 intact comparison
rows; the earlier raw is preserved, without filtering it into a passing result.
An initial invalid alias-chain fixture and missing libbpf output directory are
also retained as setup failures.

Raw source/tools, all failed attempts, complete verifier output and replay:
`results/u-writer-completeness-20261018/`. Successful comparisons use
`differential-native-flush/native.serial.log.gz` and
`differential-syscall/compiled.serial.log.gz`; original receipts are under
`regressions/kvm/`. No mutable-field read is promoted and no field hint is
accepted. Whole-image acceptance by WK, construction/publication/deletion phases
and modeled lifetime remain open. No timing or original-entry execution is
claimed. One owned build remains pending publication and retirement.

Both complete replay archives pass member-by-member and live-input readback.
[Archive identities](archives.csv) retain the compiler snapshots, executables,
fixtures, sources, all KVM attempts and full refusal/transport evidence. No raw
or build file has been removed at this checkpoint.

After source/analysis commit`49ede71a4` reached origin/main, both complete
archives and all live captured members were checked again, with no active build
reader. Retired 966 owned build files/2 links
and 1585 captured raw files (75,882,843
logical bytes). The checked compressed replay remains; no foreign path was
removed. [Retirement](retirement.csv). U build trees remaining0.
