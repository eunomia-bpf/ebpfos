# WK type readback

| Rule / screen | Functions newly admitted | Differential test |
| --- | --- | --- |
| Literal index-table arguments, containing WK `210138` | 0 across four callers; UUID/GUID now reject helper-call ABI, ACPI callers remain unchecked | Existing 8,192-pair differential passes; no new run |
| Native inputs after return lowering (`f24fac1f7`) | Pending a containing full run | Existing 8,192-pair differential passes |
| Largest type cluster: 340 memory-null bodies | No new rule; sampled core graphs have a real nested layout mismatch | Source diagnostics only |

Seven formals in four core bodies match canonical BTF; five fail against both old and refreshed L1 BTF. The first mismatch is `struct file`: source 168 bytes, both L1 descriptions 160. Matching physical pointer registers is insufficient; no layout/name-only relaxation or new pointer/write contract was added. This does not establish the cause for all 340 bodies.

Nofault still needs U's CPU/context binding; the PMU phase regression remains open. WK alone runs the image. Raw source queries, failed diagnostic traversal, exact tool source and selected WK rows: `results/v-type-readback-20261012/raw.tar.gz`; [key CSV](WK-TYPE-READBACK-20261012.csv). No KVM was launched this turn; execution verdicts come from WK's already-published full runs.
