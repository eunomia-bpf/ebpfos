# M3 restricted callbacks (2026-10-01)

- Unchanged `drivers/block/null_blk/main.c` compiled to LLVM bitcode; extracted
  `null_cmd_timer_expired` and `null_complete_rq` under
  `results/m3-restricted-20261001/restricted.bc`.
- The context import filter rejects all three unresolved callback imports
  (`blk_mq_end_request`, `blk_mq_rq_from_pdu`, `blk_mq_rq_to_pdu`) with an
  empty admitted capability table. A mixed table confirms sleepable and
  wrong-context imports are rejected. Raw reports:
  `results/m3-restricted-20261001/import-filter/`.
- Next: lower pure request/PDU pointer operations, provide a non-sleepable
  request-completion effect, then load and take over both callbacks in KVM
  with fault fallback and return to native. No execution claim yet.
