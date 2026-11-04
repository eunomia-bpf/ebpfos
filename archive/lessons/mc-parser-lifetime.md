# MC expressions outlived their parser context

Compiler references into an LLVM parser context or parsed JSON object cannot outlive that owner, even when release builds appear to produce correct results.

## What happened

The same ownership mistake appeared in another LLVM API on 2026-10-05. The [M3 C++ migration port](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md#llvm-migration-emission-and-kvm) records a dangling JSON string for the manifest component ID after the parsed manifest was released. Owning the ID before releasing that object fixed the observed defect; host diagnostics are in `results/m3-cpp-port-20261005/migration-tests.log`. The associated four-vCPU migration fixture is recorded separately at `results/m3-cpp-migration-20261005/kvm/`; it kept original pipe methods native and supplied no composed BusyBox gain. The record does not isolate a runtime performance effect of the string-lifetime repair.

The 2026-10-06 [P PARSER-LIFETIME archive](../history/2026-10-10-p-planner-rounds.md#parser-lifetime-compiler-defect-and-correction) records ASan heap-use-after-free in `liftUserRead` at `MCExpr::getKind()`. The fix copies the call target while the parser observer is live. Eight accepted and twenty excluded forms, plus 400,000 native host comparisons, passed after repair. The report explicitly credits no new admission or matching-cohort KVM execution.

## Root cause

The retained MCSymbolRefExpr was owned by the destroyed parser context; the manifest string similarly belonged to the released JSON object. Both records identify the lifetime cause independently of output equivalence.

## Options and trade-offs

Keeping the context alive would retain more compiler memory and complicate ownership. Copying only needed symbol/addend information inside the live observer, or owning a manifest string before releasing JSON, costs small implementation effort and avoids dangling references. Guessing a symbol later is unsafe and can alter calls. The repair preserves instruction semantics and stock inputs, fits P2/P4, and makes no runtime speed claim.

## Decision and rule location

[Design Compilation](../../docs/design.md) requires a correct C++ MC lifter; the parser-lifetime archive records the implementation ownership convention rather than adding repository policy.

## Notice it early

Run lifetime diagnostics on symbol-bearing paths and parsed manifest IDs. Treat successful value comparisons as separate from compiler memory validity.

## Related lessons

[explicit relocations](explicit-relocations.md), [exact text assembly](exact-text-assembly.md), [debug type recovery](debug-type-recovery.md).

## Borrowed names in multi-module JSON, 2026-10-14

The [formatted binding report/CSVs](../../experiments/p-asm-files/formatted-bindings-20261014.md)
retains invalid UTF-8 in the initial inventory: JSON held `StringRef` names
from modules already destroyed. Owning the names before releasing each module
fixes the40-root inventory. Raw `results/p-formatted-bindings-20261014/` includes
`profiles.initial.json.gz`; corrected names/counters and one generic family
remain separate from Linux admission. No new parser or verification policy.

The [typed-input census/CSV](../../experiments/v-verifier/TYPED-FIELD-INPUTS-20261014.md)
repeats this JSON lifetime bug: function/record names borrowed from released
LLVM modules produce invalid UTF-8 in `probe-first.json`. Owning both names
with `.str()` repairs the static inventory. Initial/final probes are in
`results/v-typed-global-inputs-20261014/checks.tar.gz`; this query repair adds
no admissions.


The [October17 formatted-list name decoder](../../experiments/p-asm-files/native-formatted-lists-20261017/analysis.md) initially returns the original-name StringRef into a local reconstructed string. Only two of six expected aliases select;the retained zero.ll records that intermediate. Validate the reversible encoding with the temporary,then return the original-name slice from the stable input symbol. The final seven-profile family selects correctly,including forwarded fixed arguments and GP overflow. No bad-name result receives admission credit.
