# Atomic OR retries: product rule

Raw: `results/u-atomic-retry-20261011/`; four-vCPU KVM, 1 GiB, unchanged
canonical stock verifier and limits. WK remains the only full-image run.

| Rule | Functions newly admitted in the focused check | Differential test |
|---|---|---|
| Recover source `atomic_t` OR from a strong-CAS retry | `irq_work_claim`, `ring_buffer_record_off`; 26→8 and 21→4 body slots | 8,192 sequential pairs and 64 four-CPU rounds; zero differences |

[All verifier messages](atomic-retry-20261011-verdicts.csv),
[differentials](atomic-retry-20261011-differential.csv),
[25 host controls](atomic-retry-20261011-host.csv),
[identities](atomic-retry-20261011-identities.csv),
[unchanged field sets](atomic-retry-20261011-authority.csv),
[four guest attempts](atomic-retry-20261011-attempts.csv).

The existing WK memory plugin applies the rule to every function, without
name selection. Complete source layout/debug evidence supplies the ordinary
`atomic_t` domain; arbitrary volatile memory supplies none. Matching requires
32-bit aligned, system-scope, volatile strong CAS with SC ordering, the same
object/mask and observed-old-word recurrence. Extra retry effects or escaping
success/aggregate values refuse. Initial volatile read, entry barriers,
winning old value and source field metadata remain. No loop cap, new access
permission, verifier change or safety annotation is added.

Both independent globals admit under WK's fixed writable-extent ABI. Record-off
keeps its one field row; IRQ's field table is unresolved in both arms. Separate original-Linux and test-run-enabled
L1 guests compare unchanged saved source-CAS IR against those same admitted
object bytes, including returns and complete private source-layout objects.
This is bounded object execution and aggregate concurrency evidence, not a
live IRQ/ring-buffer workload or ordering proof. **WK gain remains pending.**

The first guest lost BusyBox's executable mode and panicked before loading;
its console is retained. Corrected transport, all compiler commands, complete
verifier logs and both execution streams remain compressed. Earlier host
build/refusal attempts are recorded separately in `attempt-notes.json.gz`.
