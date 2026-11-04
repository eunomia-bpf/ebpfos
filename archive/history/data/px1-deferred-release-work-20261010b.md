# px1-deferred-release-work-20261010b

Raw: `results/px1-deferred-release-work-20261010b`. Date, storage and raw availability: [inventory](INDEX.md).

The [deferred-release experiment](../../../experiments/proto/archive/runtime/deferred-release-work/README.md) runs a native module and C++ client in real KVM. Final `fput` invokes a release method that queues work with its own object reference. An ordered queue keeps some work pending, while other work sleeps after entry; flush/cancel and short/long hard-timer holds exercise each state. Saved commands, compiler/QEMU identity, console and summary define the inputs.

The CSV preserves initial, held and joined reference/callback/work state, syscall and operation times, and the final client/result assertions. The saved client reports pass and the guest exits successfully with balanced object frees and no live objects. Release can finish while its newly queued work still owns a reference. Pending cancellation skips the work body, while cancelling running work waits for completion; flushing runs the body. After joining, the work is inactive but its callback address remains stored. A console printk interrupts one case line; the original extract preserves those fragments, and the experiment extract supplies the reconstructed case fields.

This establishes native lifetime and cancellation observations for the resident fixture. It supplies no BPF compilation/admission, unloaded callback execution, live component replacement or universal quiescence proof. Timings include deliberate holds and the fixture drain. Current compiled runtime behavior requires separate evidence.

CSV extracts: [px1-deferred-release-work-20261010b.001.csv](px1-deferred-release-work-20261010b.001.csv), [px1-deferred-release-work-20261010b.002.csv](px1-deferred-release-work-20261010b.002.csv), [measurements.csv](../../../experiments/proto/archive/runtime/deferred-release-work/measurements.csv).

Reader inspection version: 9.
Table format revision: 2.
