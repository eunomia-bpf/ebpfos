# Recorded-number reconciliation

Read-only reconciliation after jobs 3426 and 3429; no guest was started and no source result was removed.

- 25 application rows x 7 numeric fields independently recomputed from original request timestamps and pgbench transaction logs: 0 differences; original segments.csv values also match.
- 14 boot lifetime RSS records, 7 individual-QEMU measured windows and 5 simultaneous-total windows: 0 differences. Every recorded A window sample contains 1 QEMU and every B window sample contains 2.
- 12 recorded host boot-to-service intervals and 5 recorded setting-change intervals match their source events/timestamps. B0 original setting-change endpoint and B2 application measurements remain absent.
- Job receipts both record returncode 1. Request/run commits match 3426=5d869bb3cd7f925d3bf304806eba4faacd31cd20 and 3429=597e0c884848d0a41e2f5126b2d6c91be1a918ce. Copied requests/receipts match their retained sources.
- QEMU command parameters record A=8 vCPUs/4096 MiB; B=4 vCPUs/2048 MiB per guest.
- Each A loader receipt records 2 trusted/0 verified, published/restored 2/2, errors 0/0. These compat component loads provide isolation, not verification.
- A0's subsequent RSS-summary commit tag is retained separately from its measurement job/commit. All six planned application windows appear, including B2's five empty rows.

Change scope: experiment records plus the 143-line post-run collector, no runner/kernel/image/test changes. Both worker logs are explicitly included despite the repository's log ignore rule. No further performance run was submitted.
