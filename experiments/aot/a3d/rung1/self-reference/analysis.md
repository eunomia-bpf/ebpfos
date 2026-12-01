# Singleton function-address and call fixups in rung 1

Question: can an entry which takes its own address be loaded and exported by the upstream JIT without replacing that address with a relative BPF instruction index?

## Setup

TEST/IMAGE's current rung-1 compile-to-load check consumes the UNITS compiler and shared cache. Its compilation and packaging stages succeeded. The retained #32 minimal-image export then failed after loading `do_restart_poll`: `objects.csv` records error 2 (`ENOENT`). Its translated instructions contain a `BPF_PSEUDO_FUNC` reference to the sole entry. The same failure appears in other completed export batches; no coverage or failure ranking was computed.

The existing AOT relocation control now supplies a raw socket program with complete static-function BTF, an explicit zero-byte trusted compiler frame and a self-address load. Normal verification retains its callback-cycle rejection. Its privileged source-trusted load runs the original return-7 body before and after export. The export must contain a `self_reference` absolute relocation with addend zero. No callback recursion executes.

The repaired image is Linux 7.1.8+ #47, kernel `49ad935fc3ee8dc89a59040159c9799c82024f3d`, at `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`; its hash and declared Native encoder are in config.json. The sole retained build directory is reused. The unrelated linker-script draft already present in that build remains uncommitted.

The actual `do_restart_poll` object and frame input were copied unchanged from IMAGE's prepared UNITS products into `build/rung1-self-inputs/actual`. The current production `image_export` admits and exports those same bytes on #47. It creates no live link and never invokes that source body. This is a focused export diagnostic, not a substitution of #47 for the matching #32 full-rung cohort.

## Change

`bpf_jit_subprogs` previously returned early when there was only one subprogram outside the native-frame entry path. A sole entry can still contain `BPF_PSEUDO_FUNC`. The early return now checks for those operands; when present, the same stock subprogram splitter records the index, patches the final JIT address and retains the normal function metadata. No separate resolver, verifier permission or runtime adapter is added. Programs without such operands keep their existing path.

The existing exporter builder also links `runtime/link/entry_bpf.c` for `image_export`, supplying the shared operations-map API which its production loader now uses. The observed missing-symbol build log is retained. The existing AOT test follows the supplied kernel configuration: enabled return-thunk mitigation requires its relocation; disabled mitigation requires the actual RET/SLS tail. Its other relocation, literal-integer, live-result and refusal assertions remain.

## Results

| Check | Result | Evidence |
|---|---|---|
| Normal singleton verification | Callback-cycle rejection retained, -7 | Final self-reference-normal.log |
| Baseline #46 source-trusted load/export | Load succeeds; export ENOENT | before-frames raw guest |
| Focused host guards | Pass, 4.64 s | unit log |
| Existing configured AOT KVM control | Pass, 7.26 s | final-configured raw guest |
| Retained rung-1 source object on repaired image | Trusted load 0, normal rejection -13, export 0 | actual-source-final loads.csv/objects.csv |

Raw output is under `results/verifier-rung1-self/`; command/build/test logs use the same prefix at `results/`. Rejected fixture preparations are retained: libbpf refused a static ELF entry; a global BTF callback failed the stock static-callback rule; another raw preparation lacked the mandatory trusted frame metadata. None establishes the claimed baseline export defect. `before-frames` is the valid ENOENT reproducer. Intermediate post-fix runs exposed missing test configuration and an unconditional thunk assertion on a mitigation-disabled image; only `final-configured` is the complete passing test.

## Limits and conclusion

The JIT now resolves a sole entry's function address through its existing fixup path, and the retained rung-1 failing body exports in a focused real KVM run. Safety verification still rejects the unsupported callback cycle and the actual source body; the source-trusted tier retains its stated source/compiler premise. No verifier check is loosened.

The complete matching rung-1 export and native/AOT boot comparison remain unfinished. The original #32 image has not been rebuilt with this fix, and this experiment does not execute `do_restart_poll`, an exported AOT body or a complete rung AOT image. IMAGE/TEST must consume the repair in the matching rung-1 inputs before proceeding up the ladder. Unfinished pointer-record ABI and planner review work remains deferred to the maintainer's rung-load/boot priority.

## Direct recursive calls (2026-11-01)

