# Source retention globals are not ordinary extracted-unit data

A source module's `llvm.used` and `llvm.compiler.used` lists have LLVM retention semantics and special linkage. Extracting them as ordinary component data can invalidate IR; their references also do not establish Linux runtime registration or callback ownership. [Recovered unit analysis](../history/data/lk-cpp-units-20261005.tar.gz.md).

## What happened

On 2026-10-05 the LK C++ unit-assembly fixture marked its context entry `__attribute__((used))`. The retained baseline reports `invalid linkage for intrinsic global variable`, naming `ptr @llvm.compiler.used`. Its [host extract](../history/data/lk-cpp-units-20261005.tar.gz.host-observations.csv) keeps that failed baseline separately from the completed assembly assessment; there is no stock load or guest execution in this archive. Raw: `results/lk-cpp-units-20261005/used-baseline-failure.txt` and `controls.log`, subsequently archived as `results/lk-cpp-units-20261005.tar.gz`.

The [04:27 UTC repair](https://github.com/eunomia-bpf/ebpfos/commit/252916c6d7574b212c184452a7da96241614d1a3) removes both retention globals before per-function unit merging, as whole-module extraction already did. It selects explicit source members and their compiler entries, retains entry records only for definitions, then validates and links ordinary LLVM modules. The [whole 184-line fixture](https://github.com/eunomia-bpf/ebpfos/blob/252916c6d7574b212c184452a7da96241614d1a3/tools/componentizer/component_link/test-units.py) retains the `used` context-entry control and checks its section and entry records after assembly. Its constructed hexadecimal addresses are host identity inputs, not measured native kernel addresses. Completed host results and emitted symbols establish assembly within that fixture, with no admission or runtime cost claim. [Address extract](../history/data/lk-cpp-units-20261005.tar.gz.synthetic-addresses.csv), [emitted symbols](../history/data/lk-cpp-units-20261005.tar.gz.elf-symbols.csv).

## Root cause

The validation diagnostic establishes that a special LLVM retention global had invalid linkage; it alone does not identify every earlier transformation that changed it. The inspected repair explicitly excludes those globals from the ordinary unit-data loop that changes linkage for linking. Inference: treating module retention machinery as ordinary extracted data crossed that compiler boundary. This is separate from the [ownership-analysis mistake](compiler-retention-versus-runtime-registration.md), where retention references were counted as runtime registration.

## Options and trade-offs

Keeping retention lists unchanged requires mapping their actual references and preserving their special LLVM representation across extraction and linking, with additional compiler work. Removing them after selecting an explicit, complete source cohort is a small representation repair: the selected executable definitions and entries remain. Removing them before source closure analysis, or dropping Linux registration/state tables by analogy, could lose executable behavior. Reinterpreting retention as runtime registration is simpler bookkeeping but invents an object owner and callback binding. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/252916c6d7574b212c184452a7da96241614d1a3), [separate registration lesson](compiler-retention-versus-runtime-registration.md).

These alternatives concern valid IR and Linux source retention, with no change to stock-verifier semantics. The archive measures neither performance nor admission; reducing retained metadata cannot be credited as either. Today's [Design Compilation](../../docs/design.md) requires complete source closure and actual typed exports. Historical native/context adapters are retired; this distinction still applies to C++ extraction and ordinary LLVM linking.

## Decision and rule location

The [C++ extraction/linking code](../../tools/componentizer/component_link/link.cpp) excludes source retention globals after selecting members and entries. [Design Compilation](../../docs/design.md) owns source closure, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest compiler/verifier evidence. The fixture's invalid-linkage problem is repaired; complete compiled Linux closure, stock admission and eBPF BusyBox boot remain open. No new runtime registration rule follows.

## Notice it early

Include a real Clang `used` entry when validating extracted units, then inspect both retention-global linkage and the actual surviving body, section and entry records. Validate before and after ordinary linking; keep an LLVM module error distinct from source loss and stock rejection. The [historical fixture](https://github.com/eunomia-bpf/ebpfos/blob/252916c6d7574b212c184452a7da96241614d1a3/tools/componentizer/component_link/test-units.py) and [failed baseline](../history/data/lk-cpp-units-20261005.tar.gz.host-observations.csv) expose this boundary without a new guest run.

The [October 14 V metadata repair/CSV](../../experiments/v-verifier/LOADER-METADATA-20261014.md) finds another out-of-band consumer: initializer witnesses retire `license` globals with no LLVM uses, removing GPL metadata from 68/70 scoped objects. The BPF loader still needs those bytes. `initializerWitnessEligible` now excludes license sections; ordinary unused data still retires. The prior header fails the new control, all 200 checks pass after repair, and all 70 executable section sets stay identical. Three representative KVM guests retain the initial GPL rejection and 4,096 fresh separate-native matches. The 280 original-body loads still admit 0; their typed-input/body stops remain. Raw: `results/v-native-current-callers-20261014/`. Retiring a regenerated measurement entry also requires dropping dead constant users before deleting its storage; the initial host preparation failure is retained there.

## Load-driver recurrence, 2026-10-11

The [GS logical control/CSVs](../archive/experiments/u-imports/percpu-logical-20261011.md)
retain the same `llvm.compiler.used` failure for canonical `hrtimer_run_queues`.
The driver made nonconstant source globals external and cleared their native
sections, including LLVM's appending retention list. It now preserves appending
linkage and its section, so the module validates and emits. The complete KVM
load then stops at unresolved `_raw_spin_lock_irqsave` before verification;
this repair is not an admission. Raw:
`results/u-percpu-logical-20261011/diagnostics-prerepair/6373-driver.log.gz`.

The [WK partial preparation readback/CSV](../history/wk-runs/wk-20261011T081925Z-preparation-checkpoint.md)
joins all 1,309 previous retained-global stops by original source name.
Four hundred now produce load ELFs with successful codegen; two reach later
nonnull/typed-storage failures and 907 remain pending. No completed artifact
repeats the old diagnostic. This is compiler preparation feedback from the
running descriptor batch, with zero new compiler/KVM calls; it supplies no
admission or closure gain. Raw: `results/wk-20261011T081925Z/preparation-checkpoint/`.
