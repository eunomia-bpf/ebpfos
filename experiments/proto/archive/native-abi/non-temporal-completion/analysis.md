# Completion publication after non-temporal page stores

**Question.** On x86, does a release-published completion flag make preceding
MOVNTI page stores visible to another CPU? Does `smp_wmb()` suffice, or does
the native `wmb()` / SFENCE change the measured outcome?

**Setup.** One native module in a four-vCPU, 512 MiB Linux KVM guest. Four
pinned kernel threads start each trial together. CPU 0 writes eight 64-bit
words in distinct 64-byte lines of one allocated, normally cached page, then
release-publishes a separate flag. CPU 1 acquire-loads the flag and reads all
eight words before acknowledging consumption. CPUs 2 and 3 each perform
32 background atomic increments. The native coordinator resets state between
trials, outside the store/publication sequence. Three batches run 10,000
trials per variant. No call, clock read or locked operation intervenes between
the tested stores and completion publication.

The writer drains stores with SFENCE only **after** the reader captures its
result in the unfenced variants. That drain and the four-worker join protect
the next reset. A reversed control publishes first, waits for the reader to
finish, then writes the page. The page stays allocated until every worker exits.

**Measured result.** All 150,000 trials / 1,200,000 word observations meet
their stated contracts:

| Writer sequence | Trials | Flag observed with at least one zero word | Zero words observed |
|---|---:|---:|---:|
| Ordinary stores → release flag | 30,000 | 0 | 0 |
| MOVNTI → release flag | 30,000 | 29,972 | 239,405 |
| MOVNTI → `smp_wmb()` → release flag | 30,000 | 29,958 | 239,340 |
| MOVNTI → `wmb()` / SFENCE → release flag | 30,000 | 0 | 0 |
| Flag → completed reader → MOVNTI | 30,000 | 30,000 | 240,000 |

Every nonzero observed word matches its trial's generation. There are zero
unexpected values, worker timeouts, CPU-binding errors or IRQ/preemption
boundary changes. Background increments total 9,600,000. The raw disassembly
retains 64-bit MOVNTI; only mode 3 branches through the pre-publication SFENCE.
The other SFENCE is after consumption, including in the reversed control.
Each batch reports eight initial stale snapshots where applicable. Batch
durations include coordination/scheduling and are not instruction costs;
the console's startup clock notice is retained.

**What it teaches.** The earlier ordinary-store x86 publication control could
not distinguish added barriers. This native streaming-store control does:
observing a release flag leaves preceding MOVNTI writes outstanding in the
unfenced cases. In these pinned Linux headers, `smp_wmb()` and store-release
use compiler ordering, while `wmb()` emits SFENCE. The instruction distinction
is consistent with Intel's documented weak ordering of non-temporal stores
and fence requirement. [Intel MOVNTI contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf).
Preserve the source's store kind and hardware fence before interpreting its
completion flag; an ordinary-store result does not cover streaming stores.

This native-only prototype invokes no BPF verifier or JIT. It changes no PTE,
performs no invalidation, and measures no DMA, device/persistent-memory
completion, reclamation, BPF admission or general memory-model proof. It does
not establish the minimum barrier for an actual remote shootdown.

**Identity, raw and extraction.** Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built October 3
23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; native module GCC 13.3.0; QEMU 8.2.2,
`-enable-kvm -cpu host -smp 4`. Existing image/build tools are read in place
at `.build/kvm-test-kernel-x86_64/`. Module source headers are from
`b809cfaaf37b`, with the image's configuration and private generated headers.
No canonical IR, BTF or image is copied; only this module is built.

Raw: [results/px3-non-temporal-completion-20261010-01/](../../../../../results/px3-non-temporal-completion-20261010-01).
Guest exit was zero. The host archive decoder initially failed with
`Incorrect padding`: one exact `[   10.108645] reboot: Power down` notice
interrupted a base64 line. Removing just that insertion recovers the complete
archive with its gzip checksum passing. Original compressed console, recovered
archive, recovery record, module/disassembly, configuration, header archive
and build/KVM commands remain retained. No guest was rerun or record dropped.
The adjacent [measurements.csv](measurements.csv), 91 data rows / 9,036 bytes,
contains 15 batches, 72 samples, result, exit, original decoder error and recovery.
This README analyzes the sole run, including its transport failure.

Run: `python3 experiments/proto/archive/native-abi/non-temporal-completion/run.py --out results/<new-run>`.
Recover/extract the retained run without execution using `--extract-only`.
No whole-image BPF batch is run. [Lesson](../../../../../archive/lessons/non-temporal-stores-before-completion.md).
