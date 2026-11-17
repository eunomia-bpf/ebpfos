# `load worker ended (signal 9)`: not the budget, and not the idle clock

Replaying batch-000's 59 `load CPU budget exceeded` rows at 600 CPU-seconds
(`/var/tmp/replay-budget-c0`, 4096 MiB, one load job per guest) separates the
two load families in the retained guest serial logs.

## What the logs show

```
AOT load active object-0_997.o: 119 s, 118370 ms CPU
AOT load active object-0_997.o: 179 s, 178370 ms CPU
AOT load active object-0_997.o: 239 s, 238240 ms CPU
AOT load active object-0_997.o: 299 s, 298370 ms CPU
AOT load retried after worker loss object-0_997.o: load worker ended during this load (signal 9)
```

The guest prints one line a minute while the worker's `/proc/<pid>/stat` CPU
advances. Two of the four guests survived past that point:

```
AOT load active object-0_997.o: 359 s, 358370 ms CPU
AOT load active object-0_997.o: 419 s, 418360 ms CPU
```

## What the logs rule out

`image_export` loses a worker two ways, and they print different text:

- its own kill (`kill(children[slot], SIGKILL)`, at the idle or budget test)
  is followed by `AOT load stopped <obj>: load used no CPU for 300 s`, or
  `load CPU budget exceeded ...`;
- the `waitpid` reaper prints `AOT load retried after worker loss <obj>: load
  worker ended during this load (signal 9)` when the child died **without**
  `image_export` killing it.

Every casualty in this replay printed the **reaper** text. Its own
`EXPORT_HUNG_SECONDS` kill did not fire: `busy_at` was fresh (the CPU line
tracked wall 1:1, 298,370 ms at 299 s) and the 600 s budget was not reached.
The child was killed **externally, inside the guest**.

The likely external killer is the in-guest OOM killer: the guest has 4 GiB and
a load that ran 298 s carries a verifier state large enough to keep `bpf()`
busy that long. The census rows carry `load_error -62` (ETIME) with this same
text, from the same `waitpid` arm.

## What this means for the 556 signal-9 rows

`--load-cpu-seconds` cannot move them (not the budget path), and neither can
an idle-clock repair. The running single-object probe answers the real
question: if `object-0_996.o` verifies alone in a 6 GiB guest with a 1,800 s
budget, the binding constraint is **guest memory**, not time, and the census's
6,144 MiB is what refuses these objects.

## Earlier hypothesis, corrected

The first reading - `EXPORT_HUNG_SECONDS = 300` firing because a starved
worker's `/proc` tick count was frozen - is **wrong for these rows**: that path
prints `load stopped ... no CPU`, which none of them printed. The
`worker_runnable()` change stays (a runnable worker should not age out, and it
is harmless), but it is not this family's repair.
