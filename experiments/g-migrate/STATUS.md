# Lane G status

- Works: BTF-generated native/BPF-arch dual layouts for `eventfd_ctx`,
  `pipe_inode_info` + `pipe_buffer`, and module-BTF `brd_device`.
- Works: generic arena graph export/import for scalar, owned array, foreign
  handle, kernel-side lock handle, list linkage, and brd xarray entries.
- Works: E2 quiesce text emitted for eventfd/pipe; brd missing evidence is
  emitted as an explicit cutover block.
- Raw evidence: `results/g-migrate-20261001T095626Z/` — real 4-vCPU KVM,
  eventfd count 12 and pipe 13 buffered bytes survive a detached round trip;
  generated abstract state equal. Synthetic brd xarray two-page round trip.
- Limits: external waiters, callbacks, reference holders, and brd quiesce
  remain unresolved; no live cutover or native brd takeover is claimed.
  Arena compat safety is isolation, not verification.
- Next: connect the generated schema and quiesce obligations to L1 per-handle
  migration once R/Z expose a stable arena region and E2 proves drain/rebind.
