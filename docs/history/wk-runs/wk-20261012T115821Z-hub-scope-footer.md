# Keep candidate hub scope separate in the active footer

Raw: `results/wk-20261012T115821Z/hub-scope-footer/`. [CSV extract](wk-20261012T115821Z-hub-scope-footer.csv).

A published two-copy-hub candidate on image `b50432c09d3a`, compiler `713a9ebf083d`, replaced those board rows while the footer still described the six-hub `5685a9928bbe` check as “published above.” The table note already named the candidate image and two measured hubs correctly. The footer now cites the specific completed six-hub record instead of identifying its totals with whichever candidate currently occupies the board. Before/after page bytes and both retained results are compressed here.

The [six-hub check](wk-hubs-20261012T121333212466Z.md) remains 4 compiled / 0 own-body admitted / 0 closure-complete, delta 0/0/0. The [two-copy-hub candidate](wk-hubs-20261012T121823070440Z.md) is 1/0/0, delta -1/0/0: `_copy_from_user` rejects with scalar/stack type mismatch, while `copy_from_kernel_nofault` fails compilation on an unsupported operand constraint. Both source compiler and verifier image differ, so the compilation loss receives no isolated-rule attribution. The separate watcher is still checking `713a9ebf0` on the full batch's guest, with no result yet.

This is a host readback of already pushed scoped results, not another compiler or KVM run. Full completed totals and cause/blocker rankings are unchanged; full compilation continues and its verdicts remain pending. The small CSV distinguishes the actual measured populations and images.
