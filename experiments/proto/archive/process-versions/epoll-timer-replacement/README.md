# Replacing a timer behind a sleeping epoll waiter

**Question:** does replacing a timer registration preserve the waiting process's
next notification and descriptor identity when its descriptor number is reused?

**Setup:** native C++17 process in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63; GCC 13.3.0, QEMU 8.2.2.
One unarmed monotonic timerfd has a level-triggered `EPOLLIN` watch and a logical
`data.u64` cookie. Observe a task asleep in `epoll_wait` through proc task state,
syscall and `do_epoll_wait` wait channel before changing anything. Retain the
timer, or close its last reference and create a new timer at the same descriptor
number. Arm a one-shot absolute deadline 50 ms ahead; the waiter times out at
300 ms. Run eight repetitions of each policy, sequentially.

**Result:** all 32 cases passed, including eight expected notification failures.
Every replacement's `EPOLL_CTL_MOD` returned `ENOENT`: the new timer did not
inherit the old watch. All delivered events retained the logical cookie.

| Policy | Initial waiter events | Later repair events | Expiries read |
|---|---:|---:|---:|
| Retain timer and watch | 1 | 0 | 1 |
| Replace, omit watch | 0 (timeout) | 1 after explicit ADD | 1 |
| Replace, ADD before expiry | 1 | 0 | 1 |
| Replace, ADD after confirmed readiness | 1 | 0 | 1 |

The last policy checks the original waiter has not returned before ADD.
The omitted-watch control remains readable after timeout; ADD and an immediate
`epoll_wait` recover that readiness. After consuming each timer's count, an
immediate epoll wait finds no event. Remove the final watch and close both
descriptors; no owned descriptors remain after any case.

Replace/MOD/ADD/arm before expiry took 5.62–8.27 us; omitting ADD took
4.81–5.91 us. Adding after expiry took 50.12–50.31 ms including the deliberate
50 ms wait. Post-timeout repair ADD plus event retrieval took 6.79–10.16 us.
Event return lag from the timer deadline: retained 127–392 us, ADD before
181–320 us, ADD after 175–326 us. These include scheduling/syscall costs;
they are observed ranges, not latency bounds or isolated ADD costs.

**What it teaches:** a descriptor number is not the registered file object.
Replacing an effect source requires rebuilding its watch and preserving the
logical event cookie. Level-triggered timer readiness survives an unwatched
interval until consumed; registering an already ready source wakes this waiter.
[Lesson and source explanation](../../../../../archive/lessons/px1-epoll-file-identity.md).

**Limits:** native Linux diagnostic; zero eBPF functions admitted. No component
code is replaced or retired. Duplicated descriptors, concurrent readers,
edge-triggered/one-shot watches, multiple waiters and arbitrary effects are
untested. This does not prove general effect rebinding or loss-free replacement.

**Raw:** [console/build/identity logs, commands and analysis](../../../../../results/px1-epoll-timer-replacement-20261010a).
Console, build and compiler/QEMU identity outputs are compressed and untracked.
The existing image was read in place; temporary executable/initramfs removed.
No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/epoll-timer-replacement \
  --out results/px1-epoll-timer-replacement-REPEAT
```

**Next question:** can a duplicated descriptor keep the old watch alive after
its original descriptor number is reused, producing old and new notifications
that share the same apparent descriptor identity?
