# Generic native cohort owner

Latest completed measurement: [new-pin C++ round](#new-pin-c-round-on-e8e-2026-10-06),
**23 clean running / 26 bound / 23 exercised**, with zero counted fallbacks.
All 1,020 canonical roots were rebuilt for the matching e8e943776 runtime image:
839 emitted objects, 26 stock admissions and 5,296 compiled root calls.

`route_registry.cpp` emits one 48-byte binding record from each native bridge's
compiler metadata: source name, slot storage, compiled/fallback counters,
resolved native BTF ID and source role. Weak/strong records share a COMDAT;
their relocations select the winning native storage. Entry/binding passes
preserve weak linkage and source native target constraints. Semantic source
attributes are not copied to the effectful bridge.

`cohort_bindings.c` is a built-in KVM test owner. Its ioctl interface accepts
a function name and published object handle, never a code address or manual
prototype. `build_native_cohort.py` archives the frozen kernel revision and
runs normal Clang/Kbuild with entry, binding and registry passes in one reused
output directory, without modifying the kernel submodule.

`prepare_native_runtime.py` invokes C++/libbpf tools to obtain runtime BTF,
native symbols and KOperation IDs from the instrumented image. Source ABI
and source roles stay frozen at the canonical pin. Numeric runtime IDs and
addresses must come from the image that actually executes; instrumentation
changes them. Python performs no signature analysis or code generation.

`compose_admitted.c` reloads exact accepted ELFs, leases precisely their used
maps, publishes all accepted providers, and binds compiler-generated storage.
Its second program-info query clears output lengths before requesting map
IDs. It records actual loaded programs. After the counter window it clears
each binding, quiesces its root, and resumes the control session before
quiescing the next root. Roots stay alive until the guest ends. Output is
compared after drain.

## Completed round: c58c6a6dc, 2026-10-05

Frozen canonical inputs: `/workspaces/canonical/20261005-c58c6a6dc/`,
**1,016 functions / 113,133 trace events**, kernel
`c58c6a6dce8649c64c758ad2382f8936bef84475`, LLVM 18.1.3 and C++ snapshot
`6928c24a`. The frozen TSV matches the published cohort byte for byte.
Native bindings and the generic owner are compiled into that same kernel
revision. The actual executed image is
`.build/r-c58-route/native/kernel-build/arch/x86/boot/bzImage`, SHA-256
`005b5129022c0ed77bda9a19c7fa55b38cf2251826bafa27d3a12579d43f8af0`.
It differs from the source pin's uninstrumented image; raw commands and image
hashes identify the real guest, not just its source inputs.

| Measurement | Functions / calls |
|---|---:|
| Cohort | 1,016 |
| Built once in executable form | 743 |
| Stock load attempts | 743 |
| Stock admitted | 10 |
| Reloaded / bound / running / exercised | 10 / 10 / 10 / 10 |
| Compiled calls | 977 |
| Native fallbacks | 0 |
| BusyBox output identical to native | yes |

Both completed guests used real KVM, **four vCPUs and 3 GiB**. The second
guest reloads exactly the ten admitted objects on the same image, with no
post-codegen transformation. Native and composed workload:

```sh
/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello'
```

The guest compares captured stdout with BusyBox `cmp`; `first_divergence=-1`,
`COMPOSED_GUEST_EXIT 0` and `F_GUEST_END` are present. Every admitted provider
received compiled calls and zero fallbacks:

| Function | Compiled calls |
|---|---:|
| __accumulate_pelt_segments | 10 |
| arch_cpu_idle_exit | 52 |
| arch_scale_freq_tick | 100 |
| fault_in_kernel_space | 229 |
| irq_fpu_usable | 2 |
| is_mergeable_anon_vma | 5 |
| mm_free_global_asid | 6 |
| rcu_is_cpu_rrupt_from_idle | 478 |
| special_mapping_close | 18 |
| vruntime_eligible | 77 |

Counters include control boundaries and background activity during the
window; 977 is not an exclusively BusyBox-origin call count. No composed
trace denominator was collected (`trace_calls=0`). This workload equality
check is not a general correctness or fault-injection proof. The full cohort
run does not inject rollback faults; focused S/I tests cover those separately.

### First end-to-end failures

| First stage | Functions |
|---|---:|
| Running | 10 |
| Load / verifier | 371 |
| BTF resolution | 276 |
| ELF open | 85 |
| Codegen | 151 |
| Entry | 65 |
| Link | 45 |
| Extract | 11 |
| Lower | 2 |

Leading classes: missing extern variable BTF 268, denied native kfunc 181,
missing object BTF 79, other/interleaved verifier 72, typed container offsets
57. All original diagnostics remain available; the 72 group is not treated
as a precise semantic classification. Forty-four compiler link failures
include native LTO suffixes changed by instrumentation; no guessed symbol
matching or old-image address substitution was added.

Raw `results/r-unified-c58-20261005/` contains the complete build/outcome table,
stock guest and 743 verdicts, `composed/guest.log` and counters, actual guest
commands/image hashes, `first-stage-counts.json` and `report/summary.json`.
Finished large compiler logs are compressed; images and IR stay under `.build`.
The executed image, BTF, exact objects and shared cut inputs are retained.

**Movement: unified composed 0 -> 10 (+10).** Prior completed unified round
was 779 built / seven admitted on the 1,015-function de109 cohort; current
supporting counts are 743 / ten. Cohort, image, compiler and runtime bindings
changed, so this is not an isolated optimizer or verifier gain. Historic
redirection count 31 is a different route. Newer M2 pins published during
this round require their own frozen matching run.

## Earlier blockers and fixes

The de109 native attempt stopped after missing owner headers, duplicate weak
bindings and a pre-init boot fault. On explicit resume, early serial output
identified SIMD in generated pointer checks before kernel FPU setup. The C++
binding pass now preserves native CPU/features/tuning, no-implicit-float and
no-red-zone (`6928c24a`); six host tests include optimized checks without SIMD.
The fixed c58 image boots and completes the measured KVM round above.
Raw boot diagnosis: `results/r-native-boot-20261005/`.

This resumed composition encountered map-info `EFAULT`, then a held quiesce
session (`EBUSY` on the next root), before the third attempt completed.
The retained driver fixes both generic control operations; preceding failed
logs remain in `composed-before-info-reset/` and `composed-before-resume/`.

## Latest completed round: 5ed9fab6c, 2026-10-05

`run_native_round.py` drives the whole round from one prepared recipe: native
ABI, native Kbuild, actual-image metadata, full cut, one BPF build, stock
admission of every object, composition of every admission and reporting.
Frozen source pin `/workspaces/canonical/20261005-5ed9fab6c/` contains **993
functions / 106,551 trace events**; LLVM 18.1.3 / C++ snapshot `82dea67e`.
I's identity resolver landed after extraction started and is not included in
this frozen recipe. Newer pins and compiler changes require another round.

Actual executed image:
`.build/r-5ed-route/native/kernel-build/arch/x86/boot/bzImage`, SHA-256
`9a64073c50455026d8368705c0f8bd7652c2c3b62d93c3ca803075d427bcd876`.
Its source kernel revision is `5ed9fab6cc7b45326e5c9968207a7a4ec5173f55`;
it includes the LLVM native bindings and generic owner. Source pin image
`26adb9bd…` is an input, not this executed instrumented image. Runtime
metadata comes from the latter; source ABI and cohort remain frozen.

| Measurement | Functions / calls |
|---|---:|
| Cohort | 993 |
| Built / stock load attempts | 730 / 730 |
| Stock admitted / exact-object reload | 12 / 12 |
| Bound / exercised | 12 / 12 |
| Clean end-to-end running (no native fallback) | **11** |
| Compiled calls across all bound providers | 1,241 |
| Native fallbacks | 17 |
| BusyBox stdout identical to native | yes |

Both completed guests used real **four-vCPU / 3 GiB KVM** and the same actual
image. The workload is the shell/cat command above; captured outputs compare
identically (`first_divergence=-1`, `COMPOSED_GUEST_EXIT 0`, `F_GUEST_END`).
All bindings were cleared and roots drained/resumed. Every admitted object
was bound; none was excluded to obtain output equality.

| Function | Compiled calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 10 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 103 | 0 |
| arch_scale_freq_tick | 160 | 0 |
| fault_in_kernel_space | 228 | 0 |
| irq_fpu_usable | 2 | 0 |
| is_mergeable_anon_vma | 5 | 0 |
| mm_free_global_asid | 6 | 0 |
| rcu_is_cpu_rrupt_from_idle | 622 | 0 |
| sigaction_compat_abi | 2 | **17** |
| special_mapping_close | 18 | 0 |
| vruntime_eligible | 81 | 0 |

`sigaction_compat_abi` remains a workload-stage `native_fallback` failure,
excluded from the clean running count despite two compiled calls. The raw
run establishes fallback and output equality, not the cause of its faults.
Counter windows include background/control calls. This runner measures no
trace denominator or native-import count: those fields are now absent from
the C protocol and unknown in the report. This is no general correctness or
fault-injection proof.

First end-to-end stages: **11 running / 409 verifier / 308 resolve / 141
codegen / 65 entry / 45 link / 11 extract / 2 lower / 1 workload**, totaling
993. No object fails ELF opening. Leading classes: missing extern variable
BTF 297, native kfunc permission 216, other/interleaved verifier 85,
typed-container offsets 46. All diagnostics are retained.

Raw `results/r-unified-5ed-20261005/`: complete `build.tsv`, `stock-loads.tsv`,
`guest.log`, `composed/guest.log`, actual guest commands/image hashes,
`round-summary.json`, `first-stage-counts.json` and `report/summary.json`.
The final report was replayed from completed logs after fixing a double
workload join: stock admission now advances to composition once, retaining
observed fallback failures. No VM retry or verdict change. Forty-six reporting
regressions pass; the exact full round exercised the orchestration command.
The restoration snapshot found zero of the 82 removed Python paths present.

**Measured movement: clean unified running 10 -> 11; bound 10 -> 12;
compiled 743 -> 730; admitted 10 -> 12.** Cohort, image and compiler changed
from c58, so these are successive measurements rather than paired gains.

## Completed round: a306306fe, 2026-10-05

Frozen `/workspaces/canonical/20261005-a306306fe/`: **1,020 functions /
108,363 source trace events**, LLVM 18.1.3, committed C++ snapshot `0a66e466`.
This includes V's exact native pointer identities and I's callback identity
resolution. Normal native Kbuild uses I's upstream global-variable BTF
emission (`3be0319b`); no native tracing-import authority table is generated
in this round. `--build-btf-tools` builds inventory tools without enabling
the provisional authority re-cut. All selected functions remain accounted for.

The actual instrumented image is
`.build/r-a306-route/native/kernel-build/arch/x86/boot/bzImage`, SHA-256
`4be0eb836596faa9b097c973b4a2295f9695d4f368c7ddc7f6e99a3b0b7d3243`.
It uses kernel `a306306fe3480ae2c6ec709ad8f51fe78794d5a6` with C++ native
bindings and the generic test owner. Final-image BTF, addresses and KOperation
IDs feed the cut and BPF build; source ABI/cohort stay frozen. Later canonical
pins and compiler commits are excluded from these objects.

**758 built / 758 stock-load attempts / 17 admitted / 17 exact-object reloads
and bindings / 15 exercised / 14 clean running**, in real four-vCPU / 3 GiB
KVM. BusyBox stdout is identical to native, `first_divergence=-1`, guest exit
zero. Every binding clears, drains and resumes before comparison. No fault
injection, partially effectful replay safety or general correctness proof is
established. Counter windows include control boundaries and background calls;
trace share and native-import counts remain unknown.

| Function | Compiled calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 10 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 57 | 0 |
| arch_scale_freq_tick | 75 | 0 |
| choose_idle_cpu | 20 | 0 |
| d_op_flags | 4 | 0 |
| fault_in_kernel_space | 229 | 0 |
| inode_just_drop | 4 | 0 |
| irq_fpu_usable | 2 | 0 |
| is_mergeable_anon_vma | 5 | 0 |
| kernfs_active | 0 | 0 |
| mm_free_global_asid | 6 | 0 |
| rcu_is_cpu_rrupt_from_idle | 475 | 0 |
| sigaction_compat_abi | 2 | 17 |
| special_mapping_close | 18 | 0 |
| tracefs_d_revalidate | 0 | 0 |
| vruntime_eligible | 78 | 0 |
| **Total** | **989** | **17** |

`sigaction_compat_abi` is excluded from clean running because of its fallbacks;
`kernfs_active` and `tracefs_d_revalidate` are excluded because they were not
exercised. Installation alone no longer earns execution credit.

First end-to-end stages: **14 running / 658 verifier / 82 resolve / 179
codegen / 70 entry / 1 link / 11 extract / 2 lower / 3 workload**, totaling
1,020. The single link failure is libbpf call relocation, not compiler linking.
Zero objects fail ELF opening. Leading classes: native kfunc permission 332,
other/interleaved verifier 174, missing variable BTF 53, typed-container
offsets 49. Variable-BTF failures fall from 297 to 53; the native import
permission cluster is now the largest admission barrier.

Raw `results/r-unified-a306-20261005.tar.gz`: `build.tsv`, `stock-loads.tsv`,
`guest-wire.log`, `guest.log`, `composed/guest.log`, actual commands/hashes,
`round-summary.json`, `report/first-stage-counts.json`, `report/end-to-end.tsv`.
The first host decode stopped after the completed stock guest: RCU warnings
interrupted two base64 frames. Recovery preserves warnings and validates both
gzip CRCs; `--replay-guest` records all 758 verdicts without another boot.
`report-only` then records the completed composition. Original failure logs
remain, 49 reporting tests pass, and zero of the 82 removed generators are
present. No generator was restored or invoked.

**Successive measurement movement vs 5ed: built 730 -> 758 (+28), admitted
12 -> 17 (+5), bound 12 -> 17 (+5), exercised 12 -> 15 (+3), clean running
11 -> 14 (+3).** Cohort, image metadata and compiler changed; this is not a
paired gain. Compiled-call totals 1,241 -> 989 reflect different measured
windows, not lost-call evidence. Native fallbacks remain 17.

## Latest completed round: 26081f95a, 2026-10-05

Frozen `/workspaces/canonical/20261005-26081f95a/`: **991 functions /
106,078 source trace events**, kernel
`26081f95a6968db2e97d83665eb1436755f3baf5`, LLVM 18.1.3 and C++ snapshot
`17f92ccf`. This round integrates U's generated tracing-import authority
through normal native Kbuild (`073d922a`). Source ABI and cohort remain frozen;
the actual instrumented image supplies BTF, native addresses and KOperation IDs.
Later S/I/U changes and later canonical pins are excluded.

The executed image is
`.build/r-260-route/native/kernel-build/arch/x86/boot/bzImage`, SHA-256
`2c04bcab871fb53b8f7239be0351d7d769e3aca05d0d52c0e5628ce6db01cbc9`.
It contains the generated native bridges, generic owner and 27 eligible
tracing imports. Its BTF-derived authority include matches the bootstrap
include byte for byte. It differs from the uninstrumented source-pin image.

| Measurement | Functions / calls |
|---|---:|
| Selected cohort | 991 |
| Available cut units | 179 |
| Built / stock-load attempts | 143 / 143 |
| Stock admitted / exact-object reloads / bound | 22 / 22 / 22 |
| Exercised / clean end-to-end running | 19 / **18** |
| Compiled calls / native fallbacks | 6,629 / 17 |
| BusyBox stdout identical / first divergence | yes / -1 |

Both real KVM guests use **four vCPUs and 3 GiB** on the same image. All
emitted objects reach stock admission; all accepted objects are loaded and
substituted together without a second route build or ELF rewriting. Both
QEMU exits are zero. `COMPOSED_GUEST_EXIT 0` and `F_GUEST_END` are present;
all bindings clear, quiesce/drain and resume before output comparison.

| Function | Compiled calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 12 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 115 | 0 |
| atime_needs_update | 39 | 0 |
| can_vma_merge_left | 30 | 0 |
| can_vma_merge_right | 18 | 0 |
| check_vma_flags | 12 | 0 |
| choose_idle_cpu | 44 | 0 |
| d_op_flags | 4 | 0 |
| fault_in_kernel_space | 227 | 0 |
| inode_just_drop | 4 | 0 |
| io_serial_in | 800 | 0 |
| io_serial_out | 4,317 | 0 |
| irq_fpu_usable | 1 | 0 |
| is_mergeable_anon_vma | 0 | 0 |
| kernfs_active | 0 | 0 |
| rcu_is_cpu_rrupt_from_idle | 848 | 0 |
| sigaction_compat_abi | 2 | **17** |
| special_mapping_close | 18 | 0 |
| tracefs_d_revalidate | 0 | 0 |
| vma_wants_writenotify | 22 | 0 |
| vruntime_eligible | 112 | 0 |
| **Total** | **6,629** | **17** |

The three uncalled bindings and `sigaction_compat_abi` are excluded from the
18 clean running functions. Counters include control boundaries/background
activity; native-import counts and executed-trace share are unknown. This
one workload establishes output equality, not general correctness or safe
replay after partially effectful faults. No fault injection was performed.

First end-to-end stages: **812 extract / 118 verifier-load / 18 codegen /
17 entry / 3 resolve / 1 lower / 4 workload / 18 running**, totaling 991.
All 812 extraction failures are unavailable native imports: **808 first
blocked by `write_ibpb`, two by `asm_load_gs_index`, two by
`blake2s_compress_avx512`**. `write_ibpb` has a native address in the C++ cut
but no admitted native import; the generic assembly import/authority path is
the next large barrier. Leading later classes are other/interleaved verifier
51, typed-container offsets 21, bounds/loops nine, scalar-for-pointer eight,
incomplete BTF arguments six. Native kfunc permission remains three; missing
variable BTF three; no ELF-open failure or pending stock verdict.

The orchestrator previously selected source BTF for final authority checks.
It now uses `runtime_btf` for native authority and field declarations, keeping
source BTF for ABI validation. One extraction was interrupted before codegen
or a guest run; `--reuse-native-build` resumed the frozen source recipe and
actual image without repeating bootstrap/Kbuild. The corrected authority
include remained identical, so this repair alone has no measured count gain.
Five host orchestration regressions pass. The printed round result now
includes full first-stage totals and output divergence, and distinguishes
stock admissions from composition reloads.

Raw **`results/r-unified-260-20261005.tar.gz`**: `build.tsv`,
`stock-loads.tsv`, both raw/decoded guest logs and actual commands/image hashes,
`round-summary.json`, `report/end-to-end.tsv`, `report/import-hubs.tsv`,
`report/first-stage-counts.json`, interrupted extraction logs and host tests.
No removed generator was restored or called; the snapshot finds 0/82 present.
Completed results are archived. Own obsolete bitcode/output/source snapshots
were removed; shared cut inputs and exact BPF objects remain available.

**Successive movement vs R a306: built 758 -> 143 (-615), admitted/bound
17 -> 22 (+5), exercised 15 -> 19 (+4), clean running 14 -> 18 (+4).**
Compiler coverage falls because the explicit authority cut retains/rejects
otherwise unavailable imports before codegen; those roots stay counted at
extraction. Cohort, image, compiler and cut configuration changed, so this is
not a paired gain. Compiled calls 989 -> 6,629 reflect different windows,
including serial I/O; native fallbacks remain 17.


## Latest completed round: c775e673d, 2026-10-05

Frozen source pin `/workspaces/canonical/20261005-c775e673d/`:
**1,009 functions / 109,951 source trace events**. Kernel
`c775e673d54f00c2f58ebe32889e535c8271d96c`, LLVM 18.1.3,
C++ snapshot `e89cec600f66895a3973398c1872b7b0ce537cba`.
R reused U's completed matching native build, copied unchanged into
`.build/r-c775-route/native-image/`; no additional kernel build or submodule
edit. Its executed `arch/x86/boot/bzImage` SHA-256 is
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
This is the instrumented image, not the uninstrumented source pin's binary.
Producer commands, frozen cohort and effective compiler recipe accompany
both guest commands and image hashes in the raw archive.

The orchestration now supports `--keep-native-cut`: C++ still emits the
conservative native authority table, but every available native-cut unit
reaches real-entry compilation instead of an authority re-cut discarding
roots beforehand. The stock verifier decides admission of the emitted form.
The image still registers only **27 typed imports**; its include matches
R's live-BTF authority include byte for byte. No unavailable import was
silently authorized, no second route object was built, and no ELF was edited.
`run_native_round.py --native-build PATH` consumes a completed matching
instrumented image read-only, resolving runtime IDs from its actual BTF.

| Measurement | Functions / calls |
|---|---:|
| Source cohort / available cut units | 1,009 / 998 |
| Built once / stock load attempts | 747 / 747 |
| Stock admitted / exact-object reloaded / bound together | 19 / 19 / 19 |
| Exercised / clean running | 17 / **16** |
| Compiled calls / counted native fallbacks | 3,881 / 17 |
| BusyBox stdout identical / first divergence | yes / -1 |

Both guests completed on real **four-vCPU / 3 GiB KVM**, QEMU exit zero,
`F_GUEST_END` present; the composed loader returns zero. Each provider binding
is cleared and its epoch quiesced/resumed before comparison. The workload is
the same `echo EBPFOS | busybox cat; busybox cat /hello` shell command. Output
equality is measured after all bindings have been installed together.

| Function | Compiled calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 8 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 78 | 0 |
| arch_scale_freq_tick | 106 | 0 |
| choose_idle_cpu | 22 | 0 |
| d_op_flags | 4 | 0 |
| fault_in_kernel_space | 228 | 0 |
| inode_just_drop | 4 | 0 |
| io_serial_in | 413 | 0 |
| io_serial_out | 2,242 | 0 |
| irq_fpu_usable | 2 | 0 |
| is_mergeable_anon_vma | 5 | 0 |
| kernfs_active | 0 | 0 |
| mm_free_global_asid | 5 | 0 |
| rcu_is_cpu_rrupt_from_idle | 643 | 0 |
| sigaction_compat_abi | 2 | 17 |
| special_mapping_close | 18 | 0 |
| tracefs_d_revalidate | 0 | 0 |
| vruntime_eligible | 97 | 0 |
| **Total** | **3,881** | **17** |

`kernfs_active` and `tracefs_d_revalidate` were bound but uncalled.
`sigaction_compat_abi` made two compiled calls and all 17 fallbacks. These
three are excluded from the 16 clean running functions. Counters include
control/background activity, particularly serial I/O; native import counts
and composed trace share were not measured. This workload is not a general
correctness proof or a fault-injection/partially-effectful replay proof.

First end-to-end stages: **660 load / 178 codegen / 71 entry / 67 resolve /
16 running / 11 extract / 3 workload / 2 lower / 1 link**, totaling 1,009.
Largest first-failure cluster: **native kfunc permission 322**; conservative
registration does not cover these imports. First denied names include
`_raw_spin_lock` 31, `_raw_spin_lock_irqsave` 14 and `_raw_spin_lock_irq` four.
The next generic work needs compiler-visible locking/effect/lifetime
contracts or compilation of those bodies, not broader unproved authority.
Other/interleaved verifier diagnostics 182 remain an explicitly imprecise
cluster; typed-container offsets 49; missing variable BTF 38; extern BTF
mismatch 29. Compiler failures include residual inline assembly 53, call
argument limit 39, nonstruct pointer results 26 and stack limit 21.
There are no pending stock verdicts or ELF-open failures.

Stock raw serial output contains two RCU stall warnings interleaved with
compressed case logs. The retained console recovery records both warnings,
checks gzip CRCs, and recovers all 747 verdicts without parse errors. The
composed console needs no recovery. One earlier extraction was interrupted
before codegen/KVM and restarted from the same frozen recipe/image; its
partial logs are retained without measurement claims. Six host orchestration
regressions pass, including preserving full-cut units while still emitting
authority. No deleted Python generator was restored or invoked (snapshot
0/82); all production steps use C++ LLVM/libbpf.

Raw **`results/r-unified-c775-20261005.tar.gz`** contains all compiler
failure logs (including LLVM diagnostic IR dumps), `build.tsv`,
`stock-loads.tsv`, raw/decoded guests, actual commands/hashes, producer
metadata, per-provider counters, output comparison, recovery diagnostics,
`round-summary.json` and `report/end-to-end.tsv`. Large build IR and images
remain under `.build`, and cold completed outputs/results are compressed.

**Successive movement vs R 260: built 143 -> 747 (+604), admitted/bound
22 -> 19 (-3), exercised 19 -> 17 (-2), clean running 18 -> 16 (-2).**
Cohort, image, compiler and authority-cut configuration changed, so this is
not a paired gain. Four previously clean roots now fail native import
permission (`can_vma_merge_left/right`, `check_vma_flags`,
`vma_wants_writenotify`); `atime_needs_update` now fails aggregate return
codegen. Three new clean roots are `arch_scale_freq_tick`,
`mm_free_global_asid`, and the previously uncalled `is_mergeable_anon_vma`.
The full-cut orchestration exposes the actual admission wall while preserving
the running metric: **16 clean composed functions** this round.


## Latest completed round: 6dffecb30, 2026-10-05

Frozen source pin `/workspaces/canonical/20261005-6dffecb30/`:
**994 functions / 106,494 source trace events**; Linux 7.1.8,
kernel `6dffecb3079054ffbb5fdc1e00c6edbb8cd602f0`, LLVM 18.1.3,
C++ snapshot `cabdff8f5a6e2baf015c43435986b1376e27e805`.
Later S packed-ABI/caller/pointer entry changes, LK subprogram-symbol
integration, native flexible-array metadata and newer canonical pins are
excluded. The native build uses the default whole-link scalar metadata and
pahole wrappers; actual BTF and runtime IDs come from this built image.

Normal `nice -j4` Kbuild emits the compiler's native bridges and generic
cohort owner. Actual image:
`.build/r-6dff-route/native/kernel-build/arch/x86/boot/bzImage`, SHA-256
`fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`.
This differs from the uninstrumented source pin. The final live-BTF authority
include matches bootstrap byte for byte: **27 registered typed imports**,
no image rebuild needed. Full native-cut units are retained for stock load;
no alternate route object or BPF ELF rewriting is used.

| Measurement | Functions / calls |
|---|---:|
| Source cohort | 994 |
| Built once / stock load attempts | 751 / 751 |
| Stock admitted / exact-object reloaded / bound together | 19 / 19 / 19 |
| Exercised / clean running | 17 / **16** |
| Compiled calls / native fallbacks | 3,818 / 17 |
| BusyBox stdout identical / first divergence | yes / -1 |

Both completed guests use real **four-vCPU / 3 GiB KVM**, the same image
hash, QEMU exit zero and `F_GUEST_END`. Composed guest exit is zero. The
loader clears, quiesces and resumes every binding before comparing the same
`echo EBPFOS | busybox cat; busybox cat /hello` workload's captured stdout.
Counters include control/background activity, particularly serial I/O;
native-import counts and composed trace share remain unknown. This is one
workload equality check, not general correctness or safe replay after effects.

| Function | Compiled calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 10 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 71 | 0 |
| arch_scale_freq_tick | 98 | 0 |
| choose_idle_cpu | 24 | 0 |
| d_op_flags | 4 | 0 |
| fault_in_kernel_space | 229 | 0 |
| inode_just_drop | 4 | 0 |
| io_serial_in | 416 | 0 |
| io_serial_out | 2,258 | 0 |
| irq_fpu_usable | 2 | 0 |
| is_mergeable_anon_vma | 5 | 0 |
| kernfs_active | 0 | 0 |
| mm_free_global_asid | 5 | 0 |
| rcu_is_cpu_rrupt_from_idle | 580 | 0 |
| sigaction_compat_abi | 2 | 17 |
| special_mapping_close | 18 | 0 |
| tracefs_d_revalidate | 0 | 0 |
| vruntime_eligible | 88 | 0 |
| **Total** | **3,818** | **17** |

`sigaction_compat_abi` makes two compiled calls and all 17 fallbacks;
`kernfs_active` and `tracefs_d_revalidate` remain uncalled. These three are
excluded from the clean count. All 16 clean function names match the c775
round; no additional clean composed function is gained.

First end-to-end stages: **725 load / 160 codegen / 70 entry / 16 running /
11 extract / 6 resolve / 3 workload / 2 lower / 1 link**, totaling 994.
Largest first-failure cluster: **native kfunc permission 321** (first denied
names include `_raw_spin_lock` 28, `_raw_spin_lock_irqsave` 13,
`kmem_cache_alloc_noprof` 11). These need generic source compilation or
verifier-visible effect/lifetime contracts, not unproved registration.
Other/interleaved verifier diagnostics 180 remain an imprecise cluster;
scalar dereference 83; typed-container offsets 47; unsupported call ABI 25;
readonly native access 19. Entry exclusions include 26 nonstruct pointer
results; compiler exclusions include 54 residual assembly forms, 39 call
argument limits and 21 stack limits. No open failures or pending verdicts.

Resolve failures fall **67 -> 6**. Of the 67 prior c775 rows, **59 now reach
load and all still reject**, five retain a resolve failure and three are
outside the new cohort. The sixth current resolve failure is `pgd_alloc`,
which previously stopped at codegen. All six are missing variable BTF:
`__end_rodata`, `warn_setuid_and_fcaps_mixed.warned`, `vmap_zone_size`,
`__per_cpu_start`, `init_top_pgt`, `__start___ex_table`. No type-mismatch or
missing-fault-service first failure remains. Crossing resolution is not an
admission or running gain.

### Orchestration and storage changes

`prepare_unified.py` now defaults to the executable `typed-export` form and
its stock TRACING/FENTRY admission root. Native ABI diagnostics remain an
explicit mode. This round used the default, not a separate probe pipeline.
`run_native_round.py` compresses completed diagnostics of at least 1 MiB
before admission, retaining their exact bytes as `.log.gz`. It closes the
gzip temporary before replacing it and deleting the original; an I/O failure
retains the original. Two host tests verify exact retention, leaving other
outputs intact and preserving the original on simulated disk-full failure;
six existing orchestration tests also pass. These are host diagnostics.

Actual round compression: **40 files, 667,783,414 -> 13,002,100 bytes**,
reclaiming **654,781,314 bytes** before the guest. The native source and
intermediates are pruned after authority convergence; actual image/BTF/map/
config hashes are retained unchanged (`native-pruning.json`). Bootstrap units
and completed guest roots are removed. Shared cut inputs read by P stay in
place. Native images and large build IR remain outside results.

Stock serial output contains two interleaved RCU warning groups; console
recovery retains them, checks gzip CRCs, and recovers every stock verdict
without parse errors. Composed output needs no recovery. No oracle failure
or interrupted KVM attempt occurred. No deleted generator was restored or
invoked; the recorded filesystem snapshot finds 0/82 present.

Raw **`results/r-unified-6dff-20261005.tar.gz`** contains build/stock/
end-to-end tables, both raw and decoded guests, commands/image hashes, native
build commands/logs, source/effective recipes, per-provider counters,
compressed compiler diagnostics (including LLVM IR dumps), recovery records,
compression/pruning measurements and all eight host test outcomes.

**Successive movement vs R c775: built 747 -> 751 (+4), admitted/bound
19 -> 19 (+0), exercised 17 -> 17 (+0), clean running 16 -> 16 (+0).**
The cohort changes 1,009 -> 994 (993 names shared); image and compiler also
change. Sixteen name-aligned prior codegen failures now emit objects, with
15 reaching load and one resolution; no new admission from those roots.
This is the combined pipeline observation, not a paired gain attributed to
the default-entry or log-compression changes. Main result remains
**16 clean composed functions**.


## Latest completed round: dd9ff6c42, 2026-10-05

Frozen source pin `/workspaces/canonical/20261005-dd9ff6c42/`: **1,009
functions / 107,020 source trace events**, Linux 7.1.8, kernel
`dd9ff6c42c11a39e22ef626fdb3e7bfc72da8f8c`, LLVM 18.1.3. C++ passes
come from committed snapshot `eb54398001665773fc184d7db5cc36780cd11a65`;
the native metadata pass is separately frozen at `0cb378f0`. Later compiler
landings and uncommitted compiler changes are excluded. Normal `nice -j4`
Kbuild compiles the BTF-generated native bindings and generic owner into the
pinned source archive; the kernel submodule is unchanged.

Actual image `.build/r-dd9-route/native/kernel-build/arch/x86/boot/bzImage`,
SHA-256 `5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.
Actual-image BTF/addresses/operation IDs supply compilation and loading.
Bootstrap and final native authority match byte for byte: **27 typed imports**,
one native build. Full cuts are kept; no second probe/route object, deleted
Python generator or post-codegen object rewriting is used.

| Measurement | Functions / calls |
|---|---:|
| Source cohort | 1,009 |
| Built once / stock load attempts | 761 / 761 |
| Stock admitted / exact-object reloaded / bound together | 18 / 18 / 18 |
| Exercised / clean running | 17 / **16** |
| Compiled calls / native fallbacks | 2,099 / 17 |
| BusyBox stdout identical / first divergence | yes / -1 |

Both real KVM guests use **four vCPUs / 3 GiB**, the same image hash, QEMU
exit zero and `F_GUEST_END`. Composed guest exit zero confirms successful
clear/quiesce/resume for every binding before comparing captured stdout.
The workload remains `echo EBPFOS | busybox cat; busybox cat /hello`.
Counters include background/control activity; they are not exclusively
BusyBox-origin calls. Native-import counts and composed trace share remain
unmeasured. Output equality is one workload check, not general correctness
or safe replay after partially completed effects.

| Function | Compiled calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 8 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 42 | 0 |
| choose_idle_cpu | 16 | 0 |
| d_op_flags | 4 | 0 |
| fault_in_kernel_space | 229 | 0 |
| inode_just_drop | 4 | 0 |
| io_serial_in | 181 | 0 |
| io_serial_out | 1002 | 0 |
| irq_fpu_usable | 1 | 0 |
| is_mergeable_anon_vma | 5 | 0 |
| kernfs_active | 32 | 0 |
| mm_free_global_asid | 7 | 0 |
| rcu_is_cpu_rrupt_from_idle | 415 | 0 |
| sigaction_compat_abi | 2 | 17 |
| special_mapping_close | 18 | 0 |
| tracefs_d_revalidate | 0 | 0 |
| vruntime_eligible | 129 | 0 |
| **Total** | **2,099** | **17** |

`sigaction_compat_abi` receives two compiled calls and all 17 native fallbacks;
`tracefs_d_revalidate` is uncalled. Both are excluded from the clean count.
`kernfs_active` now receives 32 compiled calls with no fallback. The prior
clean `arch_scale_freq_tick` is no longer admitted: stock verifier reports
`R6 invalid mem access 'mem_or_null'`. This new nullable-access failure is
retained; no fallback shim or weaker verifier check replaces the rejected
object. The clean count stays 16, with these two function names exchanged.

First stages: **736 load / 164 codegen / 70 entry / 16 running / 11 extract /
seven resolve / three lower / two workload**, totaling 1,009. No open, link,
pending, accepted-set reload or binding failures. Largest first cluster:
**249 denied native kfuncs**, with first denied hubs `_raw_spin_lock` 24,
`kmem_cache_alloc_noprof` ten and `_raw_spin_lock_irqsave` eight. Other leading
stock classes: typed-container offset 124, instruction at verifier-log end
116, scalar dereference 74, call ABI 28, incomplete BTF argument 26 and
scalar for pointer argument 26. A terminal instruction is an incomplete
diagnostic, not a proven semantic classification; raw logs remain available.
Twenty-one recursive BPF calls also reject. Compiler exclusions include 53
residual assembly errors, 38 call argument limits, 22 stack limits and 26
nonstruct pointer results. Seven missing-VAR cases remain; three lowering
failures report invalid `no_cfi` bitcode records. They remain real failures.

### Pin and metadata orchestration repairs

M2 recorded a shared native metadata plugin changing between image and IR
links. Preparation now compiles a private committed plugin and selects it
for every Kbuild invocation, overriding inherited defaults. An explicit
native metadata revision and BTF encoder can match the source pin. This
round's actual native link reports `scalar_declarations=10`.

The first preparation observed M2's repin during tool compilation and paired
the newer manifest with an earlier explicit BTF-function inventory. It was
interrupted before a native build or KVM load. Preparation now snapshots
immutable published inputs before compiling tools, prefers the cohort copy
beside the image, and copies that pin's BTF-function inventory by default.
A separate older inventory utility had an incompatible CLI after the native
build; metadata extraction resumed with the prepared C++ authority tool,
without rebuilding the image. The prepared recipe now supplies that tool by
default; its CLI override remains available for diagnostics. Both host
preparation retries are recorded. No KVM oracle failure occurred.

Nine host tests pass: six guest/orchestration, two completed-log retention,
and the frozen-metadata selection test. Two pin/path tests additionally
verify immutable cohort selection and inventory retention across a repin.
These host tests make no execution or verifier claim.

Forty completed compiler logs compress **655,200,081 -> 12,886,487 bytes**,
retaining exact diagnostic bytes. Completed older R objects compress
**888,727,664 -> 346,993,830 bytes**, each object's SHA checked before removal;
shared P cut inputs are retained. After authority convergence, native source
and intermediates are pruned to 110 MB with image/BTF/map/config unchanged.
Large IR and images remain in `.build`; completed guest roots are removed.
Both guest console-recovery lists are empty; no missing stock verdicts.

Raw **`results/r-unified-dd9ff-20261005.tar.gz`** contains all build/stock/
end-to-end tables, both raw and decoded guests, commands/image hashes, frozen
source/effective recipes, native build logs, per-provider counters, compressed
compiler diagnostics, preparation retries, comparison/cleanup records and
host test results. Deleted-generator snapshot: **0/82 present**.

**Successive movement vs R 6dff: built 751 -> 761 (+10), admitted/bound
19 -> 18 (-1), exercised 17 -> 17, clean composed 16 -> 16 (+0).**
The source cohort changes 994 -> 1,009: 980 common names, 14 excluded and 29
new. Common-name emission gains two roots and loses seven; 23 new roots emit
and eight excluded roots previously emitted. Image/compiler/reporting also
change, so this is a combined round observation, not a paired causal gain.
Largest next barrier remains native-import admission, with the nullable
`arch_scale_freq_tick` regression also exposed for the S/V interface work.


## Completed round: array metadata, 2026-10-05

Frozen source pin `/workspaces/canonical/20261005-dd9ff-i-arrays/`:
**1,062 functions / 119,085 source trace events**, kernel
`dd9ff6c42c11a39e22ef626fdb3e7bfc72da8f8c`, Linux 7.1.8, LLVM 18.1.3.
C++ recipe `49127d63d798e80b20d9f3c60858d7f017332190` includes the committed
MOV-store lowering and checked native pointer-contract recovery. Python only
orchestrates LLVM/libbpf tools, guests and reports; no removed generator,
source/IR regex, per-function hand code or BPF object rewriting is used.

R reused I's completed normal `nice -j4` native build rather than duplicating
Kbuild. Its native entry/binding/registry C++ sources are byte-identical to
R's selected sources. Native metadata is `498d8caf`; source ABI and cohort
remain the immutable array pin. The executed four-file snapshot is
`.build/r-array-route/native-inputs/`; actual image SHA-256:
`90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897`.
Both guests report that hash. Runtime IDs and addresses are read from its
BTF/System.map, not borrowed from the uninstrumented source image.

The reused image contains **161 generated typed native imports**. The newer
C++ authority pass proposes 256, with 55 additional capacity deferrals; that
proposed table was **not** installed. This round measures the actual image's
authority through stock loads, including unsupported imports. Every emitted
object is attempted and every admitted object is reloaded and bound together;
there is no admission-based rebuilding or second route object.

| Measurement | Functions / calls |
|---|---:|
| Cohort | 1,062 |
| Built once / stock load attempts | 791 / 791 |
| Stock admitted / exact-object reloaded / bound | 21 / 21 / 21 |
| Exercised / clean running | 18 / **18** |
| Compiled calls / native fallbacks | 2,739 / **0** |
| BusyBox stdout identical / first divergence | yes / -1 |

Both real KVM guests use **four vCPUs / 3 GiB**, complete with QEMU exit zero
and `F_GUEST_END`; composed guest exit is zero. The existing runner clears,
quiesces and resumes bindings before comparing captured BusyBox stdout.
The workload remains `echo EBPFOS | busybox cat; busybox cat /hello`.
Counters include control/background activity, particularly serial I/O;
compiled-call share and native-import calls remain unmeasured. This is one
workload equality result, not a general semantic, rollback or safe-replay proof.
Three admitted providers are uncalled and excluded from the clean metric.

| Function | Compiled calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 11 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 56 | 0 |
| choose_idle_cpu | 19 | 0 |
| cycles_to_nsec_safe | 0 | 0 |
| d_op_flags | 4 | 0 |
| fault_in_kernel_space | 229 | 0 |
| inode_just_drop | 4 | 0 |
| io_serial_in | 262 | 0 |
| io_serial_out | 1370 | 0 |
| irq_fpu_usable | 6 | 0 |
| is_mergeable_anon_vma | 5 | 0 |
| kernfs_active | 0 | 0 |
| ksoftirqd_should_run | 11 | 0 |
| mm_free_global_asid | 6 | 0 |
| name_to_int | 2 | 0 |
| rcu_is_cpu_rrupt_from_idle | 592 | 0 |
| sigaction_compat_abi | 19 | 0 |
| special_mapping_close | 18 | 0 |
| tracefs_d_revalidate | 0 | 0 |
| vruntime_eligible | 121 | 0 |

### First end-to-end stages

| First stage | Functions |
|---|---:|
| load | 768 |
| codegen | 180 |
| entry | 76 |
| clean running | 18 |
| extract | 12 |
| lower | 3 |
| resolve | 2 |
| workload: uncalled | 3 |

No open, link, pending, reload or binding failure. First load clusters:
**native kfunc permission 263**, typed-container offset 127, incomplete
terminal diagnostic 120, scalar dereference 74, call ABI 29, incomplete BTF
argument 28, scalar-for-pointer 28, recursive call 22, readonly memory 19,
bounds/loops 15, pointer/integer operations 12 and other/interleaved 11.
The 120 terminal-instruction cases remain incompletely classified; they are
not invented specific verifier reasons. Remaining load clusters total 20.
First denied hubs: `_raw_spin_lock` 25 roots, `kmem_cache_alloc_noprof` ten,
`_raw_spin_lock_irqsave` eight. Native import contracts remain the largest wall.

Compiler clusters include residual inline-asm token errors 50, call-argument
limit 40, stack 22, stack-trace-only diagnostics 19 and `{cx}` output
constraints 16. Nonstruct pointer results account for 29 entry failures.
Three lowering failures are invalid `no_cfi` records. Missing BTF variables
are now only `__end_rodata` and `__per_cpu_start`.
`arch_scale_freq_tick` still fails `R6 invalid mem access 'mem_or_null'`.

### Same-image control and successive movement

I's completed control uses the **same 1,062 names, source IR and executed
image**, older C++ recipe `eb543980`, and the same native metadata producer.
Emitted-name sets are identical: **791 -> 791 (+0)**. Stock admissions rise
**19 -> 21 (+2)** with no admission loss. The gains are `__x64_sys_rseq`
(previously beyond member `r15` in `pt_regs`, size 168) and `name_to_int`
(previously beyond an anonymous struct, size 16). The combined newer recipe
moves these stock pointer checks; this round does not isolate one pass.

Clean running rises **16 -> 18 (+2)**. Gains are `__x64_sys_rseq`,
`name_to_int` and `sigaction_compat_abi`; `cycles_to_nsec_safe` was exercised
in the control but uncalled here. Sigaction now completes all 19 observed
calls compiled, with zero fallbacks; the control recorded two compiled and
17 fallback calls. Total calls vary with the control/background window:
6,665 -> 2,739, so this is not a performance comparison. This code change
compresses diagnostics and does not itself change compiler semantics.

Vs R's previous dd9 round: **built 761 -> 791 (+30), admitted/bound
18 -> 21 (+3), exercised 17 -> 18 (+1), clean running 16 -> 18 (+2)**.
That successive comparison changes cohort, source/native metadata, authority
and recipe; it is not a paired causal gain.

### Orchestration, storage and raw evidence

Each worker now compresses its closed large logs, including early entry
failures, after recording diagnostics and deleting temporary IR. Ordered
reporting no longer delays compression of later completed workers. Failed
compression preserves the original and stops the build. Twelve host checks
pass, including exact bytes, active sibling isolation and failed compression.
During codegen at 441 completed rows, 20 logs were already compressed and
plain logs totaled 20,099,941 bytes. Final **41 logs retain 664,635,320 bytes
in 13,092,365 gzip bytes**. Prior dd9/6dff objects were archived with every
SHA verified, reclaiming 571,794,570 bytes; shared P/U inputs remain intact.
No R kernel rebuild, host preparation retry or KVM recovery was needed;
both recovery lists are empty. The deletion snapshot finds **0/82** paths
restored. Large IR, objects and images stay in `.build`.

Raw **`results/r-unified-array-20261005.tar.gz`** contains both raw/decoded
guests, actual commands/image hashes, source/effective recipes, complete
build/stock/end-to-end tables, every diagnostic, per-provider counters,
proposed/actual authority tables, the same-image comparison, storage records
and host tests. All **35,338** regular-file SHA-256s and payload sizes match
after a full archive read; the expanded directory is removed. Validation is
retained in `.build/r-array-route/archive-validation.json` (17,100,566 bytes).
The completed 791 objects retain 472,237,200 bytes in a 185,565,661-byte
archive; 1,052 source-unit files retain 3,513,671,549 bytes in a
1,961,476,924-byte archive. Every payload SHA matches before expanded outputs
are removed. Small cut TSVs remain for report replay. Restore source units
with `tar -xzf .build/r-array-route/unified/units.tar.gz -C .build/r-array-route/unified`;
the exact object archive is adjacent as `objects.tar.gz`.
M2 published the newer `636e0e8a3` / 990-function cohort during this round;
it is excluded. Next round rebuilds executable entries on that publication.

**End-to-end clean composed count: 18/1,062 (+2).**


## Latest completed round: provider hints, 2026-10-05

The full round uses frozen `/workspaces/canonical/20261005-636e0e8a3/`:
**990 functions / 107,309 source trace events**, kernel
`636e0e8a308936e7d0c5ec5813f4930997dae733`, Linux 7.1.8, LLVM 18.1.3,
C++ snapshot `1b1817c199e4` and native metadata `498d8caf`.
R reused M2's completed normal native build read-only. The entry, binding,
registry and both shared signature headers match M2's compiler sources byte
for byte. R's four-file snapshot is `.build/r-636e-route/native-inputs/`;
actual executed image SHA-256:
`ae10764a05ba4f7217dfed3beefbe6d4ad6782f4418b9cb4aa1a4e36d945638c`.
R performed no kernel rebuild or kernel/verifier modification.

`run_native_round.py --provider-coverage STOCK.tsv` exposes U's generic C++
callee selection in the full round. The provider convenience command now
calls this same pipeline, including actual-image metadata refresh and the
complete first-stage report. Optional old recipe/hash metadata labels a
control comparison; it cannot authorize generated code. Use `--native-build`
explicitly to reuse an instrumented image, or run the normal native build.

The prior array round's stock verdicts supply **names only**. C++ selected
58 edges in 54 current-source callers, retaining 16 callee bodies from the
current module. No prior ELF, bitcode or removed Python generator was copied.
Every final unit went through BPF codegen once and every emitted object got
a fresh stock load. In particular, `can_vma_merge_left` and
`can_vma_merge_right` each contain one compiled export and zero native imports.
Their current bodies bind `is_mergeable_anon_vma` within the BPF program.

| Measurement | Result |
| --- | ---: |
| Cohort | 990 |
| Built / stock load attempts | 764 / 764 |
| Stock admitted / exact reloaded / bound together | 23 / 23 / 23 |
| Exercised / clean running | 21 / 21 |
| Compiled calls / counted native fallbacks | 5,242 / **0** |
| BusyBox stdout identical / first divergence | yes / -1 |

Both guests used real KVM, four vCPUs and 3 GiB. Both QEMU exits were zero,
`F_GUEST_END` was present, composed guest exit was zero, and both console
recovery lists were empty. All admitted functions were composed together.
Uncalled roots `is_mergeable_anon_vma` and `tracefs_d_revalidate` are excluded
from clean running. Call counters cover background/control activity as well
as BusyBox; calls within compiled exports, native imports and trace share
are unmeasured. This is one workload equality result, not general correctness
or rollback proof.

| First end-to-end stage | Functions |
| --- | ---: |
| Load | 739 |
| Codegen | 144 |
| Entry | 69 |
| Running | 21 |
| Extract | 11 |
| Lower | 2 |
| Resolve | 2 |
| Workload: uncalled | 2 |

Largest load failures: native kfunc permission **244**, typed container
bounds **119**, incompletely classified terminal instruction **118**, scalar
dereference **71**, call ABI **29**, incomplete BTF argument **24** and
scalar-for-pointer **24**. First native permission hubs: `_raw_spin_lock`
25 roots, `kmem_cache_alloc_noprof` 11 and `_raw_spin_lock_irqsave` eight.
Codegen still rejects residual inline assembly (39), argument counts (38),
BPF stack size (21) and `{cx}` output constraints (15). Entry rejects
non-struct pointer results (26), missing native BTF functions (18) and native
argument counts (15). Raw tables retain all other classes and exact errors.

Compared with the previous R round: built **791 -> 764 (-27)**, admitted
**21 -> 23 (+2)**, clean composed **18 -> 21 (+3)**. Cohort, image and C++
recipe changed, so these are combined observations, not paired effects of
this option. M2's same-pin control stopped before admission and is not used
as a completed comparison. The fresh admissions are `can_vma_merge_left`,
`can_vma_merge_right` and `reusable_anon_vma`; prior admission
`cycles_to_nsec_safe` is absent from this cohort. New clean roots are the
two merge callers, `reusable_anon_vma` and `kernfs_active`; standalone
`is_mergeable_anon_vma` was clean previously and is uncalled here.

Every bound provider and its compiled-call count (all fallbacks zero):

| Function | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 12 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 144 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 33 |
| `d_op_flags` | 4 |
| `fault_in_kernel_space` | 229 |
| `inode_just_drop` | 4 |
| `io_serial_in` | 602 |
| `io_serial_out` | 3256 |
| `irq_fpu_usable` | 1 |
| `is_mergeable_anon_vma` | 0 |
| `kernfs_active` | 32 |
| `ksoftirqd_should_run` | 9 |
| `mm_free_global_asid` | 7 |
| `name_to_int` | 2 |
| `rcu_is_cpu_rrupt_from_idle` | 622 |
| `reusable_anon_vma` | 14 |
| `sigaction_compat_abi` | 19 |
| `special_mapping_close` | 18 |
| `tracefs_d_revalidate` | 0 |
| `vruntime_eligible` | 182 |

Fourteen host diagnostics pass, including current-source callee retention
and refusal to promote old admissions to current ones. Host tests are not
execution evidence. The filesystem snapshot found 0/82 deleted Python paths
restored. Raw commands, stock and composed guests, per-function failures,
counters, recipes and storage validation are in
`results/r-unified-636e-providers-20261005.tar.gz`. Large units and objects
remain archived under `.build/r-636e-route/unified/`; every payload hash was
checked before expanded files were removed. Six inactive R native-image
snapshots were likewise archived; other workstreams' inputs are preserved.

Next: the largest failure class remains native import authority/effects.
Use the latest committed C++ assembly/import passes in the next full round;
retain exact-image stock admission and compose every accepted output.

The raw archive is 16,150,564 bytes, SHA-256
`7619f58e78d94dffd01d6867cb6f8b57a8dbb1cd56427ec25eead335413a6a65`.
All 33,049 regular-file payload hashes and the full gzip stream were checked
before removing the expanded results. Thin verdict/report metadata remains
at `.build/r-636e-route/round-metadata/`; the next round can pass its
`stock-loads.tsv` as callee-name hints without expanding old code.

## Latest completed round: source context, 2026-10-06

Pin `/workspaces/canonical/20261005-9acfc86b3/`: **981 roots / 105,863
source trace events**, kernel `9acfc86b37cb0380423dd839b034a4c34e3bdbe9`,
Linux 7.1.8, LLVM 18.1.3. Backends and cut are frozen at `859b5dff`;
context authority is `2588850f`, with all three copied C++ source payloads
matching that commit. Native metadata is `498d8caf`. The read-only native
snapshot reuses U's first completed image, produced by recipe `badc3f17`;
bridge sources and cohort match the backend recipe. Image SHA:
`5eddfcaf493bb3f28857db619b6c917a7dd5fbf4ce995790c3d42ffe1fca3f16`.
R ran no duplicate native Kbuild.

The old extraction was interrupted by two container restarts. After resuming,
C++ discovery using executable BTF alone emitted no context pairs, although
four wrapper definitions and registrations existed in the image. The source
BTF yielded two pairs. U's dual-BTF discovery now reads source effect tags
and validates prototypes against executable BTF; it restores both pairs.
The partial 229-outcome build was stopped before any stock load or guest.
It is archived as a diagnostic, **not a completed baseline**.

The completed cut was reused and all final forms were rebuilt with the
corrected metadata. Prior 23 admissions supply name hints only: C++ selected
63 edges from current source. No old ELF was promoted to current admission.
Every successful final object was stock-loaded, then every admission was
reloaded and substituted together through the native bindings.

| Measurement | Result |
| --- | ---: |
| Built / all-object stock attempts | 755 / 755 |
| Admitted / exact reloaded / bound together | 23 / 23 / 23 |
| Exercised / clean running | 21 / 21 |
| Compiled calls / counted native fallbacks | 5,323 / **0** |
| BusyBox stdout identical / first divergence | yes / -1 |

Both guests used real KVM, **four vCPUs / 2 GiB**, under the shared KVM
flock. Both QEMU exits were zero, `F_GUEST_END` was present, composed guest
exit was zero, and console recovery lists were empty. Uncalled
`is_mergeable_anon_vma` and `tracefs_d_revalidate` are excluded from running.
Counters include background/control activity; private export calls, native
imports and trace share are unmeasured. This is one workload equality result,
not general correctness or rollback proof.

| First end-to-end stage | Functions |
| --- | ---: |
| Load | 730 |
| Codegen | 143 |
| Entry | 69 |
| Running | 21 |
| Extract | 11 |
| Lower | 3 |
| Resolve | 2 |
| Workload: uncalled | 2 |

Largest failures: native kfunc permission **246**, typed container bounds
**116**, scalar dereference **73**; another **117** terminate with an
instruction diagnostic that remains incompletely classified. Permission hubs
are `_raw_spin_lock` (25), `kmem_cache_alloc_noprof` (10) and
`_raw_spin_lock_irqsave` (8). Residual assembly rejects 39 roots at codegen,
argument counts 37, BPF stack size 22 and `{cx}` output constraints 15.

The restored context table is supplied to the C++ lowering pass, but LLVM's
ELF relocation report finds **zero acquire/release wrapper references in
all 755 emitted objects**. Metadata restoration has therefore produced
**no measured admission or composed gain**. The remaining lock-call class
needs a generic C++ lowering fix; no per-function source rewrite or verifier
change was used.

Previous R -> current: built **764 -> 755 (-9)**, admitted **23 -> 23 (0)**,
clean composed **21 -> 21 (0)**. Cohort, image and backend recipe changed,
so these observations are not a paired effect of context discovery. New
admission `choose_new_asid` executes 66 compiled calls; former admission
`ksoftirqd_should_run` is absent from this cohort.

Every bound provider (all counted fallbacks zero):

| Function | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 10 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 143 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 35 |
| `choose_new_asid` | 66 |
| `d_op_flags` | 4 |
| `fault_in_kernel_space` | 224 |
| `inode_just_drop` | 4 |
| `io_serial_in` | 602 |
| `io_serial_out` | 3261 |
| `irq_fpu_usable` | 1 |
| `is_mergeable_anon_vma` | 0 |
| `kernfs_active` | 32 |
| `mm_free_global_asid` | 7 |
| `name_to_int` | 2 |
| `rcu_is_cpu_rrupt_from_idle` | 657 |
| `reusable_anon_vma` | 14 |
| `sigaction_compat_abi` | 19 |
| `special_mapping_close` | 18 |
| `tracefs_d_revalidate` | 0 |
| `vruntime_eligible` | 172 |

Eighteen host diagnostics pass, including lock exclusion/release, preservation
of context registrations on native resume, and context metadata refresh
without repeating a completed cut. Host tests are not execution evidence.
`run_native_round.py --reuse-extraction` now exposes that continuation;
`unified_cohort.py --phase context` invokes only the C++ metadata tool.

Raw completed evidence: `results/r-unified-9ac-source-context-20261006.tar.gz`.
SHA `310029833e769303fb2771cce7b8c792b089c9dae64467c9d167f4234881e0df`;
34,472 file payloads and complete gzip stream verified. Objects: 755 files,
201,362,474 compressed bytes; immutable units: 970 files, 1,837,619,804 bytes.
Superseded partial diagnostic: `results/r-unified-9ac-context-20261005.tar.gz`
(SHA `921d126b84818a81ed1e2ab320fec872f7b46a4dace701a6b1f0905e0679be3c`).
Final objects and immutable units remain as compressed payload-verified
archives under `.build/r-9ac-route/unified/`; large IR and images stay out
of results. Thin reports and verdicts are in `.build/r-9ac-route/round-metadata/`.

## Guest deadline control, 2026-10-06

The outer load-command timeout included the shared KVM-lock wait and could
terminate a queued runner or leave its QEMU child running. The parent now waits
without that deadline; the runner applies `guest_timeout` to QEMU after taking
the lock. Admission receives the value through its environment; composition
receives the same value as a command argument. Nineteen host diagnostics pass,
including a real flock wait exceeding the configured guest deadline.

A fresh stock admission and composed control reuses all **755 unchanged objects**
from the preceding 981-root 9ac round, on the **same matching image** (SHA
`5eddfcaf493bb3f28857db619b6c917a7dd5fbf4ce995790c3d42ffe1fca3f16`).
All object payloads match the retained archive. There is no new compilation,
cut, kernel build, compiler lowering or verifier change in this control.
Both real KVM guests used four CPUs and 2 GiB, held the shared lock, exited zero,
retained F_GUEST_END and needed zero console recovery.

**755 built /755 stock-load attempts /23 admitted /23 reloaded and bound /
21 exercised and clean running /6,270 compiled calls /zero counted native
fallbacks /identical BusyBox stdout**, first divergence -1.
Every admitted object participates in the same composed run. Per-root counts:

| Function | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 12 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 162 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 29 |
| `choose_new_asid` | 49 |
| `d_op_flags` | 4 |
| `fault_in_kernel_space` | 232 |
| `inode_just_drop` | 4 |
| `io_serial_in` | 767 |
| `io_serial_out` | 4035 |
| `irq_fpu_usable` | 6 |
| `is_mergeable_anon_vma` | 0 |
| `kernfs_active` | 32 |
| `mm_free_global_asid` | 5 |
| `name_to_int` | 2 |
| `rcu_is_cpu_rrupt_from_idle` | 689 |
| `reusable_anon_vma` | 14 |
| `sigaction_compat_abi` | 19 |
| `special_mapping_close` | 18 |
| `tracefs_d_revalidate` | 0 |
| `vruntime_eligible` | 139 |

All listed roots have zero counted fallbacks. The two zero-call roots are
excluded from the clean running count. Counters include background/control;
private compiled exports, native imports and trace call share are unmeasured.
This workload equality does not establish a general semantic or rollback proof.

First stages are unchanged: load730/codegen143/entry69/running21/extract11/
lower3/resolve2/workload2. Largest stock classes: denied native kfunc246,
terminal instruction117 (incompletely classified), typed container116,
scalar dereference73. No stock verdict class or admission changes.
Measured movement: **built +0 /admitted +0 /composed +0** (755/23/21).
The call-total variation from5,323 to6,270 is not a compiler gain.

Raw: `results/r-guest-deadline-20261006.tar.gz` (71 verified payloads,
1,144,214 bytes; SHA256 `5dfa0926d3e15a715210f6f02fcc91d57efc7f690e1614c80f89210655886b17`);
verdicts, counters, comparisons, exact command/patch and guest transcripts retained.
Restored objects and guest build outputs were removed after validation;
retired the unused older array-variant cut archive (1.96 GB), retaining its
object archive and small compiler/native inputs for other workstreams. The c850 matching992-root
round is still building in M2's active variant; this control is not its result.
Next consume that completed batch for end-to-end composition rather than
starting another kernel or compiler build of the same cohort.

## Completed-build resume, 2026-10-06

`--reuse-build <completed-results>` restores orchestration from the recorded
compiler recipe and every final build outcome, without native/BPF compilation.
Fresh admission and composition write a separate output, preserving prior
failed guest diagnostics. The host suite passes21 diagnostics; a live408/992
partial table and duplicate-root control are rejected before any guest work.
Raw host diagnostics: `results/r-build-resume-20261006.tar.gz`.
No new execution is inferred from this host step: latest measured755 built /
23 admitted /21 clean running is the preceding matching9ac KVM control above;
compiled/admitted/composed movement from the resume API is unmeasured, not a gain.
The current matching992 M2 round remains in progress.

## Matching c850 completed-build replay, 2026-10-06

M2's matching992-root C++4b8b168e batch completed:768 final objects,
145 codegen/65 entry/11 extraction/three lowering failures. The source round
measured22 admissions and bindings,21 clean exercised roots,4,973 calls,
zero counted native fallbacks and identical BusyBox output. R reused this
completed batch directly through the new API without native/BPF compilation.

R's fresh real four-vCPU/2GiB KVM result: **768 built objects /768 stock attempts /
22 admitted /22 reloaded,published,bound /20 exercised and clean running /
1,871 compiled calls /zero counted native fallbacks /identical BusyBox stdout**.
Both QEMU exits0,F_GUEST_END present,zero console recovery,divergence-1.
Build table,image and all stock admission classes match the source round.
Frozen source kernelc850dcfc0,LLVM18.1.3,native metadata498d8caf;executed image SHA
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
Native variant retained at `/workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/`.

| Function | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 8 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 37 |
| `choose_idle_cpu` | 16 |
| `choose_new_asid` | 10 |
| `d_op_flags` | 4 |
| `fault_in_kernel_space` | 230 |
| `inode_just_drop` | 4 |
| `io_serial_in` | 182 |
| `io_serial_out` | 729 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 5 |
| `kernfs_active` | 0 |
| `mm_free_global_asid` | 5 |
| `name_to_int` | 2 |
| `rcu_is_cpu_rrupt_from_idle` | 444 |
| `reusable_anon_vma` | 14 |
| `sigaction_compat_abi` | 19 |
| `special_mapping_close` | 18 |
| `timestamp_truncate` | 54 |
| `tracefs_d_revalidate` | 0 |
| `vruntime_eligible` | 84 |

Every listed root has zero counted fallbacks. `kernfs_active` and
`tracefs_d_revalidate` are uncalled and excluded from20. `kernfs_active` had32
calls in the source round; no compiler/body change or causal regression is
claimed for its zero here. Counters include background/control; native imports,
private compiled exports and trace call share are unmeasured. This is workload
stdout equality, not a general semantic or rollback proof.

First stages:load746/codegen145/entry65/extract11/lower3/running20/workload2.
No link/open/resolve/bind rejection. Largest load classes:native permission256,
typed container118,terminal instruction118 (incompletely classified),scalar74.

Paired movement: **compiled+0/admitted+0/bound+0/clean running-1**, final768/22/22/20.
Against R's previous9ac control755/23/21, absolute counts are+13/-1/-1;
source cohort,image and compiler recipe changed, so these are not isolated
compiler effects. No admission gain is assigned to the resume API.
Twenty-one host diagnostics pass. The API gives reused guests separate scratch;
M2 retired its variant after both R guests completed, revealing that scratch
inside a source variant is also removed. Scratch now lives beside the variant,
with a regression checking that source cleanup preserves the guest artifact.
Earlier raw diagnostics are retained in separate result directories.

Raw `results/r-unified-c850-reuse-20261006.tar.gz`; full verdicts,entry reports,
paired comparison,commands and both guest consoles. Source comparison tables
were recovered as data only from `results/m2-unified-c850-20261006.tar.gz`.
No removed generator was extracted or called. Source native/IR/object archives
stay outside R results; the source variant's completed scratch was retired by M2.
Next integrate generic compiler landings on this matching992 baseline and
freshly load all final forms, then compose all admissions together again.

Archive validation: 813 payloads, 1179604 bytes,
SHA256 `34f9854bf0d0e8c281841d746e94152f590c32d82223749d9545e2d9d3913fe1`; complete gzip verified before retiring expanded output.

## Runtime input snapshot control (2026-10-06)

The unchanged matching c850 batch freshly stock-checks **768**, admits and
binds **22**, and exercises **21 cleanly** in two complete locked four-vCPU,
2-GiB KVM guests. Compiled calls **4,996**, counted native fallbacks **zero**,
BusyBox stdout identical, first divergence -1. The copied image keeps SHA
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
The owned source-build fixture was replaced after copying; canonical retained
files were untouched. The live M2 Kbuild directory meanwhile contains its
new 6531 image, so it cannot be used to replay the old c850 objects.

| Admitted root | Compiled calls | Counted fallback |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 10 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 144 | 0 |
| `choose_idle_cpu` | 22 | 0 |
| `choose_new_asid` | 67 | 0 |
| `d_op_flags` | 4 | 0 |
| `fault_in_kernel_space` | 227 | 0 |
| `inode_just_drop` | 4 | 0 |
| `io_serial_in` | 566 | 0 |
| `io_serial_out` | 3068 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `is_mergeable_anon_vma` | 5 | 0 |
| `kernfs_active` | 32 | 0 |
| `mm_free_global_asid` | 6 | 0 |
| `name_to_int` | 2 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 598 | 0 |
| `reusable_anon_vma` | 14 | 0 |
| `sigaction_compat_abi` | 19 | 0 |
| `special_mapping_close` | 18 | 0 |
| `timestamp_truncate` | 52 | 0 |
| `tracefs_d_revalidate` | 0 | 0 |
| `vruntime_eligible` | 133 | 0 |

Only `tracefs_d_revalidate` is uncalled. Stock verdicts and first load classes
are identical to R's previous same-object replay: native permission256,
typed container118, terminal instruction118 (incomplete diagnostic), scalar74.
Movement **compiled+0 / admitted+0 / bound+0 / exercised+1 / clean running+1**.
`kernfs_active` is called again; **attributed compiler gain0**. Against M2's
source round, the count remains768/22/21. Counters include background/control;
private exports, native imports and executed-call share remain unmeasured.
Workload equality is not a general semantic or rollback proof.

Raw `results/r-runtime-image-snapshot-20261006.tar.gz`:810 payloads verified,
1150592 bytes, SHA256 `a7ac311db066cb718abec5537706d25d3e82ae2239d9d4b1fb05e238a1c83a14`. Expanded results,
owned guest scratch and image copies retired afterward. The old R260 build
and R9ac extracted-IR archive were also retired; shared SDK/native inputs
and the M2 final-object archive remain.

The snapshot integration builds S's nullable-entry C++ passes and preserves
image/ELF/map before producer reuse;22 host diagnostics pass. Next-round
preparation also needs U/V's committed `koperation_result.h` in both copied
include layouts. Initial missing-header failures are retained as diagnostics.
New published 6531 pin:1,006 roots /106,793 events; fresh final-form build
is being prepared. Its end-to-end running count is not yet measured.

## Fresh unified 6531 round (2026-10-06)

**End-to-end clean running:21/1,006.** The published cohort records106,793
trace events; kernel6531fb1b5/Linux7.1.8, LLVM18.1.3. C++ recipe frozen at
`db39f5fc31714fbf02fc0e811fcbe664a8f78be6`, native metadata498d8caf.
The normal native build and every compiler invocation consume these frozen
inputs; Python orchestrates and reports. No removed generator, source/IR
regex, verifier change, raised budget or post-codegen ELF repair is involved.

| Stage | Functions |
| --- | ---: |
| Cohort outcomes | 1,006 |
| Final objects built and stock-load attempted | 790 |
| Stock admitted / reloaded / published / bound | 22 / 22 / 22 / 22 |
| Exercised and clean running | 21 / 21 |

Two complete real four-vCPU,2-GiB KVM guests hold the shared KVM lock;
QEMU exits0, F_GUEST_END present, console recovery empty. BusyBox stdout
matches native; first divergence-1; compiled calls4,805, counted native
fallbacksZERO. Every admitted function is bound together; no second route
object or signature-based selection. Only tracefs_d_revalidate is uncalled.
Counters include background/control. Native imports, private exports and
executed-call share are unmeasured; equality is a workload check rather than
a general semantic or rollback proof. Arena compat isolates, not verifies.

| Admitted root | Compiled calls | Counted fallback |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 14 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 88 | 0 |
| `choose_idle_cpu` | 23 | 0 |
| `choose_new_asid` | 65 | 0 |
| `d_op_flags` | 4 | 0 |
| `fault_in_kernel_space` | 229 | 0 |
| `inode_just_drop` | 4 | 0 |
| `io_serial_in` | 548 | 0 |
| `io_serial_out` | 2971 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `is_mergeable_anon_vma` | 5 | 0 |
| `kernfs_active` | 32 | 0 |
| `mm_free_global_asid` | 6 | 0 |
| `name_to_int` | 2 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 577 | 0 |
| `reusable_anon_vma` | 14 | 0 |
| `sigaction_compat_abi` | 19 | 0 |
| `special_mapping_close` | 18 | 0 |
| `timestamp_truncate` | 52 | 0 |
| `tracefs_d_revalidate` | 0 | 0 |
| `vruntime_eligible` | 129 | 0 |

First stages:load768/codegen137/entry64/extract11/lower4/running21/workload1.
No link/open/resolve/bind rejection. Leading stock classes: native permission
234, typed container120, scalar dereference76, store at log end75 and atomic
at log end44. The latter endpoints lack a complete explanatory diagnostic;
the current reporter distinguishes them from missing exits. Its category
change is not a verifier improvement. Codegen:call-argument limit38, unlifted
register/token28, stack22. Nonstruct pointer-result entry barrier26 remains.
Permission hubs:kmem_cache_alloc_noprof11,_raw_spin_lock_irqsave7,
__alloc_frozen_pages_noprof5,crng_make_state4. Full classes/roots/hubs in raw.

Previous complete992/c850 recipe:768/22/21. New1006/6531 recipe:790/22/21.
Movement **compiled+22/admitted+0/composed+0**; the admitted name set is
unchanged. Cohort,image and compiler recipe changed together; these are
nominal count changes, not an isolated attribution to any individual pass.
The source cohort, actual native/BTF image and runtime addresses match this
new run; M2's earlier same-object minimal-image projection is not substituted
for the fresh build.

Matching native variant (read-only reuse):
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA256 `f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
Includes image/ELF/map/config, producer commands and generated import/context
inputs; arch/x86/boot/bzImage links to the retained image for --native-build.
The actual executed variant differs from the source pin's minimal image.
One R Kbuild remains at .build/r-current-round/native/kernel-build.
Final objects retained verbatim in .build/r-current-round/unified/objects.tar.gz;
compressed cuts in units.tar.gz, small cut tables directly available. Restore
the cuts before --reuse-extraction; --reuse-build restores objects normally.

Raw `results/r-unified-6531-20261006.tar.gz`:full compiler entry reports,
stock failures, per-root counters, both guest commands/consoles, all stage
tables and producer recipe. Large image/IR files remain outside results.
Initial missing-header failures are retained; the fixed snapshot builds all18
C++ passes/tools, including route_debug.h and both koperation_result.h layouts.
The observed empty parent log during long work is addressed by START/DONE
phase messages. Recorded compiler_revision labels completed-build reports,
including reuse, even after a shared SDK directory changes;4 host resume
diagnostics pass. Earlier22 input/lock/guest diagnostics also pass.

Next round: consume largest native-permission improvements (U's landed
pure-intrinsic contracts postdate this frozen recipe), plus S's aggregate NULL
mapping. Rebuild real final forms against the matching native authority and
repeat all-object stock loads/all-admission composition. This round ends21.

Archive validation: 35610 payloads, 23127786 bytes,
SHA256 `d4d8a6417e2fbe2291fc08a70a920aceae180fb09ef01fac4d317abd0802bf63`. All790 object members and every cut member
were checked before expanded copies were retired. Completed native warning
logs are compressed; expanded raw results removed. Retained object archive
200,836,147 bytes; cut archive1,733,965,906 bytes.

## Automatic completed-build retention (2026-10-06)

The native-round driver now compresses completed cut IR and ELF directories
after reporting the two complete guests. Archive readback compares the originals
before removal; cut tables remain for reports, and reused extraction restores
the archived cut. Failed rounds and report/reused-build runs do not retire input
directories. This replaces manual cleanup after each round on the shared disk.

Six host diagnostics pass, including failed readback preserving both originals
and a previous archive. The same helper restored and retired all **790 actual
ELFs** from the completed 6531 build, with every archive payload compared by
GNU tar. Its retained object archive is now212,291,977 bytes; ELF bytes are
unchanged. The existing cut archive was left intact, with only its report tables
expanded. Raw diagnostics: `results/r-build-retention-20261006.tar.gz`.

No new guest or compiler transformation is claimed for this retention step.
Latest completed KVM evidence remains `results/r-unified-6531-20261006.tar.gz`:
**790 built /22 admitted and bound /21 clean running**,4,805 compiled calls,
zero counted native fallback, identical BusyBox stdout. This change moves
compiled/admitted/composed counts by **0/0/0**. M2's next full matching 1,006-root
round is already active with frozen C++8e9a023f, including U's pure import proof
and S's aggregate NULL mapping; its admission/execution gains remain unmeasured.

## Full provider round: 6531 (2026-10-06)

**End-to-end clean running:21/1,006.** Same106,793-event cohort, frozen
C++db39f5fc, native metadata498d8caf, Linux7.1.8/LLVM18.1.3 and exact native
variant as the 790-object control. Executed image SHA256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`, retained
at `/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.

The native-round orchestration now snapshots prior stock admissions as names
for U's C++ provider cut. Here22 names select63 edges; current-source bodies
are retained, with no prior ELF or admission transferred. All1,006 roots were
processed, every final object was stock-loaded, and every admission was reloaded,
published and bound together. All code production remains in C++/LLVM/libbpf;
no removed Python generator, source/IR regex, verifier change or ELF repair.

| Measured stage | Control | Provider cut |
| --- | ---: | ---: |
| BPF objects built / stock attempted | 790 | 792 |
| Stock admitted / reloaded / published / bound | 22 | 24 |
| Exercised / clean running | 21 | 21 |
| Compiled root calls | 4,805 | 6,778 |
| Counted native fallback | 0 | 0 |
| BusyBox stdout identical | yes | yes |

Both new guests are real four-vCPU/2GiB KVM under the shared lock; QEMU exits0,
F_GUEST_END present, empty console recovery, divergence-1. No accepted reload
or binding failure. Counters include background/control; call-total variation
is not a compiler gain. Private compiled exports, native imports and call share
remain unmeasured. Equality is a workload check, not a general semantic or
rollback proof. Arena compat isolates, not verifies.

`can_vma_merge_left` and `can_vma_merge_right` newly pass stock load and execute
30 and18 root calls. Their previous failure was denied native import
`is_mergeable_anon_vma`. Its separate entry is now uncalled; retained source
linkage is not a measured call between independently loaded components.
`kernfs_active` is also uncalled in this window, as is `tracefs_d_revalidate`.
These three uncalled entries are excluded from21. No old admission was lost.
The measured net change is **compiled+2 / admitted+2 / composed+0**; the two
new executing names do not justify reporting a net running-count gain.

| Admitted root | Compiled calls | Counted fallback |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 8 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 144 | 0 |
| `can_vma_merge_left` | 30 | 0 |
| `can_vma_merge_right` | 18 | 0 |
| `choose_idle_cpu` | 34 | 0 |
| `choose_new_asid` | 69 | 0 |
| `d_op_flags` | 4 | 0 |
| `fault_in_kernel_space` | 229 | 0 |
| `inode_just_drop` | 4 | 0 |
| `io_serial_in` | 833 | 0 |
| `io_serial_out` | 4395 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `is_mergeable_anon_vma` | 0 | 0 |
| `kernfs_active` | 0 | 0 |
| `mm_free_global_asid` | 5 | 0 |
| `name_to_int` | 2 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 709 | 0 |
| `reusable_anon_vma` | 14 | 0 |
| `sigaction_compat_abi` | 19 | 0 |
| `special_mapping_close` | 18 | 0 |
| `timestamp_truncate` | 54 | 0 |
| `tracefs_d_revalidate` | 0 | 0 |
| `vruntime_eligible` | 184 | 0 |

`alloc_pid` gains emission from lowering; `current_time` gains emission from
an aggregate-return codegen failure. Both still fail load on denied native
calls (`kmem_cache_alloc_noprof`, `ktime_get_coarse_real_ts64_mg`). Of790
control ELFs,754 are byte-identical and36 change;792 candidate ELFs are retained.
The comparison records every changed name, with no control object lost.

First stages:load768/codegen136/entry64/extract11/lower3/running21/workload3.
No link/open/resolve failure. Largest stock class remains native permission235
(control234): two merge roots pass, two newly emitted roots fail permission,
and proc_pid_lookup moves from an unclassified verifier failure to denied
find_task_by_pid_ns. Typed-container120, scalar76, store-end75, atomic-end44
remain. Endpoint groups lack a complete explanatory diagnosis.

Future fresh rounds use `previous-stock-loads.tsv` in the work directory,
with explicit coverage taking precedence. Generated seed snapshots survive
raw archival through that retained table. Native-build resume now writes the
updated seed into its source recipe; cut reuse retains its original selection,
so changing coverage requires fresh extraction. Ten host diagnostics pass,
including real C++ source-body selection, failed readback preservation and
archived-seed/native-resume cases. The measured KVM round used explicit seed
coverage; resume/default selection branches are host diagnostics.

Raw `results/r-provider-6531-20261006.tar.gz` retains complete build/stock
outcomes, all entry reports and failures, both guests, counter table, control
comparison, ELF comparison and seed. Images and IR remain outside results.
Automatic retention compares archives before retiring expanded copies:
`.build/r-current-round/unified/units.tar.gz` (1,890,190,745 bytes) and
`objects.tar.gz` (214,657,750 bytes); report tables remain available.
Unused R array and native producer trees were retired (2,879,897,806 logical
bytes); matching canonical image/ELF/map/commands and active SDK remain.
Next: use the24 admissions as C++ hints on the next matching full round and
consume landed compiler improvements; native permission235 remains largest.
This round ends with composed count21.

## Landed C++ round on 6531, 2026-10-06

A fresh full1,006-root round combines the committed C++625204a4 snapshot
(including wide-call and aggregate-result retention) with24 prior admitted
names. Native metadata remains498d8caf. The exact same source cohort and
instrumented native image as the previous provider round are used:
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`, SHA
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
Linux7.1.8/LLVM18.1.3. This is a cold rebuild of all roots, followed by
fresh stock admission of every final object, not reused verdicts.

| Measure | Provider control | Landed C++ round | Change |
| --- | ---: | ---: | ---: |
| Built | 792 | 824 | +32 |
| Stock-admitted/reloaded/bound | 24 | 25 | +1 |
| Clean exercised/running | 21 | 23 | +2 measured |
| Public root compiled calls | 6,778 | 7,090 | +312 |
| Counted native fallbacks | 0 | 0 | 0 |

Both four-vCPU/2GiB KVM guests hold the shared KVM lock, exit0 and finish
F_GUEST_END;console recovery is empty. All824 stock outcomes are parsed;
all25 admitted objects are reloaded,published and substituted together,
with no reload/bind failure. BusyBox stdout matches native,first divergence-1.

Newly admitted `arch_scale_freq_tick` executes109 calls;its control rejected
R6 as mem_or_null. No admission is lost. `kernfs_active` executes32 calls
this time,after zero in the control:that extra exercised root is run variation,
not a second admission or an isolated compiler gain. Two entries remain
uncalled:`is_mergeable_anon_vma` and `tracefs_d_revalidate`.

Thirty-three functions gain codegen,mostly wider calls and aggregate results;
one old object,`alloc_pid`,is lost at invalid_no_cfi_record. None of33 newly
emitted objects is admitted. The admission gain is an already-emitted root's
changed form. Multiple landed passes and the seed change are combined;
no single pass receives isolated credit. The raw comparison lists all names.
Of792 control ELFs,548 are identical and243 change;33 are new and one lost.

First stages:load799/codegen103/entry64/extract11/lower4/running23/workload2.
Native permission283 remains the largest precise stock cluster,followed by
scalar96,store-at-log-end92,atomic-at-log-end58,container47. The endpoint
labels do not establish precise rejection reasons. No link,ELF-open or
BTF-resolution barrier is recorded. Pointer-frontier movement alone earns
no admitted/running credit.

### Public root counters

All fallback counters are zero. These counters include background/control
activity. Private compiled exports,native imports and workload call share
remain unmeasured;zero fallback is not zero native imports. Bounded workload
equality is not a general semantic-equivalence or rollback proof. Arena
compat provides isolation,not verification.

| Function | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 10 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 115 |
| `arch_scale_freq_tick` | 109 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 46 |
| `choose_new_asid` | 71 |
| `d_op_flags` | 4 |
| `fault_in_kernel_space` | 230 |
| `inode_just_drop` | 4 |
| `io_serial_in` | 848 |
| `io_serial_out` | 4568 |
| `irq_fpu_usable` | 6 |
| `is_mergeable_anon_vma` | 0 |
| `kernfs_active` | 32 |
| `mm_free_global_asid` | 6 |
| `name_to_int` | 2 |
| `rcu_is_cpu_rrupt_from_idle` | 733 |
| `reusable_anon_vma` | 14 |
| `sigaction_compat_abi` | 19 |
| `special_mapping_close` | 18 |
| `timestamp_truncate` | 52 |
| `tracefs_d_revalidate` | 0 |
| `vruntime_eligible` | 151 |

### Orchestration and retention

The driver now records per-phase elapsed seconds and completion,including
shared-lock waiting,without converting failed phases into success. Actual
metadata/extract/build/admit/compose/report durations are198/1383/2041/57/5/<1
seconds. Whole-source ABI discovery and entry inspection now use the existing
shared build lock;ten host checks pass,including real flock exclusion and
release after failure. The first ABI preparation in this running invocation
preceded that lock fix;its new branch is host-tested,not a separate guest claim.

Raw `results/r-landed-6531-20261006.tar.gz` retains all824 final entry reports,
full stage/stock tables,raw compiler failures,both guest commands/consoles,
image hashes,all root counters,24-name seed,control/ELF comparison and timings.
Large images/IR stay outside results. Automatic archive readback completed
before retiring expanded cut IR and824 ELFs:current work has units.tar.gz
2,088,181,771 bytes and objects.tar.gz230,833,858 bytes. Exact old control
ELFs are retained at`.build/r-provider-6531-metadata/control-objects.tar.gz`;
small current reports at`.build/r-landed-6531-metadata/`. Frozen compiler
snapshot is`.build/r-next-compiler/`. The superseded1,890,190,745-byte cut
archive was retired before this build,with source/recipe/control retained.

M2 published the new1,020-root/e8e943776 cohort in2191f557 during this
already-started comparable round. Its full matching-image compilation and
composition are the next round;this old-cohort count is not transferred.
**End composed count23 on1,006/6531.**

## New-pin C++ round on e8e (2026-10-06)

The orchestration now accepts M2's published flat image directory directly:
`--native-build` selects `arch/x86/boot/bzImage` for a Kbuild directory or
`image.bzImage` for a published variant. It snapshots that image, `vmlinux`
and `System.map` under the existing shared build lock into the same standard
runtime layout. C++/libbpf derives the live IDs and addresses; Python performs
no code generation or source/IR transformation. Three snapshot/tool-selection
checks and ten existing orchestration/resource/retention checks pass on the
host; the two guests below are the execution evidence.

Source pin `/workspaces/canonical/20261006-e8e943776/`: **1,020 roots /
108,149 trace events**, kernel `e8e943776a60cbf3c402f19d73f0c13d13ad3fb0`,
stock Linux 7.1.8 and LLVM 18.1.3. The source IR, cohort and source BTF remain
at that pin. Frozen C++ `5bc8fbae` includes the landed runtime-constant lowering;
frozen native metadata recipe is `5d58047e`. No shared uncommitted C++ is built.
The actual executed native variant is
`/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`, image SHA-256
`d7f5ac6dc266dac18220aa35b6faeb1b498530d456d9532e4c146adb699d2da9`.
Its flat image was reused read-only; R performed no kernel rebuild. Later S
kernel changes are not measured by these guests.

| Measurement | Current round |
|---|---:|
| Canonical roots | 1,020 |
| Built in executable entry form / stock load attempts | 839 / 839 |
| Stock admitted / reloaded / published / bound | 26 / 26 / 26 / 26 |
| Exercised / clean running | 23 / 23 |
| Compiled root calls | 5,296 |
| Counted native fallbacks | 0 |
| BusyBox stdout identical / first divergence | yes / -1 |

Both real KVM guests use **four vCPUs / 2 GiB**, under the shared KVM lock.
Both exit0, emit `F_GUEST_END`, and have empty console-recovery lists. All839
stock verdicts are parsed; zero ELF-open/BTF-resolution barriers and zero
accepted reload, publication or bind failures. Every accepted object is
substituted in one guest without ELF rewriting. Native/composed BusyBox uses
the same pipe/cat workload described above and compares captured stdout.

| First end-to-end stage | Functions |
|---|---:|
| Load | 813 |
| Codegen | 101 |
| Entry | 66 |
| Extract | 11 |
| Lower | 3 |
| Workload: admitted but uncalled | 3 |
| Clean running | 23 |

Leading load clusters: denied native kfunc293, scalar dereference97,
store at log end93, atomic at log end57, typed container offset44,
other/interleaved43, scalar for pointer argument33, incomplete BTF argument27,
unsupported call ABI27, recursive BPF call26, distinct kfunc limit18 and
readonly access17. Store/atomic log endings and the interleaved group are
incomplete causes, not precise semantic explanations. Permission remains the
largest precise cluster for U's generated registration work; no verifier limit
or rule changed. All original diagnostics remain in the raw archive.

### Count movement

Same cohort/image M2 control (`5d58047e`): **825 built /24 admitted and bound /
23 running /5,608 calls /zero fallback**. Current: **839 /26 /23 /5,296 /zero**.
Movement is **compiled+14 /admitted+2 /bound+2 /clean running+0**. Fourteen
functions newly emit, none gains admission; no emission or admission is lost.
The two admission gains are `can_vma_merge_left` and `can_vma_merge_right`,
executing30 and18 calls. `is_mergeable_anon_vma` and `kernfs_active` execute0
here versus5 and32 in M2's control; both still admit and bind. This execution
variation offsets the two newly exercised admissions. Do not attribute an
uncalled provider to a compilation regression or repeat the workload to select
a larger count. `tracefs_d_revalidate` is also uncalled in both rounds.

C++ recipe and provider hints changed together: M2's retained recipe has no
provider-coverage seed; R uses25 prior admitted names. Names select only current-source bodies; all final objects were
rebuilt and reverified. This is a combined comparison, not isolated pass credit.
The14 build gains are `___d_drop`, `__d_lookup`, `__d_lookup_rcu`, `__d_rehash`,
`atime_needs_update`, `create_pipe_files`, `current_time`,
`inode_set_ctime_current`, `inode_update_time`, `kernfs_refresh_inode`,
`notify_change`, `proc_pid_make_inode`, `setattr_copy`, `shmem_get_inode`.
Eight reach denied native imports, two scalar dereferences, one misalignment
and three terminal store/atomic log cases. Their first failures remain visible.

Previous R completed control was **824 /25 /23 /7,090** on1,006/6531:
current **839 /26 /23 /5,296**, hence **+15 built /+1 admitted /+0 running**.
The cohorts share982 roots, add38 and remove24; cohort, kernel and compiler
changed together. `hrtimer_active` is a new-cohort admission with10 calls.
These deltas are descriptive, and call-count changes include scheduling and
background/control variation.

### All bound provider counters

| Function | Compiled root calls | Native fallbacks |
|---|---:|---:|
| __accumulate_pelt_segments | 12 | 0 |
| __x64_sys_rseq | 4 | 0 |
| arch_cpu_idle_exit | 81 | 0 |
| arch_scale_freq_tick | 83 | 0 |
| can_vma_merge_left | 30 | 0 |
| can_vma_merge_right | 18 | 0 |
| choose_idle_cpu | 31 | 0 |
| choose_new_asid | 65 | 0 |
| d_op_flags | 4 | 0 |
| fault_in_kernel_space | 227 | 0 |
| hrtimer_active | 10 | 0 |
| inode_just_drop | 4 | 0 |
| io_serial_in | 596 | 0 |
| io_serial_out | 3208 | 0 |
| irq_fpu_usable | 6 | 0 |
| is_mergeable_anon_vma | 0 | 0 |
| kernfs_active | 0 | 0 |
| mm_free_global_asid | 6 | 0 |
| name_to_int | 2 | 0 |
| rcu_is_cpu_rrupt_from_idle | 679 | 0 |
| reusable_anon_vma | 14 | 0 |
| sigaction_compat_abi | 19 | 0 |
| special_mapping_close | 18 | 0 |
| timestamp_truncate | 53 | 0 |
| tracefs_d_revalidate | 0 | 0 |
| vruntime_eligible | 126 | 0 |

Root counters include background/control boundaries. Private exports, native
imports and the workload's compiled-call share remain unmeasured. Zero counted
fallback does not mean zero native imports. This bounded output equality check
is not a general semantic-equivalence or rollback proof; no fault is injected
in this round. Arena compatibility isolates, not verifies.

Raw: `results/r-e8e-5bc8-20261006.tar.gz`; small round metadata is retained
under `.build/r-e8e-5bc8-metadata/`, frozen C++ under `.build/r-e8e-compiler/`.
Exact839 ELF objects and cut IR are archived/read back in the one reused
`.build/r-current-round/unified/` outside results. The obsolete2.09GB cut archive
was retired before building; exact824 prior ELF control remains in
`.build/r-landed-6531-metadata/control-objects.tar.gz`. M2's producer and
canonical image/IR are unchanged. Phase seconds, including lock waits:
metadata1167.7, extraction1205.1, build2540.9, admission114.4, composition7.9,
report0.3. Completed raw output is archived and read back before expanded
files are removed.

M2 adopted this exact round as its current canonical table in `b62cfe22`;
that publication is the same guest evidence, not an additional execution.

**End composed count:26 bound /23 clean exercised-running on1,020/e8e.**
