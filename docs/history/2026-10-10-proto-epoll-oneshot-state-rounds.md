# Epoll oneshot state — retained report

Commands retain their original repository working-directory context.

## Original README

# One-shot epoll state during registration replacement

**Question:** does recreating an `EPOLLONESHOT` watch preserve its disabled state
after delivery, or report unread progress again? Is copying its current mask enough?

**Setup:** native C++17 process in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63; GCC 13.3.0, QEMU 8.2.2.
Use a one-shot timerfd and a pipe, each paired with an independent native
reference source/watch. Register `EPOLLIN | EPOLLONESHOT`, make both sources
readable, and deliver one event without reading the source. Proc fdinfo must
show the delivered watches now contain only `EPOLLONESHOT`; immediate second
waits return no event despite retained readiness.

Retain the candidate watch, recreate it with DEL/ADD, or modify it with MOD.
The latter two use either the original mask or the observed post-delivery mask
and a new logical cookie. Keep the source files unchanged. Eight repetitions
of five policies on two source kinds: 80 sequential cases, no concurrent reader.
Close the pipe writers after checking initial replay, then explicitly rearm
both watches and consume their retained source progress.

**Result:** all 80 cases pass their stated checks, including 48 unwanted events.
Every reference stays quiet until explicit rearm.

| Candidate policy | Cases | Timer unread-progress replays | Pipe unread-progress replays | Pipe hangups before explicit rearm |
|---|---:|---:|---:|---:|
| Retain disabled watch | 16 | 0 | 0 | 0 |
| DEL/ADD original mask | 16 | 8 | 8 | 0 |
| MOD original mask | 16 | 8 | 8 | 0 |
| DEL/ADD observed mask | 16 | 0 | 0 | 8 |
| MOD observed mask | 16 | 0 | 0 | 8 |

ADD/MOD force `EPOLLERR | EPOLLHUP` into the supplied mask. The original mask
therefore rearms unread `EPOLLIN` immediately. Copying only `EPOLLONESHOT`
suppresses that replay but leaves an active hangup/error watch; closing a pipe
writer delivers `EPOLLHUP`. The retained reference's truly disabled watch stays
quiet. The replay policies become disabled again after their replay, explaining
their absence of later hangup events. Event cookies match the selected policy.

Explicit full-mask rearm reports the retained progress once in every case for
both reference and candidate. Every timer read yields one expiry; every pipe
read yields the original byte followed by EOF. Subsequent waits are quiet;
both registrations are deleted and all owned descriptors closed.

Observed mutation ranges across both sources: original-mask DEL/ADD
1.21–6.30 us, original-mask MOD 0.55–0.76 us, observed-mask DEL/ADD
1.31–2.32 us, observed-mask MOD 0.51–1.30 us. Explicit MOD plus event retrieval
took 0.51–1.05 us. These include syscall/scheduling costs, exclude setup and
source waits, and establish no latency bound.

**What it teaches:** a one-shot watch's delivered/armed state is part of the
effect. Its original registration arguments do not describe its current state.
Even copying the observed mask through these APIs changes its semantics.
[One-shot state lesson](../lessons/px1-epoll-oneshot-rearm.md).

**Limits:** native Linux diagnostic; zero eBPF functions admitted. The retain
policy preserves the old cookie until explicit rearm. No component code is
replaced, BTF migration generated, or retired-code pointer checked. Sleeping
consumers, multiple waiters, aliases and concurrent rearm/read are untested.
These checks do not establish a general disabled-watch migration algorithm.

**Raw:** [compressed console/build/identity logs, commands and analysis](../../results/px1-epoll-oneshot-state-20261010a).
Raw results are untracked; existing image read in place; temporary executable
and initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/epoll-oneshot-state \
  --out results/px1-epoll-oneshot-state-REPEAT
```

**Next question:** can copying a live futex word to new storage preserve a
sleeping waiter, or must its wait registration move as well?
