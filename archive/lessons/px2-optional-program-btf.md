# Optional program-BTF fallback changed the verification experiment

A loader can recover from optional program-BTF failure and still load an ordinary program, but that success does not establish admission under the missing typed global-function contracts.

## What happened

On 2026-10-10 the prototype workstream recorded the following evidence. This lessons workstream did not rerun it.

Typed-memory wrappers printed BTF `EINVAL`, then loaded without program BTF.
Trusted/untrusted-labelled reads consequently used caller-context checks;
the writer lacked usable function ownership and rejected. Evidence:
`results/proto-typed-memory-gap-sysfs-20261010/` all six ELF cases.
Trade-off: libbpf's optional-BTF fallback can preserve ordinary execution, but
such a success does not test BTF-global argument contracts or field ownership.
The prototype report records that scope instead of counting new root admissions.

U's 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) retained a concrete cause of a repeated fallback: the generated global lacked a named BTF parameter. The [parameter lesson](unnamed-btf-function-parameters.md) records its repair. Corrected `results/u-typed-memory-20261010.tar.gz` controls require usable BTF rather than crediting the fallback load. This diagnostic requirement catches the observed change of verification mode; it is not a product identity gate.

The memory-model review re-read those corrected archived logs: they explicitly
say `Validating device_is_bound() func#1...` and `Validating task_prio() func#1...`,
with distinct trusted/untrusted argument states. Those global read contracts
are tested; PX2's later optional-BTF fallback remains a separate, static-context
result. The [options and decisive control](../history/idioms/memory-model.md) and its
adjacent CSV preserve that distinction; no new KVM run or extension is claimed.

