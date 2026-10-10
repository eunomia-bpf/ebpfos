# Source atomic-access alignment: historical evidence

Raw: `results/p-atomic-access-align-20261009.tar.gz`. Original CSV pages: [p-atomic-access-align-20261009.tar.gz.001.csv](p-atomic-access-align-20261009.tar.gz.001.csv), [p-atomic-access-align-20261009.tar.gz.002.csv](p-atomic-access-align-20261009.tar.gz.002.csv), [p-atomic-access-align-20261009.tar.gz.003.csv](p-atomic-access-align-20261009.tar.gz.003.csv).
[Named table extract](p-atomic-access-align-20261009.tar.gz.schema.csv) preserves every original schema line,
source-defined fields and the previous analysis's technical observations.
[Lane round history](../2026-10-10-p-planner-rounds.md) retains the sequence.
This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Source atomic-access alignment | Not measured; no rule admission credit | Nested saved CMPXCHG64rm/XADD64rm KVM control: 1,024 native/eBPF pairs, zero differences. |

The saved compiler comparison newly lowers 21 assembly sites but records no function leaving nonempty assembly; WK admission delta remains pending. Opcode-only changes include `n_tty_set_termios`, `put_ucounts` and `prepare_kernel_cred`, not stock-admission gains. [Nested guest extract](p-atomic-access-align-20261009.tar.gz.nested-kvm.csv) preserves commands, actual CASE lines and verifier verdicts. An independent comparison of the saved native/BPF CASE payloads agrees with the summary; the producer defines result, untouched flag and four values. These sequential cases are not a concurrency proof. Native execution and canonical stock admission use image b068d04; eBPF execution uses the separately recorded eeb5abc U image. No whole-image runtime coverage follows.
Commands, source/plugin/compiler identities, verifier logs and failed attempts
remain in the original CSV pages. These are historical observations for the
recorded inputs, not a new whole-image result or BusyBox execution. Host
compiler counts and artifact classifications remain diagnostics. Repeated
selected log lines retain occurrence counts and first/last coordinates, not
the ordering of repetitions; no missing execution is inferred.

## Table schema recovery

Both saved tables match the historical source bytes: `e3a8a9736` ownership
rules distinguish owner/pointer/count declarations from `zero owner field`;
`1f8543dc9` expected-ID fixture pairs operation with decimal fixture-image
BTF-function ID. [Consuming source evidence](v-global-address-words-20261009.tar.gz.schema.csv)
defines these fields. Fixture IDs belong to the historical fixture image;
they are not discovery results for the run's guest or today's image. The
removed migration route is not restored.

## Retention

Both table-schema holds are resolved. Raw remains until this analysis and
every linked CSV page are pushed, and the archive is older than a day.
Earlier positional observations are kept; the supplemental extract records
their meaning without rerunning the input.
