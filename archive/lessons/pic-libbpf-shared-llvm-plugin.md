# A shared LLVM plugin needed position-independent libbpf objects

The [October20 file-assembly memory runner](../experiments/p-asm-files/memory-20261020/analysis.md)
repeats the missing transitive include dependency in its loop and subprogram
plugins. Those recipes and the [October25 scalar-argument plugin](../experiments/p-asm-files/change-stack-flags-20261025/analysis.md) include the kernel tools headers and link shared `libbpf.so.1`, ELF and zlib; its initial missing `bpf/btf.h` failure is retained. Preparation failures remain separate from the
later stock admission and L1 execution of the unchanged memory bodies.

The [October19 type-closure continuation](../../experiments/v-verifier/TYPE-CLOSURE-SRCU-20261019.md)
finds another stale recipe: the current memory-loop pass includes BTF-backed
buffer analysis, but its old pilot builder supplies neither libbpf headers
nor the library. The first compile fails at `bpf/btf.h` before any user-copy
admission. Both pilot recipes now supply the kernel tools include roots and
link the shared `libbpf.so.1`; the corrected plugin builds. The original
preparation failure is retained separately from unresolved source operations.

A static libbpf archive suitable for a standalone executable is not automatically suitable for a shared LLVM plugin. Incompatible objects can stop host preparation before any BPF emission, verifier outcome or guest result. [Typed-store preparation record](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## What happened

On 2026-10-10 [2fd4a2c8](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) retains failed host preparation of its shared LLVM type plugin. The working LLVM 18.1.3 recipe uses PIC `sharedobjs/libbpf-in.o` with LLVM's shared-plugin flags. Build logs and commands remain in `results/u-typed-pointer-stores-20261010.tar.gz`, separate from later KVM cases. [Recipe](../../tests/typed-pointer-stores/README.md), [analysis](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

The 2026-10-10 withheld local-XOR trial repeated this host-only failure when its bindings plugin linked the canonical non-PIC static archive: `R_X86_64_TPOFF32` against `buf.0` could not be used in a shared object. Using the shared libbpf selected by WK repaired preparation. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-memory-xor-20261010.tar.gz`, `build-bindings-static-before.log` and the final plugin/KVM logs. The later 1,024 passing local cases did not cover the originals' LOCK prefixes; the candidate was removed and no admission gain is claimed.

The older [C++ caller-context retry](../history/data/lk-caller-context-cpp-20261005.tar.gz.md) retained `R_X86_64_PC32` against `values` while linking previously compiled LLVM IR into a shared host oracle. Its [attempt extract](../history/data/lk-caller-context-cpp-20261005.tar.gz.attempts.csv) shows that passing `-fPIC` at that link did not repair the input's relocation assumptions. The completed archived host commands use `-Wl,-Bsymbolic`, binding references to definitions within that controlled shared object. That changes symbol interposition and is suitable only where the fixture intends local binding; it is not a general replacement for compiling position-independent inputs. The [current host fixture](../../tools/componentizer/component_link/test-caller-context.py) instead requests `-fPIC` when producing its source bitcode. Keep this host packaging failure separate from the later stock guest admission and avoid attributing its repair to the BPF linkage retry.

The October 27 [test consolidation](../history/2026-10-27-orgt-runtime-tests.md)
repeats both preparation failures: missing `bpf/btf.h`, followed by a non-PIC
static libbpf relocation in the LLVM loop plugin. The shared pytest/lit tool
fixture now builds PIC libbpf from the current kernel source on the node disk;
FileCheck and the retained host semantic comparisons pass. No compiler or
verifier change is attributed to this build repair.

## Root cause

The [October 12 void-boundary checks/CSV](../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md)
repeat the earlier default-library lookup failure: `-lbpf` alone cannot find
the workspace's shared build. Adding its explicit library directory and runtime
path repairs preparation. Raw `results/sc-native-void-20261012/build-initial-failure.log.gz`
retains the failed command outcome separately from the 56 passing host groups.

The library objects did not satisfy the shared consumer's position-independent link requirements. This is a host build mismatch, not evidence of a Linux, BTF or verifier defect. [Recorded prerequisite](../../tests/typed-pointer-stores/README.md). The October 5 fixture likewise produced source bitcode without `-fPIC`; applying that option only to the later shared-library command did not supply suitable input relocation assumptions. The [whole historical fixture at 22e36a0b9](https://github.com/eunomia-bpf/ebpfos/blob/22e36a0b9f2d9724b518547e69d4ffc8531f0faa/tools/componentizer/component_link/test-caller-context.py) and [failed host command](../history/data/lk-caller-context-cpp-20261005.tar.gz.attempts.csv) establish this preparation error separately from its BPF backend and guest tests.

## Options and trade-offs

Using existing PIC objects preserves the same libbpf C API with little preparation work. Rebuilding a PIC archive costs build time and a small output. Dynamic linking adds an actual runtime library/version dependency; a standalone executable changes packaging and invocation. None solves the pointer-store safety argument or demonstrates kernel performance. These choices fit [Design C++ LLVM/libbpf compilation](../../docs/design.md), without Python product generation or canonical IR/BTF/image copies.

For the October 5 controlled native oracle, `-Bsymbolic` retained the already compiled fixture but bound its definitions locally, sacrificing symbol interposition. Producing PIC bitcode from the start retains ordinary shared-library binding with a small rebuild; a standalone oracle would avoid shared-library packaging but require a different invocation harness. None changes Linux source semantics in the BPF object or supplies a stock-verifier repair. The archived fixture compared unchanged executable sections across its linkage retry; the [separate guest verdicts](../history/data/lk-caller-context-cpp-20261005.tar.gz.guest-verdicts.csv) show the global rejection and static admission, with per-call cost unmeasured. Local oracle binding must not be generalized to Linux exports whose interposition matters. [Historical commands](https://github.com/eunomia-bpf/ebpfos/blob/22e36a0b9f2d9724b518547e69d4ffc8531f0faa/tools/componentizer/component_link/test-caller-context.py), [recovery analysis](../history/data/lk-caller-context-cpp-20261005.tar.gz.md).

## Decision and rule location

The [diagnostic README](../../tests/typed-pointer-stores/README.md) owns its PIC recipe; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns preparation/execution evidence and disk use. The later candidate is still stopped on a wrong-value admission. A working plugin link did not validate it. [Outcome](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

The October 5 host failure was repaired in the archived controlled oracle by local binding; the [current fixture](../../tools/componentizer/component_link/test-caller-context.py) requests PIC during bitcode production. That preparation problem is closed for the fixture. Complete compiled Linux closure and runtime performance remain separate open obligations in [the design](../../docs/design.md); the bounded native oracle does not establish them. [Recovered scope](../history/data/lk-caller-context-cpp-20261005.tar.gz.md).

## Notice it early

The October 12 [IRQ native-boundary check/CSV](../../experiments/p-asm-files/native-irq-flags-20261012.md)
repeats `R_X86_64_TPOFF32` against `libbpf_errstr.buf` when the retained image's
static libbpf is linked into the frozen type plugin. A default `-lbpf` retry
also fails because only the versioned system library is installed. Reusing
the existing shared library under `.build/libbpf-syscall-probe/build/` repairs
the plugin build and source import/codegen. Both failed links remain compressed;
there is no KVM or admission result in this check.

Link the small plugin before launching a guest. Inspect the object form of static dependencies and retain the first linker diagnostic, separately from program emission and admission. [Failed host attempts](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

For a bitcode-based oracle, inspect the source compilation options as well as the final link command. A host `R_X86_64_PC32` failure precedes guest execution; confirm whether local binding is intentional before accepting `-Bsymbolic`. [October 5 preparation evidence](../history/data/lk-caller-context-cpp-20261005.tar.gz.attempts.csv).

## Related lessons

[Static-library dependencies](static-library-source-dependencies.md), [shared-library drift](frozen-tool-shared-library-drift.md), [frozen headers](../../docs/dev/lessons/frozen-compiler-header-layout.md), [typed-store read facts](typed-store-read-facts.md).

The [read-only aggregate-unit run](../history/data/lk-cpp-unit-constants-20261005.tar.gz.md) retains the same input-versus-link distinction. Its [host observations](../history/data/lk-cpp-unit-constants-20261005.tar.gz.host-observations.csv) show `R_X86_64_PC32` against `settings` after the structural constant repair, while `-fPIC` appears only on the failed shared-library link. Later commands compile the input bitcode with `-fPIC` and reach the source-unit and refusal controls. The shared-oracle packaging failure is distinct from immutable-data remapping and from stock verification; no warning, linker flag or successful host result supplies guest admission.

The [indirect-member archive](../history/data/lk-indirect-members-20261005.tar.gz.md) supplies another retained `R_X86_64_PC32` failure against `current` after passing `-fPIC` only at shared-library link time. Its [attempts](../history/data/lk-indirect-members-20261005.tar.gz.attempts.csv) retain the original failure; the [historical repaired writer](https://github.com/eunomia-bpf/ebpfos/blob/e230ec168/tools/componentizer/component_link/test-indirect-members.py) uses `-Wl,-Bsymbolic` for the controlled local oracle. That host binding assumption is not a general Linux symbol-interposition repair or stock admission result. The final guest separately executes ordinary callback subprograms.

The [October 8 LFENCE preparation](../history/data/p-inline-lfence-20261008.tar.gz.md) repeats the non-PIC `R_X86_64_TPOFF32` failure against `buf.0`, after an earlier missing `bpf/btf.h` diagnostic. Its recovery preserves both failed attempts separately from the matched compiler comparison and separately archived KVM control. A further [generator/pass-plugin role mismatch](generator-used-as-llvm-pass-plugin.md) failed LLVM's entry-point lookup; that interface failure is distinct from this relocation requirement. Frozen and verified host controls pass, while the separately saved final timestamp-alternative control fails, so successful packaging does not establish all host controls or current Linux admission.

The 2026-10-11 [typed-reader preparation](../archive/experiments/u-imports/typed-object-arguments-20261011.md)
repeated `R_X86_64_TPOFF32` against `buf.0` with the existing executable's
static archive. Linking the host's shared `libbpf.so.1` repaired the plugin;
standalone controls retained their static library. Raw `initial-build.log` and
`build-final-rule.log` remain under `results/u-typed-object-arguments-20261011/`.
This was a host prerequisite, not a verifier rejection.

## Shared SONAME recurrence, 2026-10-11

[The CPU step](../archive/experiments/u-imports/percpu-symbols-20261011.md) retains
`build-*-final.log` (missing `-lbpf`), `build-*-final-static.log`
(`R_X86_64_TPOFF32`) and successful `build-*-final-soname.log` under
`results/u-percpu-symbols-20261011/`. WK's `-l:libbpf.so.1` recipe repairs
plugin linkage without rebuilding the canonical archive. These failures
precede all final host controls and establish no verifier outcome.

The [SC callable-value check/CSV](../archive/experiments/sc-static-calls/FROZEN-CALL-VALUES-20261011.md)
again records missing `-lbpf` in `supported-build.log`; the same
`-l:libbpf.so.1` recipe succeeds in `supported-build-final.log`, retained in
`results/sc-core-field-effects-20261011.tar.gz`. This host preparation retry
supplies no execution or admission result.

The [unused dynptr regression check/CSVs](../../experiments/v-verifier/DYNPTR-UNUSED-REGRESSION-20261011.md)
repeats both failures: the canonical executable archive rejects with
`R_X86_64_TPOFF32`, and `-lbpf` has no development alias on this host.
The unchanged WK recipe, `-l:libbpf.so.1`, builds the type plugin. Raw
`results/v-dynptr-unused-20261011.tar.gz` retains both failed commands/logs
separately from the later independent Linux admission and differential run.

The [KOperation read-profile repeat/CSV](../../experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md)
again hit `R_X86_64_TPOFF32` with the canonical static archive; both coherent
plugins built with the existing `-l:libbpf.so.1` recipe. The terminal-only
linker failures are explicitly identified in `preparation-notes.txt` under
`results/v-koperation-read-profile-20261011.tar.gz`; later host and KVM logs
are retained separately. The effect-only compiler candidate was withdrawn.

The [2026-10-11 user-window step/CSV](../../experiments/p-asm-files/user-window-20261011.md)
repeats `R_X86_64_TPOFF32` with the executable archive. WK's existing
`-l:libbpf.so.1 -lelf -lz -lzstd` recipe builds the shared binding plugin;
failed and successful commands/logs remain under `results/p-user-window-20261011/`.

The October 12 [register-output ABI/CSV](../../experiments/v-verifier/REGISTER-OUTPUT-ABI-20261012.md) repeats the canonical static archive's `R_X86_64_TPOFF32` failure when linking a shared type plugin. Reusing the existing shared libbpf repairs the link without copying canonical assets. The archive retains the observed tool-output error record (not a complete failed build log), successful frozen sources/plugins and their hashes, separately from the actual KVM controls: `results/v-register-output-20261012/raw.tar.gz`.

The [IDTR check/CSV](../../experiments/p-asm-files/idtr-20261012.md) repeats both
the static archive relocation error and missing `-lbpf` development alias.
Linking the existing `/lib/x86_64-linux-gnu/libbpf.so.1` repairs the live binding
plugin; `results/p-idtr-20261012/bindings-live-build.log` retains the failures
separately from KVM. No canonical library is copied.

The October 13 [Forwarded buffers/CSV](../../experiments/v-verifier/FORWARDED-BUFFERS-20261013.md) repeats the executable-archive relocation failure and missing `-lbpf` alias. `-l:libbpf.so.1` repairs host plugin linking. Compressed preparation notes distinguish the terminal-only first diagnostics from the later KVM results; no guest starts in those failed builds.

The [October 13 stock CPU-read check/CSV](../archive/experiments/sc-static-calls/STOCK-CPU-20261013.md)
links its standalone executor against static libelf and initially omits
libzstd, producing unresolved `ZSTD_*` symbols. Adding `-lzstd` after libelf
repairs that host link. `cpu-build-retry-3.log.gz` and `cpu-link-final.log.gz`
retain both outcomes in `results/sc-stock-cpu-20261013/`; neither is a verifier
verdict. Shared compiler plugins continue using the existing shared libbpf.

The [October14 formatted binding report/CSVs](../../experiments/p-asm-files/formatted-bindings-20261014.md)
repeats this trap: shared-plugin linking against the retained non-PIC archive
fails with `R_X86_64_TPOFF32` on `libbpf_errstr.buf`. The shared libbpf link
succeeds before scoped checks. Raw `results/p-formatted-bindings-20261014/`
retains both builds; no failed build receives compilation/admission credit.

The October15 [early native-contract comparison/CSV](../../experiments/v-verifier/NATIVE-CONTRACTS-BEFORE-READS-20261015.md) repeats `R_X86_64_TPOFF32` with the kernel executable archive. The existing `-l:libbpf.so.1` recipe builds the added pass; both commands/logs remain in its checked archive. This host repair supplies no admission: the whole67-root scope stays3→3.


The October15 [erased-input class](../../experiments/v-verifier/ERASED-OBJECT-INPUTS-20261015.md) repeats R_X86_64_TPOFF32 when linking a shared LLVM plugin against executable-only static libbpf. Linking the existing shared libbpf succeeds; both failed/successful build receipts are archived under results/v-erased-object-inputs-20261015/.

The [generated scheduler caller-storage repair](../archive/experiments/u-imports/program-storage-20261015/analysis.md) repeats the host packaging error: its initial shared plugins used the executable's non-PIC canonical libbpf archive and failed with `R_X86_64_TPOFF32`. The matched retry uses WK's existing `-l:libbpf.so.1` for both plugin arms. The initial command script and labelled tool-output transcription remain in the raw archive, separately from successful host controls and final KVM loads. This is a prerequisite repair, with no verifier gain attributed to library linkage.

The October16 [scheduler instruction audit](../experiments/p-asm-files/scheduler-instruction-audit-20261016/analysis.md) finds that the older DIV-family test no longer supplies the compiler's transitive `bpf/btf.h` include or shared libbpf dependencies. Its initial build fails before any test or guest. The repaired test uses `kernel/tools/lib` and the existing `-l:libbpf.so.1 -lelf -lz` shared-link recipe. `divide-controls.log.gz` and `divide-controls-coherent.log.gz` in `results/p-scheduler-code-audit-20261016/` retain the failure and final 200,000-pair host check; neither is a kernel admission or timing result.

The [October16 RT whole-module storage repair](../../experiments/rt-live/storage-analysis.md)
repeats the non-PIC libbpf TLS relocation failure during plugin construction.
The standalone control can use the static archive, while the shared plugin
uses the retained shared library and its runtime path. Keep that failed host
link separate from the matched compiler replay:328→12 storage refusals, with
no KVM, module admission or execution claim.


The October16 [fixed callback replay](../experiments/p-asm-files/native-callback-20261016/analysis.md) repeats the non-PIC archive failure for its matched baseline plugin (`R_X86_64_TPOFF32` against `buf.0`). Linking the existing `/lib/x86_64-linux-gnu/libbpf.so.1` succeeds; the standalone tools may use an executable archive. Failed/corrected commands and logs remain in `results/p-native-callback-20261016/`; neither failed link receives source-call or admission credit.


The [October18 native-binding diagnostics/CSV](../experiments/p-asm-files/static-prototype-bulk-20261018/analysis.md) repeats the missing -lbpf development-alias failure in the discarded annotation census. Link the existing libbpf.so.1 for this non-shared CLI. Both1791-unit screens yield0 candidates;neither changes product code or supplies admission evidence. The failed link and exact diagnostic tools remain in the compressed raw.

The [October 19 checked-alias repair](../archive/experiments/u-imports/checked-alias-contracts-20261019/analysis.md) repeats the executable-archive trap: the retained native libbpf archive fails a diagnostic shared-plugin link with `R_X86_64_TPOFF32` against `buf.0`. Linking the host `libbpf.so.1` repairs both matched plugins; the static archive remains appropriate for the standalone differential client. The original linker log is retained under `results/u-const-forwarding-20261019/build.log.gz`. This host failure precedes every new guest result.

The October20 [finite pointer-loop replay/CSV](../experiments/p-asm-files/pointer-loop-iterators-20261020/analysis.md) repeats both host build traps: missing transitive `bpf/btf.h`, then `R_X86_64_TPOFF32` against `buf.0` when the executable libbpf archive is linked into a shared plugin. Supply the existing kernel-tools headers and link the installed `libbpf.so.1`, as the frozen baseline plugin does. Both failed commands remain host preparation failures in `results/p-linked-loops-20261020/`; neither receives verifier or execution credit.

The [October24 atomic writer controls](../archive/experiments/u-imports/atomic-field-writers-20261024/analysis.md) retain another missing transitive `bpf/btf.h` preparation failure. The shared `tools/componentizer/plan/build-x86.sh` now supplies kernel tools include paths and links the installed shared `libbpf.so.1`. Six atomic lowering groups pass after the repair; this supplies no KVM or admission credit.

The [RT task-loop fault trial/CSV](../archive/experiments/rt-linking/scheduler-loop-fault-20261024/analysis.md) repeats the non-PIC archive failure while building the NULL/scope and loop plugins. Both shared builds use the existing system `libbpf.so.1`; standalone guest controllers keep the kernel-build static archive. The failed link logs remain separate from the successful direct-rejection and checked-fault KVM runs.

## sched_ext baseline loader, 2026-10-26

The [sched_ext baseline/CSV](../experiments/eval/sched-ext-baseline-20261026/analysis.md) first passes -static through the upstream scheduler Makefile to libbpf, which builds a shared library and selects non-PIC libelf.a; its TLS relocation refuses the shared link. This version does not implement BUILD_STATIC_ONLY. Build upstream dependencies with their normal flags, then statically link the already-built scheduler object against libbpf.a and its dependencies. Earlier output-directory and missing cgroup-field setup errors stay in the attempts CSV. The corrected upstream policy runs in KVM with 384 digests matching the host result; none of these setup repairs changes verifier semantics or the canonical image.

The ORGT pytest/lit fixture repeats the transitive-header and non-PIC archive
failures. One shared build supplies the selected kernel-tools includes, a PIC
libbpf archive, ELF, zlib and zstd. Its dependency files include local headers;
commands and macro variants have separate cache entries, so the assembly CLI
and plugin cannot overwrite each other's binary. Locks and atomic publication
prevent concurrent fixture builds from observing an incomplete output. Raw
setup failures remain in `/var/tmp/orgt/`; they carry no KVM credit.
