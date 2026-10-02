# Streamed direct-call closure count

The whole-kernel driver formerly copied `closure_defs` from its inventory
pass. That pass does not split any function, so this reported zero even when
the later selected unit contained multiple same-IR definitions. The driver
now reads the selected row from the splitter's flushed manifest before
compiling it. The compiler and guest outcomes are unchanged by this
bookkeeping fix.

On the clean pinned `08c459978` image, the `__file_ref_put` unit reports two
same-IR definitions: `__file_ref_put` and its direct callee. It emitted BPF
and loaded on the stock verifier in a real four-vCPU KVM guest. The old
census gave this same unit `closure_defs=0`; its BPF and admission outcomes
were already `pass`. Previously published compiled and verified counts do
not use this field.

Raw split manifest, object, loader log and coverage row:
`results/m2-closure-metric-20261002/`. Arena compat isolation is not
verification, and verifier admission is not live component execution.
