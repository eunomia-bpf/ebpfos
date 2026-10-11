# Emitted direct-call dependencies

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Add external direct-call relocations from emitted BPF objects to source dependencies before linking; retain all source bindings and open calls | 0 claimed; WK pending. Saved `acpi_ut_get_expected_return_types` now includes the real `strlen` body (two recorded members → three). | Object bytes unchanged; eight artifact controls and 67 related WK host controls pass. No KVM/native execution. |

WK's completed `145603` ranking assigns the unresolved compiled `strlen`
binding one caller. Its next run's saved `175901` object calls `strcat,strlen`,
while the source table lists only `strcat`. The C++ scanner retains emitted
calls; Python only joins tables and manages existing cache/archive transport.
No indirect target is inferred from a prototype, and missing definitions stay
unavailable. Older frozen compilers keep their original interface. APIC
read/write still lead SC's ranking (12,617/12,616 overlapping compiled
closures); their unassociated updates remain open. No SC admission regression
is reported in the last completed WK run.

Evidence: [CSV](COMPILED-CALL-EDGES-20261011.csv), raw
`results/sc-compiled-call-edges-20261011.tar.gz` (`selected.json`, selected
object/unit, source snapshots, compiler controls and diagnostic logs).
LLVM/clang 18.1.3; only the saved caller object was scanned, no whole-image
round was launched. Failed initial control and LLVM diagnostic are retained;
the corrected library-simplifier probe leaves this dynamic source call unchanged.
