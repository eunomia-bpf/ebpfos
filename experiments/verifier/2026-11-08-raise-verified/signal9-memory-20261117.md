# The `signal 9` family is guest memory, not time

Three replays of the same object, differing only in guest RAM and budget:

| Guest | Load budget | Object | Outcome |
|---|---:|---|---|
| 4,096 MiB, 1 job | 600 s | `object-0_996.o` | killed at **299 s / 298,370 ms CPU**, twice |
| 6,144 MiB, 1 job | 1,800 s | `object-0_996.o` | alive at **539 s / 538,500 ms CPU**, still climbing |
| 6,144 MiB, 1 job | 300 s | `object-0_1546.o` (trusted unbounded-min) | loading, 194 s and climbing |

The 4 GiB run is `/var/tmp/replay-budget-c0` (batch-000, 59 budget rows); the
6 GiB runs are `replay-one-c2` and `replay-one-c4`.

## What it means

The same object on the same kernel needs **more than 539 s** when the guest has
6 GiB and dies by `signal 9` at 299 s when it has 4 GiB. The 4 GiB guest's
kernel OOM-kills the load worker; the parent sees an external death (the
`waitpid` arm, text `AOT load retried after worker loss`), which is exactly
what the 556 census rows say.

So:

- **`--load-cpu-seconds` cannot move these rows** (600 s was already tried and
  the worker never reached it);
- **`EXPORT_HUNG_SECONDS` cannot move them** (its own kill prints
  `load stopped ... no CPU`, which none of them printed);
- the binding constraint is **guest RAM**, so both the census's `6144 MiB` and
  the guest that hosts it must grow, or these objects keep dying at ~300 s.

## Follow-up the census needs

The per-object cost is real verification work: >539 s of `bpf()` on one
object, with the verifier state large enough to matter at 4 GiB. A census
guest at 8-10 GiB would test it; the admission rule
(`tools/aot/census_export.py:guest_capacity`, 4 GiB host reserve plus
budget-2 GiB) and the job's memory budget both have to allow it.
