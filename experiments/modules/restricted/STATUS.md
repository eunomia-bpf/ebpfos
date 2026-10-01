# M3 restricted callbacks (2026-10-01)

- Unchanged `drivers/block/null_blk/main.c` compiled to LLVM bitcode; extracted
  `null_cmd_timer_expired` and `null_complete_rq` under
  `results/m3-restricted-20261001/restricted.bc`.
- The context import filter rejects all three unresolved callback imports
  (`blk_mq_end_request`, `blk_mq_rq_from_pdu`, `blk_mq_rq_to_pdu`) with an
  empty admitted capability table. A mixed table confirms sleepable and
  wrong-context imports are rejected. Raw reports:
  `results/m3-restricted-20261001/import-filter/`.
- Recursive extraction at `-O2` preserves both unchanged callback bodies and
  inlines the pure request/PDU pointer conversions. The generated block
  completion adapter stages `blk_mq_end_request` in a private request image;
  the final bitcode has no unresolved imports. Both 5-instruction
  `BPF_PROG_TYPE_RAW_TRACEPOINT` programs load on the stock verifier in a
  4-vCPU KVM guest: `results/m3-restricted-20261001/kvm-load/guest-generated.log`.
  This is a verifier load only; no callback was routed live yet.
- Next: generated registration routes for `hrtimer_setup` and
  `blk_mq_ops.complete`, atomic-safe dispatch, fault fallback and native
  return in KVM.
