# A job directory holds several trials, and pueue runs one of them

Operations. Two lanes submitting at the same moment get interleaved job ids, and
each `job-<id>/trials/` then holds **more than one** `request.json` -- one from
each submit that landed on that id. Reading "the" request of a job directory
therefore shows whichever trial was written first, not the one pueue runs.

CORE, 2026-11-19 06:08 UTC. Two rung builds were believed queued as **1537**
(`02-network`) and **1539** (`03-filesystems`). Both had a `request.json`
matching that description:

```
/workspaces/store/queue/job-1537/trials/1795064987596881736/request.json
  lane CORE, RUNG=02-network, wait-and-build.py --rung 02-network
/workspaces/store/queue/job-1539/trials/1795064993610820675/request.json
  lane CORE, RUNG=03-filesystems
```

But `pueue status --json` named different paths:

```
1537  -> job-1536/trials/1795064976787805911/request.json  (CONFIGS, live-in-window.py --rung 01-minimal)
1539  -> job-1539/trials/1795065152675213954/request.json  (CONFIGS, live-in-window.py --rung 02-network)
```

Both of CORE's own requests sat unused beside CONFIGS' in the same directories,
so the two builds had **never been enqueued** while every directory looked
right. Resubmitted as 1551/1552 and each was confirmed by opening the trial path
`pueue status --json` reported, not by opening the job directory.

**The rule.** A job's identity is its `trials/<trial>/request.json`, and the
only authority for which trial runs is the `command` string in
`pueue status --json`. Verify a submission by extracting that path and opening
that file; never by listing the job directory. This is the same class as the
`--after`-on-a-killed-job trap in
[pueue-labels-a-started-job-with-its-dependencys-verdict.md](pueue-labels-a-started-job-with-its-dependencys-verdict.md):
the queue's bookkeeping looks complete while the job the lane believes is
running is not the job in the queue.

The command strings above name `wait-and-build.py` and `live-in-window.py`
because those were the scripts at the time. Both are gone now; the same two
steps are `tree.mk`'s `rung-build` and `live-in-window` targets over
`tools/aot/tree.py`, so a `request.json` from today reads `make -f
tools/aot/tree.mk ... rung-build` / `live-in-window`. The trial request files
themselves are raw evidence and stay as they were written.


2026-11-24 recurrence: raw `pueue status --json` also contains each job's saved environment, including credentials. Never send that complete document to tool output. Parse it within the shell process and emit only the needed task ID, status and trial/request path. This applies the existing no-environment/no-credentials-output rule; it adds no publication or job gate. USECASE accidentally emitted the unfiltered document once; the exposed credentials require rotation, and no values are copied here.
