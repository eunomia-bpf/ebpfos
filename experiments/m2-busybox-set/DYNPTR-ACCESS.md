# Adjusted-view access closure join — 2026-10-07

**70/21,462 configured-image functions confirmed closure-complete (0.3262%;
unchanged).** V `3e09d35d` adds a successful caller/object selection for four
already-counted source bodies, increasing successful selections **35→36** and
paired cases **63,552→65,600**, with zero differences. Complete subsystem
admissions / concurrent KVM switches remain **0 / 0**; all-eBPF boot is untested.

## What now passes

Original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`, `bpf_dynptr_adjust` and
`bpf_dynptr_data` remain distinct source bodies in one six-body program with
`dynptr_fixture` and `dynptr_view_driver`. M2 independently loads the exact
producer object in the saved canonical four-vCPU KVM. All six BTF bodies are
present, the complete source/final graph join succeeds, and there is no
external native implementation or unresolved indirect edge in this selection.
Fresh stock verifier statistics:

```text
processed 5542 insns (limit 1000000) max_states_per_insn 10 total_states 408 peak_states 214 mark_read 0
```

Object SHA256:
`728d9438d2a5d7fff5577064df86fbd926dd475bad42abdf64c4ae23cfef398a`.
Canonical source/admission image: `2d3e88d9f`, image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate producer execution image SHA256:
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
its release identifies `48cdc97851709d4851015923566107d7a905c752`, stock
verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
LLVM is 18.1.3. These are two separately identified stock admission/execution
beds, not a claim that current checkout source equals either image.

The private fixture retains the original 64-byte backing and `64-base`
logical extent; it now actually dereferences 448 adjusted one-byte views.
Empty one-past views are observed by identity only. This establishes more
caller-context execution behavior than the earlier identity-only selection;
it does not establish arbitrary public descriptor exports, other dynptr kinds,
shared authority, lifetime or concurrent access.

## Compiler evidence and retained failure

The producer's generic C++ LLVM analysis uses an acyclic disposable private
closure copy, LLVM inlining/SROA and actual source bounds to recover common
scalar facts across every copied load context. The emitted source bodies and
calls remain separate. The affine relation `start <= end <= size` with
`size = 64-base` bounds the adjusted offset by 64; independent bounds permit
79. The tighter range is exposed by identity remainder `%65`, whose value
preservation relies on the proved common source maximum. No runtime guard,
new source bound, larger allocation, native call, verifier change or bytecode
rewrite is introduced by M2. [Producer rule and limitations](../v-verifier/TYPE-CLOSURE-DYNPTR-ACCESS.md).

The full-window coarse-range object remains rejected:

```text
invalid access to map value, value_size=80 off=135 size=1
R0 max value is outside of the allowed memory range
processed 2940 insns (limit 1000000) max_states_per_insn 7 total_states 208 peak_states 131 mark_read 0
```

It adds one composed object/context control **15→16**, not four source-root
rejections. It has 2,048 native cases and no BPF execution. The previous
returned-access rejection also remains historical evidence; successful new
caller/object admission does not erase failed variants. All sixteen recorded
control rows first fail at load.

## Independent state and source review

The separate producer native/BPF four-vCPU logs contain 2,048 matching case
records and forty-word states. Writable/read-only groups each have 1,024
cases, covering sixteen initial offsets, sixteen profiles, live/NULL backing
and two byte patterns. M2's [numeric review](range_dynptr_state_review.py)
checks every field and all backing/guard observations, plus actual adjusted
byte values from the fixture's independent backing pattern:

| Observation | Cases / accesses |
| --- | ---: |
| Adjustment success | 704 |
| `-EINVAL` | 1,152 |
| `-ERANGE` | 192 |
| Final non-NULL selected view | 384 |
| Valid empty view | 96 |
| Adjusted one-byte view actually read | 448 |
| Original backing byte observations | 131,072 |

Zero numeric state differences. The review's default identity-only arm still
matches the earlier archived 2,048-case fixture; it does not reinterpret those
old records as dereferences. Modes are fixture groups, not source-body counts.

M2 also rebuilds the recorded C++ extractor and replays original source
selection against saved canonical linked IR and raw BTF. Selected original
`closure.bc`, fixture `types.h` and `source-closure.tsv` reproduce exactly.
The current persistent `vmlinux` discrepancy remains; no new ELF denominator
or image is pinned. The projection checks source extraction and declarations,
not a theorem about the producer's scalar-range compiler. Producer host
regressions are recorded in its archive; this join's new execution is fresh
canonical admission, using the archived paired execution for differential results.

## Coverage and switching

[IDIOMS.md](IDIOMS.md) and [MILESTONE.md](MILESTONE.md) join the new selection.
No function newly qualifies, no generic idiom is declared handled, and no
candidate subsystem becomes complete. Conditional closure-coverage tables,
smallest-deficit ranking, partition numbers and pipe recommendation remain
unchanged. The [wait-handover argument](../../docs/idioms/wait-handover.md) remains
conditional host evidence, with ten open original wait/wakeup closures and
no compiled wait/restart/handover runtime. The requested real subsystem
migration-and-back test still needs the complete admitted subsystem and
compiled discovery/drain/migration/publication/inverse/independent-handover closures.

Reproduce the access-state review with `v-native-kvm.log` and `v-bpf-kvm.log`
in the selected raw directory:

```sh
python3 experiments/m2-busybox-set/range_dynptr_state_review.py \
  --raw results/<review> --dynptr-only --dynptr-access
```

Producer raw: `results/v-dynptr-full-access-20261007.tar.gz`;
coarse-range control: `results/v-dynptr-full-access-20261007-control.tar.gz`.
M2 raw: `results/m2-dynptr-access-round-20261007.tar.gz`, retaining exact objects,
fresh canonical load logs, paired serial logs, source/BTF selected projection,
numeric review and regenerated closure reports. Every compressed payload is
read back and hash-compared before removing own expanded output. Canonical
large IR and images stay at their pinned locations; producer inputs are kept.
Removed Python: **0/82**.
