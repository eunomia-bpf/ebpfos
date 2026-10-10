# An early completion wait consumed the final join token

A successful `wait_for_completion_timeout` consumes a completion token. Waiting on the same one-shot completion again can time out after the worker has already finished.

The native sleeping-notifier [diagnostic attempt](../history/data/px1-notifier-sleeping-unregister-20261010c.md) timed out at final joins after the SRCU chain became empty and its callback finished. Its saved source unconditionally waited again for the late caller after an earlier wait had already succeeded. Comparing that retained source with the [corrected attempt](../history/data/px1-notifier-sleeping-unregister-20261010d.md) shows the final join guarded by `!late_returned`. Blocking callers whose early wait timed out still need their final wait; completed SRCU late callers do not consume another token.

The corrected native KVM run completes and preserves a callback that continues to update state while unregister is pending. The timeout therefore diagnoses the harness's completion protocol, not a Linux unregister failure. Source/console coordinates and failed verdicts remain in both run records. No compiled component unload or stock BPF admission was tested.

Using `completion_done` as a snapshot cannot replace a required join, while calling `complete_all` would change the tested protocol. Retaining the earlier wait's result and performing the join only when still needed preserves one-shot completion semantics at small harness effort. [AGENTS.md](../../AGENTS.md) owns honest execution evidence; this lesson adds no product gate or Linux rule.
