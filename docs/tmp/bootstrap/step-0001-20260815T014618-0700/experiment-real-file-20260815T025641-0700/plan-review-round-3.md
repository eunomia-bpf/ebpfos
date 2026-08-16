# Fresh Plan Review, Round 3

## Verdict

- Scientific design: **APPROVE**.
- Executable now: **NO; implementation-gated**.

No remaining load-bearing scientific defect was found after the two repair
rounds.

## Verified Repairs

- The tracer defines invocation and response by a single global order assigned
  immediately before resuming each syscall-entry and syscall-exit stop.
  `waitpid()` arrival order creates no real-time edge.
- Every read must match a legal abstract frontier inside its invocation and
  response interval, including returned bytes, EOF, offset, and equality with
  the final state.
- The claim is limited to the append-only byte string, `O_APPEND` placement,
  read-data and offset behavior, and the named identity and authority fields.
  Metadata behavior and general Linux extinction are outside this experiment.
- E3 mutation is witnessed independently through userspace
  `BPF_MAP_LOOKUP_ELEM` dumps of a dedicated forensic element. The oracle does
  not trust a nucleus-reported checksum.
- Four writers retain four independent open file descriptions established
  before enrollment.
- The tmpfs boundary uses routed `read_iter` and `write_iter` wrappers, SRCU
  publication and draining, and explicit gates for unsupported paths.
- Provider mode is verifier-enforced: one exact ARRAY map, only
  `map_lookup_elem`, no kfuncs, and no broader syscall-program surface.
- Fault handling fences admission, drains acquired calls, retains committed E3
  deltas, discards the poisoned map, reconstructs a fresh E4 provider from the
  immutable E2 base plus those deltas, and retries the faulting invocation once.

## Execution Gate

The experiment must not enter preflight until the real-file route, providers,
workload, and the following commands exist and pass CLI smoke checks:

- `scripts/extract-rq3-file-artifacts.sh`
- `scripts/check-rq3-file-history.py`
- `scripts/check-rq3-formal-trace.py`

The formal model must also gain the planned state-mutating E3 fault extension.
This approval is therefore authorization to implement the experiment, not
evidence that the hypothesis has passed.

## Post-review gate update

The bounded formal-model item was implemented after this review in
`formal/EpochReplace.tla`. The declared TLC configuration now covers the
private E3 map mutation, a distinct later admission fence, acquisition in that
race window, acquired-call drain, exact E3 delta order, poisoned-map discard,
reconstruction of a distinct E4 from immutable E2 plus those deltas, and one
retry issue. TLC completed the three-call, five-epoch instance with all 19
invariants and `AbstractHistorySpec` passing (4,219 generated states; 2,620
distinct; depth 20). An action-coverage run reached every new fault/recovery
action, and three deliberately broken protocols were each rejected by their
named mechanism invariant.

This update does not change the review verdict or authorize preflight. The
real-file route, providers, workload, and two runtime checkers remain missing,
and no proof connects their future kernel C/KVM behavior to the bounded TLA+
model.
