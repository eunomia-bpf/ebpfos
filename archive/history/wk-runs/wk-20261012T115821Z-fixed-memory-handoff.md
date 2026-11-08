# Verified fixed-memory image remains queued behind the active baseline

Raw: `results/wk-20261012T115821Z/fixed-memory-handoff/`. [CSV extract](wk-20261012T115821Z-fixed-memory-handoff.csv).

SC's pushed [fixed-memory authority repair and matching KVM controls](../../archive/experiments/sc-static-calls/FIXED-MEMORY-AUTHORITY-20261012.md) queues kernel pin `7939ca97abd7be6d7b3b7d781c57eaf11b928883` from `.build/sc-fixed-memory/image`. Independent streamed reads reproduce image SHA256 `9534c876d19e1576a0aaec17a153b7ee8ded0d156b170ea121e9138b3f75ec73`, descriptor ELF `e1ae31f3c8a29e7c2d5a8d3d74287d9720c51b549cf024efd16e7caed135885c` and matching source libbpf `d467b35c147eb1c9471d8f9c15d355ef8ec11c95842a6e865e97ac8bb3ae9952`. The canonical configuration difference is empty; no asset is copied.

The committed kernel patch preserves the requested memory access direction and refuses fixed byte-memory arguments that erase typed write authority. It adds checking without changing verifier budgets. SC's paired fixture loads reproduce three unsafe admissions becoming rejections and seven preserved verdicts; those fixtures are not executed and their results are not whole-image gains. This host readback launches no compiler or guest.

The sole full controller retains its recorded `5685a9928bbe` image and `e538a77cc` build while compiling the active baseline. The request uses the existing post-baseline refresh boundary; it does not change in-flight function bindings, verdict context or limits. The queued image will require matching preparation and verdict receipts; admission and closure deltas remain pending.

The initial observer assumed `image/tools/lib/bpf/libbpf.a` and stopped with `FileNotFoundError`, before any claim or dependent commit. The actual `run.libbpf_archive` selector uses the committed source's `source/tools/lib/bpf/libbpf.a`; the corrected stream matches the pushed handoff CSV. `initial-readback-failure.json.gz`, the source patch and successful readback remain compressed here.
