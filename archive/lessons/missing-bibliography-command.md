# Citations remained undefined without a bibliography command

A bibliography database does not make citations render by itself. A paper build can reveal missing citation integration even when the reference entries exist.

## What happened

The July 10 [draft sync](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-10-paper-draft-sync-from-idea.md) initially produced undefined citations because main.tex lacked a bibliography command. Adding bibliographystyle and bibliography commands resolved them on the next compile. The retained artifact path was `.build/paper/main.pdf`; the report records successful paper build/check, not a kernel experiment. It also states that the minimal repository references still needed formal verification.

## Root cause

The LaTeX entry point omitted the commands consuming the bibliography. The report directly attributes the undefined citations to that omission; rendering success did not establish source accuracy.

## Options and trade-offs

Restoring the normal bibliography commands costs little and preserves references. Manually replacing citations with text avoids the warning but loses automatic reference linkage and increases maintenance. A separate primary-source verification step answers citation accuracy; it is not supplied by a clean rendering log. These document changes have no Linux, stock-verifier or runtime performance effect and add no product gate.

## Decision and rule location

The draft’s bibliography integration was repaired; source verification remained a distinct task. [AGENTS.md Rule hygiene](../../AGENTS.md) keeps history separate from current rules, and [design What is proven](../../docs/design.md) owns evidence limits.

## Notice it early

Inspect undefined citation/reference output after a full document build. Check both reference integration and the cited source content before treating a rendered PDF as a verified claim.
