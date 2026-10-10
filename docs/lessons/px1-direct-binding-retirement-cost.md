# Direct binding and retirement are different performance questions

Native Linux static calls measured 8.766 TSC ticks/call versus 8.438 direct;
adding RCU read-side protection measured 18.200. Median paired increments
were 0.338 and 9.751 ticks. Patching cost 11.47–362.06 ms, before a further
grace period. Evidence: `results/px1-static-call-20261010a/console.log.gz`.

Guest preemption/IRQ masking left large host scheduling outliers; all are
reported. 169,776,718 calls saw no mixed/late versions, but this native API
does not implement zero-cost quiescent detection or prove eBPF switching.
`docs/design.md` Performance and Safety own those separate requirements.
