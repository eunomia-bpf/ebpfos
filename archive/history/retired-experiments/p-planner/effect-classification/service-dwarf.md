# Same-build C declarations for proposed L1 services (2026-10-02)

The generic service audit traverses every `L1_service` import in the four
local and combined planner cuts. It finds 18 distinct consumer, callee and
effect-kind triples covering 57 imports per cut. All 18 have one matching
external provider definition by LLVM signature. Same-build object DWARF
prints identical C return and argument declarations at each consumer and
provider, including `do_wait_intr_irq(wait_queue_head_t *,
wait_queue_entry_t *)`, `kill_fasync(fasync_struct **, int, int)`, and the
net-device service arguments. No declaration mismatch was observed.

This is a native-call type check for proposed service boundaries. It does
not establish a registered L1 service, kfunc callable admission, pointer
provenance or lifetime, or the semantic effects of the call. No guest run
was made. Raw per-pair and per-cut site counts are under
`results/p-service-dwarf-20261002/`.

```sh
python3 tools/componentizer/plan/service_dwarf_compare.py \
  --contract archive/experiments/p-planner/contract.yaml \
  --ir results/p-planner-20261001/ir \
  --inventory results/p-planner-20261001/inventory \
  --build results/p-planner-20261001/build \
  --out results/p-service-dwarf-20261002/service-dwarf.tsv
```
