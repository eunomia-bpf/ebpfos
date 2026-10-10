# RCU protection does not freeze a parent field

A saved pointer and a fresh field load can name different live objects inside
the same RCU-protected read. Retaining lifetime protection does not establish
that reloading preserves the source's chosen object.

On 2026-10-10 PX3 ran the
[native parent-replacement prototype](../../experiments/proto/rcu-parent-reload/README.md)
in one four-vCPU KVM guest. CPU 0 saved generation 1; CPU 1 published
generation 2 and queued the old parent's RCU callback before acknowledging
the reader. In all 128 replacement trials, the saved pointer retained its
generation-1 payload while a new load selected generation 2. All 128 stable
controls selected generation 1 twice. Half of each set ran in actual hard
timer interrupts, with IRQs disabled. Half ended a nested local RCU scope
after saving the pointer, while keeping an outer scope active.

No protected reader observed retirement of its saved object, and no callback
observed the reader's inside flag. All 256 trials retained their IRQ and
preemption boundary state and completed without handshake timeouts. Raw:
`results/px3-rcu-parent-reload-20261010-01/`; the linked README is the committed
analysis and its adjacent [CSV](../../experiments/proto/rcu-parent-reload/measurements.csv)
contains every case, result and guest exit. Linux was the existing native
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image; the module used GCC 13.3.0.

The [earlier compiled qualifier control](rcu-pointer-qualifier-after-unlock.md)
showed that ending a local scope revoked the saved pointer's qualifier for a
typed helper, while a fresh field load admitted. Its parents stayed stable.
This new native result demonstrates why the accepted fresh load cannot
automatically repair that rejected use: it can change the object and value
that unmodified Linux source intended to retain. No verifier was invoked in
the replacement experiment; it supplies a semantic counterexample, not a
new qualifier rule or admission result.

Keeping the original value and an appropriate protection scope preserves the
observed object choice. Taking another field load requires source permission
to observe a new parent. The measured fixture does not establish arbitrary
task-parent updates, an entire replacement protocol, NMI/sleepable safety or
a general reclamation proof. [Design P4/P5/P7](../design.md) owns source
semantics, replacement and contexts; [AGENTS.md](../../AGENTS.md) owns honest
execution evidence. This lesson adds no product rule or verifier extension.
