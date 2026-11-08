# Generated cut-import kfunc set (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`cut_register.c` reads the cut splitter's `bindings.tsv` and the guest
image's BTF. It emits one standard `BTF_KFUNCS` set for unique BTF `FUNC`
names with no arguments and a scalar result of at most eight bytes. The
set is filtered to sleepable syscall component programs. Each entry uses
the native function's BTF prototype; there are no manually named imports
in the generator. The output report keeps all candidates and explains
those deferred for a missing or ambiguous BTF name, an effect contract,
or registration capacity. The kernel retains the existing generated
`fget`/`fput` acquire/release pair.

The pinned cut manifest has 1,352 distinct native candidates. On the
matching `f696333e3` image BTF, 18 meet this first contract. The current
kernel branch has room for 17 of them in this experiment: its 18-entry
trial loaded only 127/855 cut objects, including failures on formerly
permitted kfuncs; the bounded 17-entry image preserved the focused
controls. The kernel's standard per-hook set limit remains 256. The
generator's `max_entries` argument bounds the one generated set without
changing that limit. The omitted current-branch entry is recorded as
`deferred_capacity` in the raw report.

| Four-vCPU KVM load, same 855 cut BPF objects | Compiled | Stock verifier | Composed |
| --- | ---: | ---: | ---: |
| Original pinned `f696333e3` image | 855 | 140 | Not rerun |
| Same-source current-branch control, no new set | 855 | 138 | Not rerun |
| Committed current-branch 17-entry set | 855 | 140 | Not rerun |
| Current-branch 18-entry capacity trial | 855 | 127 | Not rerun |
| Pinned `f696333e3` source plus 18-entry set | 855 | 142 | Not rerun |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-cut-register-20261004/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#cut-kfunc-registration).
