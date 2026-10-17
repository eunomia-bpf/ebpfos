# Full-cohort switches intersect retained resize loops

Five compiled boots select all 339 entries together. Their 60 loaded requests
include 40 intersections with timed concurrent resize stages; the others
have no demonstrated timed-loop overlap. The concurrent parent retains its
first buffer through growth/shrink while normal callers see the selected
implementation. Intersecting intervals do not show that a particular source
call was in flight. [Intersections](resize-overlap.csv), [requests](resize-requests.csv).

After each of 30 actual faulty-body refusals, a new complete resize command
performs all 12 stages before the next healthy publication. Those commands
complete 5,898,240 updates, and the counted boot records positive calls to
the still-active body. [Work ordering](resize-refusal-work-order.csv).
After real native-entry restoration, fresh commands complete another
983,040 updates. These are fresh-command recovery checks, not the same
allocations spanning refusal or code restoration; EV40's retained-state
counterexample stays separate.

Ordinary retarget medians range 7.421–11.748 ms; individual ordinary
requests reach 43.134 ms. These durations include userspace
transport, manager and publication/grace work. Heartbeat tails are retained in [the extract](resize-heartbeat.csv),
including the largest 205.668 ms gap in ordinary/repeat-00/identical-plain
(outside-loaded-requests), without attributing every gap to switching. These
labels refer only to the twelve loaded requests per compiled boot; other
publication/control requests are separate. The initial reader called this bin
`outside-switch`; correcting that label changes no samples or guest execution.
No whole-call epoch, old-frame
drain/reclamation, effect inverse or general state migration is established.

Raw: `results/ev-eval-20261017-41/`. [Runner](../resize_run.py),
[reader](../resize_report.py), [C client](../usefulness/sodium_resize.c),
[counter](../coverage/resize_hits.bpf.c).
Linux 7.1.8 build 6, four vCPUs/2 GiB, retained context8459 image SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
Actual clock readbacks stay TSC; no separate cross-CPU clock proof.
EV39's 339-entry controller/manager, all source objects, write-authority tables,
entry locations and faulty body are unchanged. The original/revised memory
bodies came from the earlier complete-C translation-unit build, emitted BPF v4;
no policy or IR rewrite occurs here. The controller was built by Clang/LLVM
18.1.3; the new client uses GCC 13.3.0 and the counter Clang 18.1.3/BPF v3.
Unmodified libsodium 1.0.18-1ubuntu0.24.04.1 is reused; its prebuilt compiler
is unknown. Healthy logs use stock level 1, negative controls level 2.
The inherited 2,048-subprogram ceiling differs from upstream 256; this run
changes no verifier semantics/budget, product runtime, kernel, JIT or authority.
Other Linux code remains native under the declared boundary. No scheduler
policy or whole-image batch. No build or guest failure precedes these eight boots.
