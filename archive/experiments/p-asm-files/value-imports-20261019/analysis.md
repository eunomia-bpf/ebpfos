| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Infer full scalar value-word records and unused pointer formals; regenerate pure native projections on fresh builds | **Advanced 1, admitted 0, newly linked 0, lost 0** in matched 22 | Shared KVM 15→0→15→0; 75 byte checks, six native-equal BusyBox windows; 41 host family cases / 16,384 ABI pairs |

Raw: `results/p-value-imports-20261019/`. All [222 saved entry-refusal objects](saved-objects.csv) are scanned together: [64 missing imports](native-import-audit.csv), one new provider (`pte_mkwrite`), 63 explicit refusals. Source layout must cover the entire register with integer leaves; pointer-bearing, padded, Boolean or tagged records refuse. Pointer formals must have no executable use; ordinary BTF pointer checks remain.

Fresh native builds also [retain three supplied projections and regenerate tnum_const](native-import-audit.csv); a catalog name alone cannot retain its generated body. The old-runtime negative control loses the provider; fresh/reused-module tests pass. [Catalog](registry-parity.csv) 92→93 without loss; both original [native bodies stay unchanged](body-parity.csv). [Native machine code](native-instructions.csv) adds no wrapper call for the value-word entry.

[Matched outcomes](outcomes.csv): the affected caller's next stop is `Possibly NULL pointer passed to trusted arg1`. All 15 linked and six later-stop controls retain their prior status. Frozen historical linked-name union 3614→3614; this is not simultaneous whole-image residency. [Readback](live/readback.csv), [counts](counts.csv), [host suites](test-suites.csv), [identities](identities.csv). Individual refused-body differential and per-call cost remain unmeasured; PoCs2/4 remain unaccepted. Kernel7bd/verifier/context checks unchanged; no KOperation, new timing study or whole-image eBPF batch. Previous pushed raw archives [retired](old-archive-retired.csv); current raw stays compressed until analysis/CSV push.

After ceea8c923 analysis/CSV push, retired 7194 owned raw/build paths (363,442,176 allocated path bytes, not a net freed-space measurement); 14243 retained source/payload hashes and the 15-entry/75-byte-check readback pass. Both KVM arms remain in one checked compressed archive; two P roots remain below 3 GB. [Retirement](retirement.csv), [archive](retained-archive.csv), [readback](retirement-readback.csv).

The compressed raw archive was subsequently retired after analysis and extracts were pushed. The prior image, reusable native source/units and named payloads remain; its historical raw members are no longer available. [Retirement](../ignored-imports-20261019/old-archive-retired.csv).
The obsolete old-image LTO intermediate was also retired after push; the boot image and BTF used by the matched check remain. [Intermediate retirement](../ignored-imports-20261019/old-intermediate-pruned.csv).
After the ignored-argument rule pushed, the obsolete native source/unit/tool cache was retired;the original two proved bodies,prior boot image and BTF remain. [Cache retirement](../ignored-imports-20261019/retirement.csv).

Supplemental [retained part10](retained-10.csv) was omitted from the cleanup publication by its filename filter. All743 rows now match six live hashes and737 already-pushed retirement hashes ([readback](manifest-readback.csv));this is metadata replay,not new execution.
