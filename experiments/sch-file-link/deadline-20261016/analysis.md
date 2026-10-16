# deadline.c through on-demand linking

**deadline.c15/76 linked (+4), scheduler159/827;200 active together.** New
originals: `task_woken_dl`, `dl_scaled_delta_exec`, `push_dl_tasks` and
`dl_server_stop`. Core74/331, fair15/87 and rt5/42 remain unchanged in this
switch. [Every file](files.csv), [all827 originals](functions.csv),
[preparation failures](preparation-causes.csv). No file is complete.

Raw: `results/sch-deadline-20261016-01/`. The retained WK checkpoint has73
compiled deadline.c originals. All62 compiled, unlinked bodies go through
the same existing preparation with late NULL checks;14 emit candidates,
4 link and10 refuse loading. Exact ABI, pointer/store, extent and lifetime
refusals remain in the extract. No native replacement body, verifier change,
kernel rebuild or whole-image batch is added.

Three owned four-vCPU/2GB KVM guests run native Linux separately, positive
activation and forced workload failure. Both compiled arms retain196 earlier
bindings, link200 and restore200, with zero controller/cold-link errors and
10 load failures. [Arms](arms.csv), [entry-byte checks](entry-bytes.csv).
Positive27 and forced23 complete workload blocks match the native arm's2;
2 positive blocks occur at the final cohort. Forced failure has404 partial
bytes without complete-block credit. [Workload](workload.csv).
Individual source hits, return/state differentials and per-call timing remain
unmeasured. Calls retain the existing direct entry JMP; the historical2,048
subprogram image setting stays unchanged.

The4 new ELF/owner-table/final-IR triples remain in `artifacts/`;
`current-functions.json.gz` is the200-entry RT handoff. `inputs.zip` retains
all62 replay inputs and14 emitted products. P/SC retain unavailable outside
bindings and full prototype/dispatch checks; U/V retain actual memory and
pointer lifetime obligations. The next switch consumes independently emitted
candidates from the remaining19 source files, without waiting for the module.
