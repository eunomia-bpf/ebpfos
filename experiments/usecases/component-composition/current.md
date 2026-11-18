# Component composition (M10) — current state, 2026-11-18 13:40 UTC

Short status beside `analysis.md` (431 KB, unchanged). Read this first; the
long file carries the measurements and their derivations.

## Where the experiment stands

- M10's two halves both have receipts on the image the tree holds now
  (`inputs/aot.bzImage`, 6,554,624 B, mtime 2026-11-17T23:40:55, job 1459):
  - **Per-task composition** — job 1473 (`four-scoped-20261118`,
    `scoped.py --rounds 2 --witness`): 16 phases, `loader_rc 0`, publication
    and restoration errors 0, `linked/restored 1/1`, `methods_executed 1`,
    `other_task_executions 0`, shared descriptor and deferred work True, same
    processes True, witness 16/16 hardware hits. Tiers from the receipts:
    `filemap_get_entry` and `inet_hash_connect` **verified** (flags 1024),
    `alloc_pid` and `loop_add` **trusted** (flags 3072), both refusals named by
    the verifier ("R6 invalid mem access 'mem_or_null'", "sprintf with
    variable args is unsupported" then option C/D).
  - **Performance against Native** — job 1474 (`composed-native-pair-20261118`)
    on the same image: seven modes in the 0.9976–1.0182 band with cv ≤ 0.025.
    Its `file-fault` (1.4744, cv 0.255) and `kv` (1.0251, cv 0.162) arms ran
    beside job 1466's live transaction and are that run's own noise; job 1475
    repeats the pair idle. Do not quote 1474's two noisy arms.
- Judge: run-only 0 failed / 1 unknown / 6 passed; with `--cells 00-generic/`
  0/0/7 (`four-scoped-20261118/judgement{,-cells}/judgement.csv`).

## What is open

1. **Only-verified publication for the agent's scope** (case study 2, the
   approved text "普通用户提交的版本只接受已验证层"). Today the publication
   path retries a refused version through the trusted tier
   (`runtime/link/image_link.c`, `load_object`'s retry) and publishes it, so a
   verifier-rejected body still serves its scope: job 1353's frame-overrun
   body (8,784 B over the 8 KiB grant, `-13`) published as trusted. The
   loader now takes `--verified-only` for a publishing run, which stops the
   trusted retry and leaves the refused version's target unloaded; `scoped.py`
   forwards it (`--verified-only`).
2. **The five-injected-variant run** (memerr, scalar, frame-overrun,
   uninit-slot, logic) on the current image, with the flag on: 1343/1348/1344
   published verified before; 1353 must now be refused for its scope.
3. **The tier table from the image bytes** (`tools/aot/link.py`
   `.rodata.ebpfos.aot.tiers`, `manifest.py`'s verified-first choice) against
   `docs/design/changes.md` line 175; design note belongs in
   `coordination.md` with one line to VERIFIED.