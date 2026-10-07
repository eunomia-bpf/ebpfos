# Bitmap ranges and descriptor views — M2 join, 2026-10-07

**63→67 configured-image functions confirmed in scoped closure tests
(67/21,462, 0.3122%).** U `e6e5b863` contributes `__bitmap_set` and
`__bitmap_clear`; V `3fd8653c` contributes `bpf_dynptr_adjust` and
`bpf_dynptr_data`. V's repeated constructor and read-only setter are
deduplicated. Thirty-four selections now retain 62,528 native/BPF paired
cases, zero differences. Independent leaf proofs establish no untested caller,
general idiom coverage or complete BusyBox subsystem.

## Source and same-program admission

M2 repeats both exact-object loads on the saved canonical image in fresh
four-vCPU KVM. Every selected source root remains a named verified body in its
reachable driver program. The existing `closure_evidence.join` is unchanged:
whole source/final graphs, actual loaded bodies, no external source dependency,
complete paired input groups and state observations are still required.

| Selection | Named source bodies | New unique bodies | Analyzed instructions | States: max / total / peak | Paired cases |
| --- | ---: | ---: | ---: | --- | ---: |
| Bitmap ranges | 2 | 2 | 1,153 | 2 / 60 / 60 | 1,024 |
| LOCAL descriptor views | 4 | 2 | 5,712 | 10 / 405 / 194 | 2,048 |

Both stock verifier limits remain 1,000,000. M2 performs admission-only
replays; paired execution is the producer's recorded separate native/BPF KVM
execution. There is no new differential execution or concurrent switching run.

U's original two-leaf extraction from pinned IR reproduces its retained source
bitcode exactly; source and final graphs also match byte-for-byte. The retained
object was absent at review time. Replaying recorded `llc-18 -mtriple=bpf
-mcpu=v3 -filetype=obj` on its hash-matching final bitcode reproduces the exact
recorded object hash, which M2 then loads. No producer path is rewritten.

V's archived C++ LLVM/libbpf extractor is rebuilt and replayed against pinned
IR and saved raw BTF. Selected source bitcode, declarations (including the
recorded enum selection) and source graph reproduce byte-for-byte. The report
replay now retains generic `--enum` selections rather than refusing them; this
changes no product compiler or source body. The replaced canonical `vmlinux`
is not used for source layout projection or a fresh denominator.

## Reported states and limits

`range_dynptr_state_review.py` independently checks every bounded fixture state
against its numeric contract as well as native/BPF equality.

- Bitmap ranges: two call orders, 128 starting offsets, 65 lengths, 760 word
  crossings and four exact end-boundary cases. All 32 words per case match:
  intermediate/final values, original words, untouched spare buffer, guards
  and inputs. The report uses a whole 256-bit slice mask, not a replay of the
  source's advancing pointer/word loop. Arbitrary signed lengths, shared
  synchronization, ownership and independent public exports remain unproven.
- Descriptor views: 2,048 forty-word states match, with 704 successful
  adjustments, 1,152 `-EINVAL` and 192 `-ERANGE`. There are 384 non-NULL views
  before and after adjustment, 96 valid empty views and 448 final one-byte
  query identities. All 131,072 backing-byte observations match. The original
  full-width stored pointer is loaded and its original backing byte is read;
  adjusted returned views are observed by identity only. Descriptor API flags
  establish no general memory write authority or other dynptr kind/lifetime.

The actual returned-view dereference remains one rejected composed fixture:

```text
R0 unbounded memory access, make sure to bounds check any such access
processed 3072 insns (limit 1000000) max_states_per_insn 7 total_states 204 peak_states 128 mark_read 0
```

The recorded native arm completes 2,048 inputs; the BPF arm has no admission
or execution. This is one program context, not four function-wide rejections.
Its descriptor offset's upper-half scalar reload loses the access relation;
no runtime guard, verifier relaxation or replacement algorithm is credited.
The ledger now has twelve rejected contexts, all first failing at load.

## Closure-wide update and switching

[IDIOMS.md](IDIOMS.md) and [MILESTONE.md](MILESTONE.md) are regenerated from
recorded original censuses and the new same-program joins. Conditional coverage
is unchanged: 5,927 closed direct graphs, 2,670 idiom-free but unverified;
generic field-write handling would cover 518 more observed closure idiom sets,
then globals/unknown loop bounds/per-CPU another 1,176. No such general design
is inferred from these private pilots. Legacy first-failure association remains
339/367 (92.4%), 28 mismatches and 438 unclassified; it is not a fresh cohort run.

The pipe envelope contains eighteen scoped admitted members, tmpfs seventeen,
ramfs and tty sixteen; these are not candidate-entry context proofs. Pipes
remains the smallest measured lifecycle envelope (3,066 names with known MC
dependencies), not an established smallest complete closure. Partition and
[scheduling-call continuation census](WAIT-CONTINUATIONS.md) are unchanged.
Complete subsystem admissions/concurrent KVM switches: **0/0**. Compiled
discovery, references/migration, drain, synchronized publication, effect inverses
and independent handover closures remain missing. All-eBPF boot is untested.

## Identities and retained raw evidence

Canonical: `/workspaces/canonical/20261006-2d3e88d9f/`; source Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM18.1.3. IR, raw BTF, image
and config match their published hashes. Stock verifier source SHA:
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
U execution image is `171cf5a0…` (Linux `e5604910b`); V is `7ed99443…`
(release `48cdc97851709d4851015923566107d7a905c752`). The M2 admission image
is the saved canonical `b068d04e…`. They are not interchangeable execution beds.

| Artifact | SHA-256 |
| --- | --- |
| U loaded object | `7cf6c5d78df2f82a72bdc8731ee72a56d5ac26315fa743a0037eec97b45f8437` |
| V loaded object | `0213bf8b6ae6e41303fff06a289fdcaa93f5cf5c799abfc83e7864df89161092` |
| U producer archive | `9e313fbafa857c996f365f2d2f5ed95f0474ba9ff97a9a6f317611fc369dd3f0` |
| V producer archive | `b0cede58f54ff93d956d8d4e1ba33d4cfc16256ef3879cb75a1274e926d2e4be` |
| V returned-access control archive | `56ef5c6b82530354fa76f6b36949f1f382ab7102fd67135acb1e385317ef6bb6` |

Raw: `results/m2-range-dynptr-round-20261007.tar.gz`, including exact loaded
objects, KVM/verifier logs, source replays, paired logs, state review, unchanged
join results and refreshed reports. Twenty focused host controls pass (six
projection / fourteen evidence-join controls). Expanded own results are removed
only after each compressed payload is read back and hash-checked. Removed
product Python generators: **0/82 reappeared**.
