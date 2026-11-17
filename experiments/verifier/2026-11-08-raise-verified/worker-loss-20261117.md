# `load worker ended (signal 9)`: 418 rows, and it is not the CPU budget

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

## The cause

`runtime/aot/image_export.c:143` sets `EXPORT_HUNG_SECONDS = 300`, and the
supervisor kills a worker when `now - busy_at >= 300`, where `busy_at` is
refreshed only when `worker_cpu_ms()` changes. `worker_cpu_ms` reads
`utime+stime` from `/proc`, in whole clock ticks. A worker whose process is
**starved of CPU** - two 4-vCPU guests on a host also running the census's two
6 GiB guests - can have an unchanged tick count for 300 wall seconds while
doing nothing wrong, and is killed as "hung".

So the 418 `signal 9` rows and the 622 `load CPU budget` rows are different:
raising `--load-cpu-seconds` does not affect the former at all, because the
kill is `EXPORT_HUNG_SECONDS`, not the budget.

## What to change

One of two, and the second is cheaper:

1. Detect liveness by something other than an unchanged tick count (e.g. the
   worker touching a heartbeat the supervisor reads).
2. Raise `EXPORT_HUNG_SECONDS`, or count "no CPU" only while the *guest* is
   also idle.

A real hang and a starved worker are currently indistinguishable, which is a
defect in the measurement, not in the object being verified.
