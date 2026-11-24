# Case study 1: deciding numbers (RQ7)

Coordinator summary, 2026-11-24. Every number below is copied from a retained
analysis in this folder or in `experiments/measure/restore-wait-20261123/case1/`;
the linked files hold the raw paths, receipts and host context.

The case makes two promises: (1) a machine-wide configuration can be bound to
one process while every other process keeps the machine value, at unchanged
peer throughput; (2) in debugging, only the inspected process carries the
checks, and an error is caught in that process without a restart.

## 1. One process gets the bound value; its peer keeps the machine value

| Image | Arm | Selected maps page 0 | Peer maps page 0 | Application state | Source |
|---|---|---|---|---|---|
| c6426300d8 Native and AOT | process tree relaxed | 1 | 0 | Wine64: 2,048/2,048 registry values match | [wine-20261123](wine-20261123/analysis.md) |
| c6426300d8 Native and AOT | cgroup relaxed | 1 | 0 | Wine64: 2,048/2,048 registry values match | same |
| c6426300d8 Native and AOT | machine value relaxed (control) | 1 | 1 | 2,048/2,048 | same |
| rung 04-isolation, 2026-11-17, 7 boots per arm | process tree / cgroup | 7/7 boots | 0/7 boots | `/proc/sys/vm/mmap_min_addr` reads 4096 in every boot | [analysis.md](analysis.md), Results |

All 16 Wine64 workers on the final image finish with return code 0 (16,384
values). Each scoped receipt records one publication and one restoration.
In those 2026-11-17 boots the bound body `cap_mmap_addr` loads in the verified tier in
all 14 bound boots. On the final c6426300d8 images the Wine arms' bound bodies load in
the trusted tier (one trusted, zero verified program per receipt).

## 2. Peer throughput stays inside the machine arms' spread

- Pointer-chasing peer worker (2026-11-17 boots, 7 per arm): median 48.6-59.9 ns/op
  across the four arms, every interquartile range overlapping
  ([analysis.md](analysis.md)).
- PostgreSQL with `init_on_alloc` bound to the server's process tree
  (a9fb3c7c94, 3 boots per arm, full 30 s windows): bound 1,279.82 TPS
  (1,209.62-1,296.77) against machine 1,233.60 TPS (1,206.61-1,335.57),
  1.038x with overlapping intervals.
- Final image, bound PostgreSQL arm (c6426300d8, 3 boots each): Native median
  1,414.72 TPS, AOT median 1,669.16 TPS, every window a full 30 s, 1/1
  publication and restoration per boot
  ([final-current-20261123](final-current-20261123/analysis.md)).

## 3. Only the inspected process carries the debug checks

Linux `DEBUG_LIST`/`LIST_HARDENED` epoll component bound to nginx; PostgreSQL
and Redis are peers. One window per version on the shared host
([restore-wait case1](../measure/restore-wait-20261123/case1/analysis.md)).

| Image | nginx req/s, original / debug | nginx p99 ms, original / debug | Peer PostgreSQL TPS, original / debug |
|---|---:|---:|---:|
| Native | 33,279.28 / 31,919.37 (0.959) | 24.61 / 30.02 | 1,367.72 / 1,454.76 |
| AOT | 28,799.56 / 29,323.55 (1.018) | 35.69 / 20.67 | 1,379.47 / 1,425.22 |

Real nginx, PostgreSQL, Redis, `sh` and a libbpf build enter the requested
debug and compiler components on both images
([debug-20261123](debug-20261123/analysis.md)).

## 4. The error is caught in the selected process, without a restart

Native job 2209 (nginx PID 109) and AOT job 2216 (nginx PID 100): an injected
`prev->next` corruption reaches Linux's own
`__list_del_entry_valid_or_report` inside the selected component; the kernel
prints the `list_del corruption` WARNING and the checker returns false. A
debugger then restores the eight link bytes and forces the return to true,
and the same guest completes nginx, PostgreSQL, Redis and their integrity
checks. Detection comes from the Linux checker; the repair is the debugger's.

## Reading

Clauses (1) and (4) hold on both final images. The throughput rows support
"no measurable cost to the peer" within each table's spread. The debug cost
rows are single windows with host load peaks 11.35 (Native) and 36.22 (AOT),
so they bound the cost loosely and give no ordering; a paired cost on a quiet
host would sharpen them.