The same rung-1 export also silently mis-emitted direct recursion. The retained `__release_child_resources` body in `batch-006/run/objects/entry-589-0.o.gz` reports export error 0, but the recursive call at its text offset 0x44 has `R_X86_64_PLT32 bpf_jit_alloc_exec_limit+4`. Its source calls `__release_child_resources(tmp)` at that point. The relative BPF call operand had reached native address lookup without the singleton subprogram fixup, so it became an unrelated helper address. This is a real call-boundary error even though loading and export returned success. The bad source body was never executed.

The shortcut now recognizes both `BPF_PSEUDO_FUNC` and `BPF_PSEUDO_CALL`. Both use the existing stock split/index/final-address path; ordinary Native calls and programs without either operand retain their existing path. No verifier permission, recursive-call allowance, limit, call adapter or host relocation repair is added.

The same AOT KVM test now exercises a direct self-call as well as the self-address load. Ordinary verification still rejects direct recursion with -22; the privileged source-trusted control receives an explicit zero-byte frame. The control's inner call gets a null argument and immediately returns, so its execution is finite. The valid baseline exports only this call control: it returns error 0 but relocates to `bpf_jit_supports_far_kfunc_call+9`, rather than `self_call-4`. The Python ELF assertion rejects it before any bad recursive body executes. An initial baseline attempt stopped at its expected-error mismatch (-22 for direct recursion versus -7 for the address cycle); that is not the causal counterexample.

The repaired kernel is `2145f9d7f175faab45921609747a2d2a9bf5f246`, Linux 7.1.8+ #48, with the same declared Native encoder and sole build directory. The final controller retains the original self-address live-before/live-after assertions and additionally executes the bounded recursive control after export. Its relocation must be `R_X86_64_PLT32 self_call-4`; the old literal-address, native-data, symbolic-value refusal, context and configured return-tail controls remain.

| Recursive-call check | Result | Raw evidence |
|---|---|---|
| Actual frozen rung-1 source export on #32 | Incorrect helper call despite export 0 | Original batch-006 entry-589 object; retained before-export.o |
| Isolated source-trusted control on #47 | Incorrect helper relocation; ELF assertion fails, no recursive execution | recursive-before-valid log/guest |
| Focused host guards | Pass, 19.43 s | recursive-unit.log |
| Corrected KVM control on #48 | Self-call relocation and bounded execution pass, 8.76 s | recursive-final-guards log/guest |
| Reusing the actual frozen source object on #48 | Setup fails at unresolved private `.str.16.3621`, before source verification/JIT/execution | recursive-actual log/guest |

The actual prepared BPF object, frame table, source plan and original bad AOT object are retained under `build/rung1-self-inputs/recursive`; config.json records their hashes. The #48 SDK is a different Native cohort from the frozen #32 image, so the unresolved private string must not be rebound to an arbitrary global or counted as another source verifier rejection. The isolated control is the causal regression for this kernel extension; the original #32 source object establishes its relevance to the pending rung boot. The earlier native-frame entry changes also bypassed this shortcut for their supported entry class; this extension repairs the remaining singleton path without requiring that class.

Rung 1 is still incomplete. Its matching full export and AOT boot need this call-fixup repair in their matching kernel inputs. Repackaging only a root's function-address operands leaves direct self-calls present, so successful load/export alone does not clear this observed bug. No full-rung, source-body execution or native/AOT equivalence claim is made here. Other ABI/planner work and rung 2 remain deferred.

## Matching current-kernel inputs (2026-11-01)

The frozen #32 body could not be re-exported using a newer unrelated SDK because its private string symbol had changed. To consume the landed call-boundary/JIT fixes coherently, the existing `tools.aot.build` now prepared a current-kernel minimal Native capture in VERIFIER's sole build directory. It starts from the rung-1 minimal configuration, captures the linked Native object and full optimized IR together, retains the separate startup modules, and uses the declared C4 Native encoder. The input directory is `/workspaces/VERIFIER-inputs/rung1-current`. The current kernel is `2145f9d7f175faab45921609747a2d2a9bf5f246` with the recorded shared linker-script and views drafts; this is a tested shared-tree capture, not a clean revision isolation claim. #48's image, Native vmlinux/config and map remain under `/workspaces/VERIFIER-inputs/abi-48`.

