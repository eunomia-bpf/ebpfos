# Source compiler barriers and assembly context obligations

Question: can source context facts pass through an empty compiler barrier
without losing ownership, while all assembly placements retain their duties?

The old resource summary cleared ownership for every assembly statement. A
balanced lock path containing `asm volatile("" ::: "memory")` therefore became
unresolved. A focused control also exposed an existing producer omission:
Clang places `asm goto` in the CFG terminator, outside the elements visited by
the producer. The empty-goto resource summary was incorrectly complete. This
was a source-summary error; no unsafe Linux admission or execution is claimed.

Setup: [config.json](config.json) records the retained Linux KVM image,
Clang/LLVM 18 and the existing source producer, summary and C context checker.
Source controls use explicit primitive lock-effect declarations, which remain
Native trust premises. The production plugin retains assembly templates and
clobbers in the original CFG. Empty GNU assembly without operands or branches
and with only memory/condition-code clobbers preserves context state. The same
event handler records assembly statements and terminators. Other assembly
keeps an unresolved effect obligation. This does not select any code tier.

| Focused check | Result |
| --- | --- |
| Old balanced lock path with an empty memory barrier | Resource summary unresolved; regression reproduced |
| Empty assembly terminator before repair | Assembly event omitted; defect reproduced |
| Balanced lock with a barrier locally or through a callee | Accepted by the existing context checker |
| Whitespace-only barrier with condition-code clobber | Accepted |
| Barrier followed by sleeping while the lock is held | Rejected for sleep in atomic context |
| Input/output operands, nonempty assembly and an IRQ-changing assembly branch | Retain unresolved effect obligations |
| Ordinary versus observed executable LLVM bodies | Unchanged |
| Focused source/context tests using the production tools | Pass |
| Generated certificates checked by the actual C checker in KVM | Pass |

[Results](results.csv) retains the raw failed and passing attempts under
`results/verifier-f8-barriers/`. The first preparation lacked a scratch parent;
the first build used the wrong Clang clobber accessor. Both were corrected
before final validation. Reusable source inputs and the guest checker remain
under `/workspaces/VERIFIER-inputs/build/f8-barrier-inputs`.

Limits: this is an execution-context transfer fact, not a cross-CPU ordering
or lifetime proof. No barrier is removed, and no source instruction, verifier
rule or ordinary call path changes. KVM executes the C metadata checker on
source-produced certificates; it does not execute the source lock/sleep or
assembly controls, or a BPF body. IRQ-enabled task variants are selected to
isolate these obligations. Faithful source facts and primitive declarations
remain producer/trust premises. Automatic IRQ-save, reference and lifetime
derivation and MEASURE's matched program-context parity remain open. The
maintainer owns the hourly full suite; this workstream ran focused tests only.

Conclusion: empty compiler barriers now retain resource facts, and assembly
terminators no longer disappear from the context summary. Focused host and
KVM controls preserve rejection of sleeping under a held lock.
