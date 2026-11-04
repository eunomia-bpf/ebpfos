# One-shot epoll state during registration replacement

Native C++17, four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2. Timerfd and pipe each have an independent reference source/watch. Deliver `EPOLLIN | EPOLLONESHOT` without consuming readiness: fdinfo shows only `EPOLLONESHOT`; immediate second waits stay quiet. Retain, DEL/ADD or MOD the candidate, using original or observed masks and a new cookie; source files remain unchanged. Eight repetitions × five policies × two sources = 80 sequential cases, no concurrent reader.

**Result:** all 80 checks pass, including 48 unwanted events. References remain quiet until explicit rearm.

| Candidate policy | Cases | Timer replays | Pipe replays | Pipe hangups before explicit rearm |
|---|---:|---:|---:|---:|
| Retain disabled watch | 16 | 0 | 0 | 0 |
| DEL/ADD original mask | 16 | 8 | 8 | 0 |
| MOD original mask | 16 | 8 | 8 | 0 |
| DEL/ADD observed mask | 16 | 0 | 0 | 8 |
| MOD observed mask | 16 | 0 | 0 | 8 |

ADD/MOD force `EPOLLERR | EPOLLHUP`: original masks immediately replay unread `EPOLLIN`; observed masks suppress read replay but activate hangup/error reporting. Closing pipe writers produces the eight hangups per observed-mask policy. Replay policies disable again after delivery; retained watches stay disabled. Cookies match policy; retain keeps its old cookie until rearm.

Explicit full-mask rearm delivers progress once for both candidate and reference in every case: one timer expiry or the original pipe byte followed by EOF. Later waits are quiet; registrations and descriptors are removed.

Mutation ranges, microseconds: original DEL/ADD 1.21–6.30, MOD 0.55–0.76; observed DEL/ADD 1.31–2.32, MOD 0.51–1.30; explicit MOD plus retrieval 0.51–1.05. Includes syscall/scheduling, excludes setup/source waits; no latency bound.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Preserve delivered/armed state, not registration arguments alone | 0 | Native candidate/reference checks above |

**Open:** no component replacement, BTF migration or retired-code pointer check; sleeping consumers, multiple waiters, aliases and concurrent rearm/read untested. No general migration algorithm established. [Existing lesson](../../../../../archive/lessons/px1-epoll-oneshot-rearm.md).

[Compressed logs/commands/analysis](../../../../../results/px1-epoll-oneshot-state-20261010a); image read in place, temporary executable/initramfs removed. No whole-image batch. [Full report, reproduction and next question](../../../../../archive/history/2026-10-10-proto-epoll-oneshot-state-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-epoll-oneshot-state-20261010.tar.gz).
