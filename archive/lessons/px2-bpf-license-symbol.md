# A BPF section name can collide with a global symbol

The L6 rule fixture repeated this source-emission refusal with a variable
named `license` in section `license`. The [fixture](../../runtime/tests/kernel_rule.bpf.c)
uses `_license` while keeping the GPL section. This was a Clang preparation
failure before any program load, not a verifier rejection.

The [October21 linked-body measurement/CSV](../experiments/eval/witnessed-linked-bodies-20261021/analysis.md) records a packaging variant: source-only compiled-unit linking drops the unused fixture license. Prepared-IR composition avoids an independent BTF-remapping refusal, then a real guest rejects the missing GPL declaration. A separate C++ fixture module restores that declaration using the kernel short-wchar ABI; the default wchar flag first refuses at LLVM linking. The next guest reaches the typed-write-authority rejection. These retained refusals yield no new price; license packaging does not change verifier policy or the Linux body.

The [October19 user-memory continuation](../../experiments/v-verifier/TYPE-CLOSURE-USER-MEMORY-20261019.md)
repeats the `license` symbol/section collision in an aborted diagnostic driver.
An earlier emission refusal had left zero-byte output; the ad-hoc shell
continued into driver-only linking before code generation failed on the
colliding name. No usable source object, load or guest followed. Retain the
failed logs and stop dependent processing at the source refusal; do not count
successful intermediate commands as source emission. The unused driver was
removed, while the separate adjusted-view KVM result is unaffected.

The recorded failure or scope limit shows why a BPF section name can collide with a global symbol.

## What happened

The [October22 short-loop execution/CSV](../experiments/p-asm-files/short-source-loops-20261022/analysis.md) also reconstructs a test wrapper without its GPL declaration and with the socket section after normal caller compilation. The corrected wrapper restores the existing syscall-program/GPL convention, using the distinct __fixture_license symbol; both original Linux functions then load and pass 8,192 separate native/eBPF KVM comparisons. The refused preliminary packages remain raw diagnostic evidence, not verifier-body regressions or completed comparisons.

The [October 20 pointer-result fixture/CSV](../experiments/p-asm-files/pointer-results-20261020/analysis.md) repeats the duplicate `license` symbol before code generation. Naming the variable `fixture_license` preserves GPL metadata. The native oracle keeps its original section; a host LLVM tool selects the BPF syscall section only after ordinary linking, avoiding the earlier libc-section collision. The failed preparation remains in `results/p-pointer-results-20261020/fixture-license-failure.log`; it contributes no execution verdict.

The [October 11 KOperation reader control/CSV](../../experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md)
also named a fixture variable `license` in section `license`, stopping LLVM 18
before KVM. Removing that duplicate fixture declaration lets the existing
component pass supply the GPL section. The initial log remains under
`initial-license-collision/` in `results/v-koperation-readers-20261011.tar.gz`.

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

LLVM 18 rejected a variable named `license` placed in section `license` as an
already-defined symbol. Renaming the variable `_license` left the GPL section
unchanged and compiled. Raw: `results/proto-code-quality-20261010/failed-license-codegen.gz`.
The prototype fixture uses separate names; this is an assembler namespace fact,
not a verifier rejection or a change to the source function.

## Root cause

The assembler saw the section and global variable under the same symbol name.

On 2026-10-11 a native oracle retained BPF's `syscall` section attribute. Its call to libc `syscall(ARCH_GET_FS,...)` resolved to that section's first instruction instead: the driver treated syscall number 158 as a request pointer and faulted before changing FS. A reconstruction returns SIGSEGV and its disassembly retains the misbound call. Omitting BPF section attributes only in the native fixture restores the libc reference; 1,024 host cases then pass. Raw `results/p-fsbase-20261011.tar.gz` retains the initial attempt, reconstruction, symbols and corrected output; [analysis/CSV](../../experiments/p-asm-files/BATCH.md).

## Options and trade-offs

Renaming the fixture symbol preserves the license section and semantics with negligible effort. The [October20 CRC linkage control/CSV](../experiments/eval/git-crc-agent-20261020/analysis.md) initially repeats this collision in its diagnostic driver; renaming only that variable to fixture_license preserves the section, and the refused host control contributes zero KVM boots. Renaming or removing the section could change loader policy. No source-function, verifier rule or performance change is needed; this is a prototype namespace defect.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Compile a minimal fixture and inspect the first assembler error before blaming the verifier.

## Related lessons

[prototype module toolchain](prototype-module-toolchain.md), [assembly backend residue](assembly-backend-residue.md).


The earlier [October 5 preemption-binding setup](../history/data/lk-preempt-binding-20261005.tar.gz.md) retained the same section/global-name collision: host assembly reports `license changed binding to STB_GLOBAL` and `symbol 'license' is already defined`. The saved corrected fixture names its variable `lk_license` while retaining the `license` section and GPL contents. Its failed-attempt extract keeps this initial preparation failure separate from expected assembly-refusal controls and later stock fixture execution. This is the same assembler namespace problem, not a verifier rejection or a new product transformation.

The [October 11 inode retry prototype](../experiments/proto/archive/loops/inode-version-retry-steps/analysis.md)
repeated this fixture error with Clang 18.1.3 before either BPF object loaded.
`results/proto-inode-version-retry-steps-20261011/0-bpf-build.failed.log.gz`
retains the already-defined-symbol and changed-binding messages. Renaming
only the variable to `_license` allowed both objects to compile; the following
stock guest rejected the unbounded retry and admitted one phase. The native
guest had already completed and was not repeated. Its adjacent `attempts.csv`
keeps preparation failure separate from verifier rejection and native execution.

