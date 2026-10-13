# Optional instruction buffers

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Carry decoded scalar-read spans as checked buffer requirements, preserving source NULL branches and const qualifiers | `__add_preferred_console`: one scoped own-body recovery; containing WK pending | 2,048 separate-native KVM pairs, zero differences |

The original console body and real `strcmp` body retain identical instructions.
Its name/devname contracts require16/32 bytes when non-NULL; every caller still
receives the existing memory checks. Literal dead arms supplied the earlier
24/40-byte overestimate. No LLVM nonnull assumption, new KOperation, kernel,
per-CPU or budget change. All27 reader controls and15/29 writer cases pass.

**Closure still stops:** real `strcmp` rejects an infinite loop at instruction341.
The complete load returns `-EINVAL` after6,539 processed instructions; the
console body's named success is retained. Originals were never executed.
**VMA still stops:** callbacks151/152 reload scalar parent/child values and
reject at instruction12 before rotate.

The existing scalar-instruction family covers512 NULL,512 first-word and
1,024 second-word inputs, with145 distinct results. L1 `533673dfcfd0` and
separate native Linux `b068d04e3e74` match. Final original and differential ELFs
are byte-identical to their measured objects. A seven-byte caller rejects.

[39-row CSV](OPTIONAL-INSTRUCTION-BUFFERS-20261013.csv) cites compressed raw
`results/v-console-regression-20261013/`: baseline/early-ordering refusals,
undersized-entry diagnostic, prepared-body receipt, caller controls,
differential serials, exact selected source units and compiler artifacts.
WK owns whole-image acceptance. The newly completed `184705Z` predates this
rule and reports ten new V-routed losses, seven in bitmap callers; these are next.