The earlier October 4 linker census met the same evidence distinction with cached R objects that omitted entry BTF, rather than losing it through fallback. [7b4086ed](https://github.com/eunomia-bpf/ebpfos/commit/7b4086ed) and its [whole census record](https://github.com/eunomia-bpf/ebpfos/blob/7b4086ed/experiments/lk-component-linker/STATUS.md#incremental-cohort-census-and-sixth-composed-source) report that some objects stock-loaded and were then refused by LK's member inspection. A diagnostic `load-only` mode reported `LK_OBJECT_ADMITTED`, closed the object, and performed no member inspection, sealing, publication or execution. Live components kept their member BTF checks. The paired thirteen-source probes reported 3/13 individual admissions versus 1/13 in complete linked objects, with no rejected members dropped and no source workload or call timing in those probes. Raw: `results/lk-cohort-fixed-20261004/`; the separate six-member composed package in that directory was a different experiment.

The [October 4 indirect-fixture archive](https://github.com/eunomia-bpf/ebpfos/blob/80b2c8ee8cb3e4e5a0d2255d58bd736aa3055b33/docs/history/data/i-indirect-20261004.tar.gz.md) and [import-ABI archive](https://github.com/eunomia-bpf/ebpfos/blob/6360984a08ba223e40c3868da917d2aa11b7eb9a/docs/history/data/i-import-abi-20261004.tar.gz.md) retain an earlier execution recurrence of this problem. Initial failed fixture loads remain failed; later controls can load and execute after libbpf reports invalid optional BTF and discards it. The import control explicitly records BTF fd `-22`, while corrected compiler-emitted and diagnostic-corrected fixtures record fd `3`. Their callback values, single counted native TSC call and null/foreign/static-key miss checks are bounded fixture observations; they do not establish that the discarded function contracts were checked. [Exact BTF diagnostics](../history/data/i-import-abi-20261004.tar.gz.diagnostics-001.csv), [separate fixture cases](../history/data/i-indirect-20261004.tar.gz.cases.csv). Raw: `results/i-import-abi-20261004/fixture/{control-btf-kvm,linked-kvm}/` and `results/i-indirect-20261004/`.

The preserved test-run fixture is Linux `7.1.8-00253-ge2aef8187f19-dirty #85`, GCC 13.3.0 / GNU ld 2.42; the full metadata-load census uses Linux 7.1.8 #3, Clang/LLD 18.1.3. These identities cannot be exchanged to claim composed BusyBox progress. The [Step 19 report](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-19-emit-valid-abi-parameter-descriptions-and-actual-function-visibility), committed on October 5, separates actual compiler emission/fixture evidence from full-cohort diagnostic metadata editing. The latter is an experiment, not today's product compiler or an approved object-rewriting route.

## Root cause

libbpf’s optional BTF fallback changed the verification mode. The recorded writer lacked usable ownership metadata and rejected; the successful reader cases used caller-context checks.

Inference from the [cached-object record](https://github.com/eunomia-bpf/ebpfos/blob/7b4086ed/experiments/lk-component-linker/STATUS.md#incremental-cohort-census-and-sixth-composed-source): a stock object load and a typed component/member admission answer different questions. A later inspection refusal cannot erase an already observed stock load, while a metadata-poor load cannot establish the absent member contracts. The report does not identify these cached loads as new optional-BTF failures.

## Options and trade-offs

Keeping fallback supports ordinary programs with less metadata, but changes the question being tested. Requiring usable program BTF for a typed-contract experiment adds diagnostic effort and avoids attributing caller-context admission to global contracts. It supplies no new authority and does not justify weakening stock semantics. Performance comparisons must use the actual load mode.

Requiring component metadata for every baseline would conflate a loader diagnostic with stock rejection. Counting ordinary loads as typed members would overstate what was checked. The [chosen load-only control](https://github.com/eunomia-bpf/ebpfos/blob/7b4086ed/experiments/lk-component-linker/STATUS.md#incremental-cohort-census-and-sixth-composed-source) retained the ordinary verdict while preserving component checks on live paths. This costs reporting and loader effort; it changes neither Linux bodies nor stock checking and supplies no runtime speed result. Today's [typed exports and admitted compiled bindings](../../docs/design.md) still require their actual contracts; diagnostic load-only results cannot replace them.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest verifier identity and failures; [design Safety](../../docs/design.md) owns typed memory safety. The diagnostic report must retain the BTF failure and actual verification mode.

LK separated `LK_OBJECT_ADMITTED` from component `LK_ADMITTED` in the [October 4 repair](https://github.com/eunomia-bpf/ebpfos/commit/7b4086ed). [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest attribution, and [Design Loading and linking](../../docs/design.md) owns actual admitted entries and members. No historical baseline success is promoted to current execution.

Preserving both the failed-BTF execution and accepted-BTF controls retains the actual stock outcomes without falsely treating them as one proof mode. Names, visibility and final type graphs must describe the real generated ABI; fabricating stronger pointer contracts would change the question rather than repair emission. Those fixes cost compiler/debug-metadata work and establish no runtime-speed comparison or complete current closure. Native imports and arena coexistence in these fixtures are retired; [Design Compilation and Verification](../../docs/design.md) owns genuine emitted typed interfaces. [Recovered scope](../history/data/i-import-abi-20261004.tar.gz.md).

## Notice it early

The [October 11 GS store control](../archive/experiments/u-imports/percpu-stores-20261011.md)
replaced only its diagnostic caller with a call-frame/stack carrier to avoid
the separate map lease. LLVM `deleteBody()` cleared its debug subprogram;
libbpf then skipped function BTF and authority preparation rejected `EINVAL`.
Restoring the original subprogram produced independent global verification;
no static or optional-BTF fallback was counted. Both the failed
`retry-context-fixed/` and final `final-fields/` logs remain compressed under
`results/u-percpu-stores-20261011/`.

Read libbpf’s BTF diagnostics and global-function records before counting the final load as a typed-contract result.

Follow an object through stock load, metadata inspection, component admission and any publication separately. Check cached entry/member BTF and retain the stock verdict even if a later inspection fails. The [paired census](https://github.com/eunomia-bpf/ebpfos/blob/7b4086ed/experiments/lk-component-linker/STATUS.md#incremental-cohort-census-and-sixth-composed-source) also distinguishes complete objects from unknown transient loads during rollback.

## Related lessons

[global verification attribution](global-verification-attribution.md), [debug type recovery](debug-type-recovery.md), [typed memory model](typed-memory-model.md).

The [October 16 per-CPU boundary PoC](../experiments/p-asm-files/cpu-instances-20261016/analysis.md) repeats optional-BTF fallback: its initial generated entry omitted a retained context parameter and loaded with BTF `EINVAL`. The final generator retains the context name, removes unnecessary unwind metadata and requires a valid BTF fd before execution. The final 1,536-call result uses accepted local BTF; the earlier fallback is excluded from that credit. Both receipts remain in `results/p-cpu-instances-20261016/`; no original scheduler activation or stock-limit equivalence follows.