## BTF ID labels at LTO

The [October 11 GS store control](../archive/experiments/u-imports/percpu-stores-20261011.md)
repeated the global assembler namespace collision: `BTF_KFUNCS_START(store32_ids)`
and `store64_ids` collided with fault-store labels during LTO despite C static
objects. Prefixing the ID labels by their actual family fixed the build; exported
descriptor names stayed unchanged. Failed and corrected link logs remain in
`results/u-percpu-stores-20261011/diagnostics/`; no failed image is a KVM verdict.

## Field-pair fixture recurrence, October 11

The [field-pair control](../../experiments/proto/archive/typed-memory/entry-object-fields/analysis.md)
repeated the `license` symbol/section collision in
`results/proto-entry-object-fields-20261011-01/component-build.log.gz`.
The native module compiled, but BPF assembly stopped before either guest.
Renaming only the fixture globals to `component_license` and
`replacement_license` preserves the GPL sections. The second attempt admits
129 programs and executes the separate native/JIT comparison; its
`attempts.csv` retains the initial zero-execution preparation failure.
This is the existing namespace trap, with no verifier or product change.

The [October 12 record/byte forwarding control](../../experiments/v-verifier/RECORD-BYTE-FORWARDING-20261012.md)
repeats the `license` section/global collision before either guest. Renaming
only the variable to `control_license` preserves GPL metadata. The failed
`differential/bpf-object.log` remains in
`results/v-record-byte-forward-20261012/raw.tar.gz`; it is not an admission failure.

The [October 20 scalar-writer caller control/CSV](../experiments/p-asm-files/scalar-object-writers-20261020/analysis.md) repeats this assembler collision before KVM. Naming only the fixture global `fixture_license` preserves the GPL section; the failed preparation is retained with the withdrawn probe, and no admission claim uses it.

## Runtime storage-contract fixture recurrence, 2026-10-13

The [loaded-runtime contract diagnostic](../archive/experiments/rt-component-runtime/entry-set-runtime-analysis.md)
first declares its global symbol as `license` in the `license` section and
receives the same three Clang BPF symbol/binding errors. No guest runs for this
host fixture. The failed source and compile log remain under
`results/rt-entry-set-runtime-20261013-03/storage-contract-tests/`. Renaming the
symbol to `storage_contract_license` gives three passing contract checks under
`storage-contract-tests-02/`. Runtime/source objects and already completed KVM
execution are unchanged; this extends the existing symbol-name trap.

## Source write control, 2026-10-14

The [U source-write control/CSV](../archive/experiments/u-imports/source-cpu-write-authority-20261014/analysis.md) repeated the license-symbol collision before KVM. Renaming the variable to `words_license` preserves the section; the original compiler failure remains compressed in `results/u-open-obligations-20261014/initial-license/`. The final private scalar-store control matches 2,048 complete records against separate native Linux. This is the existing assembler namespace trap, not a verifier rejection.

The [typed-field observer/CSV](../../experiments/v-verifier/TYPED-FIELD-INPUTS-20261014.md)
repeats the `license` symbol/section collision before BPF code generation.
Renaming only the variable to `field_license` produces the object and permits
the read-only differential. `observer-codegen.log` and the corrected source
remain in `results/v-typed-global-inputs-20261014/checks.tar.gz`; the first
BPF guest preparation stops on the absent object and executes no program.


## Bound-entry timing control recurrence, 2026-10-15

The first [bound-entry control](../experiments/proto/archive/performance/bound-entry-cost/analysis.md) build again names its GPL data symbol `license` in the `license` section, and LLVM reports a duplicate symbol before any load. Rename the data symbol `bench_license` while preserving the section. `results/proto-bound-entry-cost-20261015-01/attempts/01-build/` retains that real failure; no verifier or execution credit is assigned to it.


The October15 [erased-input differential](../../experiments/v-verifier/ERASED-OBJECT-INPUTS-20261015.md) again required a unique global name, __v_erased_license, for the license section. This is fixture assembly naming, not a verifier or admission repair; final frozen source records the corrected spelling.

The [October19 owner-open host control](../../experiments/rt-live/owner-open-20261019-01-analysis.md)
repeats this fixture naming collision with `char license[]` in section license.
The actual failed compile is retained;`_license` permits the layout-only ELF
control. It creates no admission or kernel execution gain.

The [October20 live catalogue control](../experiments/rt-live/live-catalog-batches-20261020/analysis.md) repeats the `license` symbol/section collision before BPF assembly. Renaming only the fixture global to `_license` preserves GPL metadata. The failed build remains in `results/rt-live-catalog-batches-20261020-01/`; the later admitted wrong-prototype control is a separate attempt, rejected by the existing entry type check before publication.

The October24 [checked-compile controls](../experiments/p-asm-files/checked-compile-20261024/analysis.md) hit the same collision before a guest ran. Use `_license` for the C symbol and `license` for the section; retain the failed code-generation log under `results/p-checked-compile-20261024/scope-license-failure/`. The corrected fixture then reached the independently reported terminal-operation execution refusal.

The entry-object annotation control repeats the lowercase `license`/section collision; naming the fixture symbol `LICENSE` fixes it. The [RT workstream CSV](../archive/experiments/rt-linking/results.csv) records the failed fixture and corrected controls.
