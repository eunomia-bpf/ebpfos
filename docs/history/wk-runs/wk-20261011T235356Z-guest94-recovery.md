# Guest-memory panic and recovered measurements

Raw: `results/wk-20261011T235356Z/guest94-recovery/`, with original KVM outputs under the parent’s `kvm/`. [CSV extract](wk-20261011T235356Z-guest94-recovery.csv).

Initial batch 94 booted with four CPUs and 4,096 MB, then a loader received signal 9 and Linux panicked with `System is deadlocked on memory`. Its serial contains no completed result handshake or triplets. This is a guest resource/transport failure, not a verifier rejection or a host Workspace OOM. The serial alone does not establish which allocation exhausted memory.

The sole controller automatically retried the 128 missing loads in individual guests. The readback parses all 128 complete JSON/verifier/libbpf triplets and their completed serials: every retry uses KVM, the same kernel, four CPUs and 4,096 MB. Ninety-six records stop at libbpf open and 32 reach load; those phases alone do not establish own-body admission. No verifier budget or guest configuration changed. The completed full audit subsequently records **17,650 compiled / 3,015 own-body admitted / 2,782 closure-complete**, with all 17,869 expected load records recovered.

The observer makes zero compiler or KVM calls. Its first attempt tried to append a pending-phase note after the automatic publisher had already replaced that note with the completed report; the assertion stopped before editing STATUS. The original observer and failure log remain as `observer.initial.*.gz`. The corrected readback retains the completed report and derives completion from the actual audit. Compressed observer, original panic serial, retry measurement projection, progress and report snapshots, and the 15,465-byte CSV retain both attempts. No payload was deleted by this observer.
