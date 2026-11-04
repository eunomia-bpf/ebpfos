# Reservation transfer to a later continuation

**Question.** When a parent returns with a later field update still pending,
can releasing its reservation and acquiring another one after admission
closure preserve that update? Does transferring the original reservation
allow the continuation to finish while independent new callers reject?

**Setup.** One shared record holds a counter, marker and version word. A parent
reserves the original layout, increments the counter, records the next increment
and selected offset, then returns. Four policies leave admission open, release
and reacquire after closure, transfer the reservation across the return, or
complete the continuation before closure. The continuation is a separate source
entry and BPF test invocation, sequenced after the parent's actual return.
Sixteen trials per policy run in separate native Linux and stock-JIT KVM guests.

**Result.** Releasing on return makes all **16 continuations per guest reject**
with 16 after closure. Their second updates are missing from final state.
All **16 transferred reservations** preserve the second update, as do all
16 completion-before-close controls. Every one of the **48 independent late
writers rejects**. Transferred reservations block all 16 early copy attempts;
copying succeeds after the continuation finishes and releases them.
Native and JIT match **128 trials / 1,536 state snapshots / 960 source entries**.
All **64 loads admit**: 193 BPF instructions, 995 JIT bytes and one function,
with the unchanged 1,000,000 verifier work limit.

**What it teaches.** A parent return can leave admitted work pending. Closing
new admission before its continuation reacquires access changes the operation.
Retaining the reservation in the continuation record covers that interval and
permits its completion without reopening admission for unrelated callers.
This is an explicit scalar protocol experiment, not a product implementation
or a proof of arbitrary continuation, queue, object or code lifetime.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[summary](summary.csv), [admission](admission.csv), [attempts](attempts.csv),
[maps](maps.csv), [layouts](layouts.csv) and the existing
[lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed evidence remains under
`results/proto-migration-access-handoff-20261011-01/` and `-02/`.
The first native guest finished every trial but an incorrect expected entry
count flagged 48 cases. Correcting only that controller check produced the
same native history; no BPF bytes changed. Final guests and extraction pass.

```sh
python3 experiments/proto/archive/runtime/migration-access-handoff/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-handoff/extract.py --run results/NEW-RUN --first results/proto-migration-access-handoff-20261011-01
```

C bodies are fixture input; C++ uses the libbpf C API; Python builds, transports
and extracts. Canonical IR, BTF, libraries and images are reused in place.
