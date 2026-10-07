# Historical linear FIFO and SHA-NI join — 2026-10-07

This finishes work started before the whole-image phase. Checked private contexts:
**98→101/21,462 roots**, 54 selections/84,032 paired cases/zero differences.
These are historical closure tests, not WK individual-function verdicts.

| Existing compiler rule / source | Newly admitted roots | Differential evidence |
| --- | --- | --- |
| Source record FIFO with declared linear tail writes (U175b1cb3) | `__kfifo_out_linear`, `__kfifo_out_linear_r` | Recorded separate four-vCPU guests:1,024 pairs; independent ring model checks75,776 values/arm |
| LLVM MC SHA-NI + source-order scheduling/exact SCEV loop (P6e9da1d6) | `sha256_ni_transform` | Recorded and fresh separate four-vCPU guests:1,024 pairs/run; independent equations check34,816 values and262,144 buffer bytes/arm |

Exact C++ replays reproduce both complete objects, source/body lineage and
native oracles. Fresh canonical stock admission: FIFO59,282 instructions,
states13/2,098/537; SHA12,770, states4/9/9; unchanged1M instruction limit.
Canonical `/workspaces/canonical/20261006-2d3e88d9f/`, LLVM18.1.3,
verifier54413fe4. SHA execution: native canonical imageb068d04e and existing
BPF test imageaf0d0727 (Linuxb809cfaaf37b-dirty#63). FIFO execution retains
its recorded image171cf5a0. Repeated runs add no selections.

Limits: private borrowed FIFO buffers, capacities8/16; empty record tails
stay untouched, nonempty integer tails remain unmasked and are not dereferenced.
SHA tests one/two blocks and state offsets8..15; no kernel FPU/task context,
arbitrary extent, concurrency, subsystem admission or switching proof follows.
35 accounting tests and one independent hash-equation test pass.

Retained failures: unsupported `PUNPCKHQDQrr`; unchanged512-byte stack overflow;
a distinct pointer-end object rejects its off256/size4 map access (12,738
instructions). Totals35 historical load controls/13 compiler attempts.
Replay path/report-directory errors, an interrupted build with unknown cause,
and an unsupported first runner argument are preserved as orchestration errors.

Raw: `results/m2-linear-sha-round-20261007.tar.gz`: exact selected units and
objects, frozen C++/drivers, replay comparisons, KVM logs, numeric checks,
failures and structured graph/accounting reports. Whole IR/BTF/images remain
at canonical paths. Payloads read back before expanded output/build removal.
