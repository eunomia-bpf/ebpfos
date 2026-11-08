# Constant callback: candidate withheld

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Partially evaluate a literal callback whose complete source body returns a constant, after checking its native prototype | 0; candidate withheld, both scoped compiler arms still reject | Eighteen compiler controls and existing callback-value controls pass; no KVM |

The C++ candidate removes the remaining `cpupri_find_fitness` edge from
`find_lowest_rq` in both canonical and WK `052645` prepared IR. Its actual
callback, `rt_task_fits_capacity`, has native prototype 21514 and returns
constant true. A PHI also carries NULL: only the source's dominating non-NULL
branch permits the bound call. The public helper remains byte-identical,
with its unresolved indirect call; no missing native prototype is invented.

Paired extraction and WK's compilation recipe, using the same freshly built
assembly pass in both arms, still reject the caller's GS `INC32m`/`DEC32m`
storage bindings. Neither arm emits an object. Expected immediate compilation
gain is zero; no product edit ships. The initial indirect harness supplied
BTF without the control's callback and failed; its corrected callback replay
passes. The static suite also passes.

The [saved ranking](PRIORITY.md) gives this helper **0 CORE / 10 image roots**;
clock read (**1,491 / 14,389**) and APIC read (**1,485 / 14,368**) retain priority
and open effects. Completed WK `020934` remains **2,545 own-body / 2,398
closure-complete** of 20,965; its loss partition names no SC-owned regression.
No full batch, verifier load or native differential was launched.

[Key CSV](constant-callback-screen-20261011.csv). Raw
`results/sc-constant-callback-screen-20261011/`, compressed after publication
as `results/sc-constant-callback-screen-20261011.tar.gz`, retains frozen sources,
withheld patch, query outputs, paired compiler commands/logs, saved WK rows,
controls and initial failures. LLVM 18.1.3, libbpf v1.3; the recipe references
WK's `9aa2fda47` guest BTF in place. Canonical IR/BTF/images remain referenced
in place; only four selected bodies are extracted.