The generic boot comparator compares original Native32 with new Native49 using the existing BusyBox and virtio workloads and both output streams/device bytes. Both arms are Native. The comparator's internal `aot` label names the Native49 candidate only in this preliminary control; it is not evidence of any AOT boot.

UNITS extracted the actual current `__release_child_resources` definition from that same full-LTO source. Its existing reader/passes and shared cache compiled the focused input with the already validated current ABI backend. The current producer is needed because UNITS' older backend binary predates the landed ABI fixes; the shared UNITS directory was left unchanged. `reemit.pin` retains the backend in the local profile. The subsequently published COMPILER `1f475108cf` packager repair is also pinned there for future full preparation.

| Matching-input check | Result | Time |
|---|---|---:|
| Resumed minimal Native/source capture | Exit 0, #49 image and matching Native/IR/modules retained | 481.56 s |
| Original Native32 versus Native49 workload/device outputs | Match; both arms Native | 9.84 s |
| Focused UNITS extraction | Exit 0 | 14.14 s |
| Actual source compilation through shared cache/current backend | Compiled | 2.09 s |
| Actual source verifier/JIT export in matching Native49 KVM | Trusted load 0, ordinary recursive-call rejection -22, export 0; PLT32 self-call -4 | 11.03 s |
| Published constant-user packager repair on the focused input | Same emitted input; successful export verdict reused from the shared cache | 1.36 s for export/cache step |
| Existing compile-to-load orchestration unit | Pass | 0.28 s |

The actual exported body now calls `__release_child_resources` and `_printk`, with the expected PLT32 addends. The earlier unrelated-helper target is absent. The resource body itself is never invoked by this diagnostic. Raw receipts and commands are in `results/verifier-rung1-current/`; `focused-call-relocations.json` retains the ELF check. The first Native launcher was intentionally stopped before link and resumed through existing `run_step` so terminal status survived; that interruption is not a compiler rejection.

`current-rung.json` hands these inputs to the existing rung-1 A/B tests, using the same UNITS source command/cache, producer, loader, JIT, exporter and AOT builder. No new runner, function selection, runtime adapter or pipeline is added. Canonical TEST/IMAGE recipes and the existing old32 work are unchanged. The full source command over every captured module completed with exit 0 at `/var/tmp/VERIFIER-rung1-current/compiled`; its launch/terminal receipts use `all-source-*` under the same raw directory. The existing complete preparation/export/AOT continuation is active. The focused extraction is a regression control and is not supplied in place of that full command.

This resolves the matching-input prerequisite for the observed call defect. The complete current-rung compiled load/export and AOT boot comparison remain unfinished. The old32 packaging regression was repaired; its later full export and production AOT link complete successfully, but its AOT boot panics in the recursive-call case recorded below. Neither the Native comparison nor the focused source export establishes whole-rung A or B, broader verification or resource lifetime.

TEST independently repeated the actual current-rung source export in a fresh
Native49 KVM guest at `262e94679a`. The normal verifier rejects recursion
with -22; trusted load and export succeed, and the emitted PLT32 call targets
`__release_child_resources-4`, alongside `_printk-4`. The command and assertions
take 8.41s; raw output, calls and status are in
`results/test-20261101T005651Z/`, with central log/exit 0 under the same stamp.
The existing production exporter uses an isolated experimental verdict cache
for this fresh guest; the shared source compiler/cache is untouched.

TEST also reads the retained original Native32 export and confirms its
`bpf_jit_alloc_exec_limit+4` call at offset 0x44. This is historical real-guest
output, not a newly executed counterexample. The two source inputs belong to
different matched Native cohorts; the controlled kernel counterexample above
establishes the kernel fix. Neither actual resource body is invoked. The full
Native49 source command and original Native32 binding/export continuation
remain separate active work; no duplicate whole-rung job or AOT boot is run.

## Boot-visible recursive source: do_clear_cpu_cap

IMAGE's completed Native32 full-source export and production link produced an
AOT #41 image that panicked before userspace: a NULL write at address 0x63,
with `bpf_jit_alloc_exec_limit+0x2` called from `do_clear_cpu_cap`. Its exported
object already contained the wrong helper targets before final link. The
linker resolved those incorrect records faithfully. The question for this
focused follow-up is whether the existing generic singleton-call repair also
preserves this actual boot-visible function's self calls.

