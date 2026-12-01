# Generated argument accessors exhausted the stock registration table

Generating a native argument accessor for each routable function and slot made the kernel registration set grow with the cohort. Trimming unused accessors was insufficient because the stock per-hook table also contained other registered sets.

## What happened

The [deeper BusyBox boundary/CSVs](../../experiments/p-asm-files/native-next-layer-bulk-20261014.md)
registers5,526 ordinary syscall kfunc IDs in one KVM image with return0;
all5,526 original BTF graphs remain identical. No hook table, checker or budget
limit changes. An extra guest-script check for an initcall-debug line returned1
because debug logging was not enabled; the complete guest's actual registry
log still reports5526/0. Retain both observations and remove that unnecessary
postcondition. Raw: `results/p-native-next-layer-bulk-20261014/`; no program load,
entry differential, caller admission or capacity claim about another hook.

On 2026-10-04 [07efa1d9](https://github.com/eunomia-bpf/ebpfos/commit/07efa1d9) records `R_ARG_KFUNC_INIT rc=-7 count=213`; restricting generation to 110 built candidates reduced the argument IDs to 166. Later [b2adc465](https://github.com/eunomia-bpf/ebpfos/commit/b2adc465) pruned unused accessors for 141 candidates, 217→209 total generated entries. This still exceeded the remaining capacity under the stock 256-entry per-hook limit after other sets; typed accessor calls were denied and only eight pointer-free providers enabled. Equal BusyBox output did not make that incomplete 141-object trial pass. [345e86ac](https://github.com/eunomia-bpf/ebpfos/commit/345e86ac) shared accessors only by matching BTF pointer type and argument slot: a 129-candidate route went from 166→87 argument accessors and 195→116 total registrations. The final KVM run enabled 25 providers, with no compiled/admitted/composed count gain. Evidence: [complete capacity and sharing record](../history/runtime-before-end-state/composed-canonical.md), `results/r-uv-composed-20261004/diagnostic141/`, and `results/r-shared-route-20261004/{diagnostic129,final25-selected}/`.

## Root cause

Per-function native adapters turned cohort size into registration consumption. Counting only one generated set ignored capacity already used by other sets at the same hook. This was an interface-resource failure, not evidence that the checker needed weaker analyses.

## Options and trade-offs

Pruning unused accessors has low effort but cannot remove all linear growth. Sharing exact type/slot-compatible accessors reduced registration work while preserving the tested argument type; it added dispatch logic and did not establish a speed improvement. Splitting a diagnostic selection gives feedback but cannot be reported as full composition. Raising the stock limit to accommodate this project violates the current safety invariant. Today's complete compiled calls avoid those native marshalling accessors; they still require actual stock admission and faithful source contracts.

## Decision and rule location

The historical route shared typed accessors and kept failed complete selections visible. That native interface was retired in the [removal record](../history/2026-10-06-transitional-removal.md). [Design component calls](../../docs/design.md) owns compiled typed exports; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics and budgets. The native registration mechanism is **retired**; full compiled composition remains **open**, inferred from today's plan.

## Notice it early

Count every registered set at the actual hook before building a large generated cohort. Preserve registration errors separately from verifier failures. Exercise the full candidate set and report its unsuccessful selection even if a smaller admitted subset produces matching output.

## Instruction-descriptor registration recurrence, 2026-10-11

The first narrow-exchange image compiled both descriptors but its family load
reported `kfunc btf_id 28094 is not registered as a KOperation` before checking
any instruction. A level-8 `initcall_debug` KVM boot records
`locked_xchg_init` returning `-7` (`E2BIG`); existing `locked_bits_init` also
returns `-7`. This establishes a per-hook registration-capacity failure,
without identifying which count check returned it. These are single-instruction
descriptors, not the retired native function adapters above.

The new pair now registers once in the common hook, with an ID-scoped filter
allowing exactly the original syscall and non-sleeping component raw-entry
contexts. Unrelated IDs pass through the filter; no table or verifier limit
changes. The final family admits and executes 1,024 matching native/eBPF cases;
short buffers and unmarked raw entries reject. The existing locked-bit
registration failure remains U's separate issue. [Analysis and CSVs](../../experiments/p-asm-files/narrow-exchange-contract-20261011.md)
cite `results/p-narrow-exchange-contract-20261011/`: the failed family,
`registration-debug-level8.log`, rebuilt image and final family triplets.

## Original-area CPU recurrence, 2026-10-11

Registering old symbol and new section-root descriptor ABIs together made
`arithmetic_register` return `-7` (`E2BIG`) in a real initcall-debug KVM boot.
All 60 required arithmetic/logical positives failed before instruction checks;
this was registration failure, not a need to loosen verification. Only the
image inventory's ABI now registers, preserving the old table count and limit.
The repaired/final matrices pass 77 cases; five instruction families match
5,120 separate-native records. [Stage ledger and raw analysis](../archive/experiments/u-imports/percpu-area-effects-20261011.md)
retain `results/u-percpu-area-effects-20261011/{first,registration,repaired-registration,final}/`.
Duplicating compatible descriptor generations is inexpensive in source but
consumes the finite table; selecting the metadata ABI avoids that cost while
requiring compiler and inventory migration together.

## Locked narrow effects recurrence, 2026-10-11

[P's locked-XOR analysis/controls](../../experiments/p-asm-files/locked-xor-20261011.md)
repair the previously recorded `locked_bits_init=-7` by registering each
AND/OR/XOR descriptor once in the common hook, with an ID-scoped filter that
retains the previous syscall/marked non-sleeping component contexts. All 27
KVM controls pass, including old AND/OR, new XOR and an unmarked-entry refusal;
the capacity is unchanged. Raw `results/p-locked-xor-20261011/` retains the
built two-file kernel patch and matrix serial/verifier output. Duplicate
registration consumes capacity even when each individual instruction contract
is sound; selecting one hook avoids that cost without widening permissions.

The [four-body recovery control and CSVs](../archive/experiments/u-imports/registration-losses-20261011.md)
replays WK `081925Z`'s four U admission losses on that repaired registration.
All four independently checked original globals admit, using the frozen WK
compiler and freshly resolved descriptor IDs; the existing exact-width family
also matches 1,024 separate-native records on the current image. The old WK
stops are pre-body registration errors, not destination/type failures.
Unchanged limits and ID-scoped context permissions remain. This focused result
awaits WK's next containing full run; it cannot supply a whole-image delta.

## GS exchange-add recurrence, 2026-10-11

The initial XADD image returned `xadd_register=-7` (E2BIG): duplicate syscall/raw registrations prevented both new descriptors from being found. Registering the active inventory ABI once in the common hook, with an ID-scoped filter retaining syscall/marked non-sleeping raw contexts, passes all 80 load controls including unmarked raw rejection. No capacity or permissions increase. [Analysis and CSVs](../archive/experiments/u-imports/percpu-xadd-20261011.md) retain the compressed failed and repaired logs under `results/u-percpu-xadd-20261011/`.

## Open-boundary bulk registration, 2026-10-14

The maintainer's later [open BusyBox boundary](../history/2026-10-28-native-set.md#open-boundary-for-busybox-operator-decision-2026-10-14)
authorizes a generic allocation-sized ordinary kfunc registry. This supersedes
the historical fixed-table decision above for ordinary registrations; it does
not change verifier budgets, per-program kfunc descriptors, KOperation bounds,
filters or prototype checking. The [P handoff/CSV](../../experiments/p-asm-files/busybox-open-20261014.md)
registers 1,524 distinct original FUNC IDs in one owned KVM boot; the exact
allocation function's host controls handle 36,864 IDs and retain overflow,
allocation-failure atomicity and restricted cases. The old path returns
`E2BIG` for 4,096 IDs. Raw: `results/p-native-boundary-capacity-20261014/`.

The first link also exposes this pinned toolchain's removed `KF_TRUSTED_ARGS`
flag: it survives as an unresolved name in `.BTF_ids` assembly. Trust checks
are now the default for the relevant pointer argument classes; use current
flags and retain every source annotation, rather than inventing a replacement
flag or relaxing the verifier. The failed link and corrected boot remain.
Clang 18's sanitizer runtime archives are absent here; the actual-allocation
host harness uses installed GCC ASan/UBSan. These are preparation facts, not
native entry differentials or caller admission gains.

The October17 RT [single-body replay](../../experiments/rt-live/null-placement-analysis.md) exposes a cold transport mismatch rather than registry exhaustion:one emitted name generates capacity1,but the inherited requested batch128 makes the controller return2 before execution. The runner now clamps that requested upper bound to generated capacity and reads controller failure before an absent summary can mask it. Both diagnostic boots remain separate from the passing source repair. No protocol capacity or verifier budget is raised and no ordinary-call operation is added.

The [October26 C interface/CSVs](../experiments/compiler/p-verifier-scope-20261026/registration/analysis.md) repeat the obsolete KF_TRUSTED_ARGS failure; trusted object arguments remain the current default. A module permits one registration set per hook, unlike vmlinux's combined sets. Its filter receives relocated IDs, while the compiled ID table contains relative module IDs. Copying vmlinux's membership test silently allowed the negative observer. The dedicated field module applies its context filter to its whole hook, and fixture getters use a separate common hook. The final normal-observer and walked-owner controls reject, and all 284 field interfaces register and unload in KVM. No verifier limit or rule changes.


## Module hook and split-BTF filter recurrence, October 29

The VERIFY2 native-call fixture initially registered two sets on its module's
syscall hook. Module initialization returned `EINVAL` before any program load.
Combine those IDs into one set per module and hook. A module's filter compares
against relocated split-BTF IDs: resolve its retained local ID with
`btf_module_type_id()` during module initialization. Comparing the unrelocated
ID can silently let the filtered function through. The retained negative
control calls that registered function from an otherwise eligible source
component and still requires the kernel permission rejection. Raw setup
failures and final controls stay in `results/verify2-native-calls/`.
