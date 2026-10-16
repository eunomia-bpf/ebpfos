# rt.c through on-demand linking

**rt.c5/42 linked (+2), scheduler155/827;196 active together.** The new
originals are `task_woken_rt` and `push_rt_tasks`. Core74/331, fair15/87 and
deadline11/76 remain unchanged in this switch. [Every file](files.csv),
[all827 originals](functions.csv), [preparation failures](preparation-causes.csv).
No file is complete.

Raw: `results/sch-rt-20261016-01/`. The retained WK compiler checkpoint has
39 compiled rt.c originals. All36 compiled, unlinked bodies pass through
the existing per-file preparation with late NULL checks;8 emit candidates,
2 link and6 refuse loading. Two pointer-result ABIs, two root-domain variable
offsets, one list/container offset and one trusted argument remain explicit.
No source rewrite, verifier change, new native interface, kernel rebuild or
whole-image batch is used.

Separate native, positive and forced-failure four-vCPU/2GB KVM arms retain
all194 earlier bindings. Both compiled arms load/link196 and restore196,
with zero controller/cold-link errors and6 load failures. [Arms](arms.csv),
[entry-byte checks](entry-bytes.csv). Positive27 and forced22 complete
workload blocks match the native arm's2;2 positive blocks occur at the final
cohort. Forced failure has320 partial bytes without complete-block credit.
[Workload](workload.csv). Individual hits, source return/state differentials
and per-call timing remain unmeasured. Direct entry linking and the borrowed
image's historical2,048-subprogram setting are unchanged.

`artifacts/` retains the2 new ELF/owner-table/final-IR triples;
`current-functions.json.gz` is the196-entry RT handoff. `inputs.zip` retains
all36 typed replay inputs and8 emitted products for U/V/P/SC.