The retained completed Native49 UNITS input is `compiled/0_1635/lowered.bc`.
COMPILER pins it under `/workspaces/asm-inputs/build/boot-self-calls/0_1635` and
uses the matching cohort's existing packager, backend, target bindings,
production exporter, native object/configuration and Linux 7.1.8+ #49 guest.
No source compilation is replayed and no production population is selected or
restarted. The guest uses host CPU and 2048 MiB with sufficient available
memory checked before launch. The existing shared verdict cache supplies a
fresh guest result for this actual case; its raw objects/loads and kernel
version are retained under `results/asm/boot-self-calls-kvm/`.

| Boot-visible check | Result | Evidence |
|---|---|---|
| Supplied Native32 full-source AOT boot | Panics before userspace through wrong exported helper target | `results/rung1-minimal/constant-use-repair/aot-boot-panic.txt` |
| Supplied Native32 export before final link | PLT32 targets `bpf_jit_alloc_exec_limit-2` at 0x72 and `bpf_prog_alloc_no_stats+0x1ab` at 0x190 | Same raw directory, `do-clear-export-relocations.txt` |
| Matching Native49 retained-source package, LLVM verify, BPF emit and target binding | Pass | `results/asm/boot-self-calls-prepare.log` |
| Matching Native49 real KVM load/export | Trusted load/export pass; normal verifier -13 retained; JIT/export errors zero | `results/asm/boot-self-calls-kvm/run-output.tar.gz` |
| Native49 exported call relocations | `do_clear_cpu_cap-4` at the same 0x72 and 0x190 offsets | `results/asm/boot-self-calls-kvm.log` |

The fresh guest takes 5.44s. The actual `do_clear_cpu_cap` body is loaded and
exported, not invoked. Its Native49 source/oracle inputs differ from the old
cohort, so this is an additional real-source regression control, not the
controlled kernel causality experiment above. Raw exported executable bytes
are not identical between cohorts, even after excluding relocation fields;
`results/asm/boot-self-calls-text-comparison.json` retains that failed identity
expectation. No instruction-equivalence claim follows from this comparison.
The target assertions in the actual export check pass. No new compiler rule,
wrapper, native fallback or host unit item is added.

The generic upstream singleton-call repair produces correct original self-call
relocations for the boot-visible case as well as the earlier resource case.
This closes the focused target check, while complete matching Native49
load/export and native/AOT boot acceptance remain pending. The Native32 boot
panic remains a real failure and is not replaced by this focused export result.


VERIFIER independently reused the already packaged `0_1635` output of the
completed all-source Native49 command, without replaying source compilation or
mutating the active all-body preparation. The initial export reused COMPILER's
just-published shared verdict. A separate fresh Native49 KVM run using an
isolated verdict cache then retained ordinary rejection -13, trusted load 0 and
export 0. The actual PLT32 relocations at 0x72 and 0x190 both name
`do_clear_cpu_cap` with addend -4. The exported CPU body is never invoked.

| Independent check | Result | Raw |
|---|---|---|
| Fresh matching Native49 CPU-source load/export | Pass, 6.45s command time | `results/verifier-rung1-current/cpu-self-fresh-kvm/` |
| Exported CPU self-call target assertions | Pass | `results/verifier-rung1-current/cpu-self-call-relocations.json` |
| Existing compile-to-load recipe unit | Pass | `results/verifier-rung1-current/cpu-self-recipe-unit.log` |

The full matching source command completed successfully; the original
continuation is preparing every emitted body before binding and KVM export.
It already schedules the existing rung B function, and retains exclusive use
of `/workspaces/VERIFIER-inputs/build` for that upcoming link. IMAGE follows
that same run. This independent check supports the generic call fix at the
observed boot site; it does not clear the Native32 panic or complete Native49
whole-rung A/B. No product code, runtime check, new test item or extra source,
full preparation or AOT boot job is added.

TEST also checked the CPU artifact produced by the full all-source export,
not another focused compilation. The published batch-003
`do_clear_cpu_cap` object has PLT32 relocations at 0x72 and 0x190, both to
`do_clear_cpu_cap-4`. The old helper targets are absent. The post-guest artifact
assertion passes at `results/test-20261101T023240Z/cpu-full-export-check.json`;
its central log and exit record use the same stamp. No extra guest was run.
The complete aggregate had not yet been published when this check ran, so
this object was inspected only and was not used as a partial image input.
Whole-rung export and the already-scheduled Native49 B check remain pending.
