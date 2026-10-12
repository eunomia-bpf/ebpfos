# WK type readback

| Rule / screen | Functions newly admitted | Differential test |
| --- | --- | --- |
| Literal index-table arguments, containing WK `210138` | 0 across four callers; UUID/GUID now reject helper-call ABI, ACPI callers remain unchecked | Existing 8,192-pair differential passes; no new run |
| Native inputs after return lowering (`f24fac1f7`) | Pending a containing full run | Existing 8,192-pair differential passes |
| Largest type cluster: 340 memory-null bodies | No new rule; sampled core graphs have a real nested layout mismatch | Source diagnostics only |

Seven formals in four core bodies match canonical BTF; five fail against both old and refreshed L1 BTF. The first mismatch is `struct file`: source 168 bytes, both L1 descriptions 160. Matching physical pointer registers is insufficient; no layout/name-only relaxation or new pointer/write contract was added. This does not establish the cause for all 340 bodies.

The later [nofault checkpoint](NOFAULT-HUB-20261011.md) reaches the unsized destination ABI after U's storage repair; source/destination ranges and the PMU phase remain open. WK alone runs the image. Raw source queries, failed diagnostic traversal, exact tool source and selected WK rows: `results/v-type-readback-20261012/raw.tar.gz`; [key CSV](WK-TYPE-READBACK-20261012.csv). No KVM was launched this turn; execution verdicts come from WK's already-published full runs.

| Follow-up screen against WK `235356` | Functions newly admitted | Differential test |
| --- | --- | --- |
| Opaque scalar views: 113 affected bodies, eight views, zero complete scalar writers | No rule shipped | Not run |
| Native readers: 570 affected bodies; three whole-function reader formals, zero missing-symbol additions | No rule shipped | Not run |
| Readers in writing bodies: 59 nominal argument matches | Withheld; argument `readonly` does not close loaded integer-address writes or called effects | Not run |

These are host source queries using the refreshed `2038aa1b6991` image's BTF, not a preparation or load round. `nvl_latency_data` needs an enclosing hybrid-PMU proof; its indexed constant table is unrelated. `buffer_pipe_buf_get` reconstructs `buffer_ref *` from an integer field and writes through it despite its outer formal's `readonly`. No guard, extent, pointer contract or per-CPU lowering changed. Raw queries, selected WK rows and retained tools: `results/v-type-readback-20261012/reader-screen-20261012.tar.gz`; data is appended to the existing CSV. An initial query launch preceded tool-build completion; the successful retry supplies the results.

| Rule / screen | Functions newly admitted | Differential test |
| --- | --- | --- |
| Opaque native-reader follow-up: 113 unsized-prototype bodies, 22 local record views, one compatible reader | No rule shipped; `task_storage_ptr` returns an interior pointer, leaving its result contract unresolved | Not run |

The query checks only the affected source bodies. `task_storage_ptr` returns `&task->bpf_storage`; an input description alone does not verify that export. Raw query and corrected stdin-based IR dump: `results/v-type-readback-20261012/opaque-readers-20261012.tar.gz`; the existing CSV retains all 22 views. No preparation, loads or guest run.

| Completed 115821 and native-set queue | Functions newly admitted | Differential test |
| --- | --- | --- |
| Unsized arguments: 126 stops, 124 own bodies unchecked / two rejected | No new rule; six user-address descriptions already pushed | Existing 2,048-pair differential, zero differences |
| Opaque callbacks with pointer storage: five scoped bodies | Withheld; scalar-writer recovery cannot discharge typed stores, reloads or construction | Not run |

The CSV retains every unsized verdict and all 26 admission losses (24 rejected / two unchecked), plus pointer-access counts from the five saved units. Regression repairs remain WK-pending. The sole active full wave predates them and native lowering; its queued native-set successor has no admission table yet. No new preparation, load, KOperation or results directory.
