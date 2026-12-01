# Shared source context annotations survive diagnostic configuration

Question: do shared acquire, release and conditional-acquire duties survive
when kernel context warnings are disabled, without changing executable code
or being confused with exclusive ownership?

The source header retained exclusive BTF annotations but dropped their shared
counterparts outside warning analysis. Linux RCU source APIs use those shared
forms. A focused regression therefore lost the shared acquisition effect and
left the source closure unresolved.

Setup: [config.json](config.json) records Clang/LLVM 18, the kernel source
header, the rebuilt existing source plugin and the retained Linux KVM image.
The common declaration fixture now runs with both exclusive and shared forms
from the actual kernel header. It derives requirements, exclusions and body
effects through the existing source join. External primitive declarations
remain Native trust premises.

The kernel header now emits distinct shared BTF tags in both annotation
modes. The existing source-effect reader normalizes their operation while
retaining shared mode. Semantic Clang attributes take precedence over their
BTF copies, avoiding duplicate effects. Conditional acquisition retains its
return-path obligation. This is generic annotation retention, not a list of
RCU functions or new verifier permissions.

| Focused check | Result |
| --- | --- |
| Old warning-disabled shared acquisition | Source effect lost; regression reproduced |
| Shared acquire/release annotations with warnings disabled | Retained with shared mode |
| Semantic attributes plus BTF copies | Single recorded effect with shared mode |
| Shared conditional-acquire annotation | Retained; return-path binding unresolved |
| Balanced exclusive and shared RCU source callers | Accepted by existing context checker |
| Original entry lacking the required scope | Rejected |
| Empty bodies promising ownership or an exclusion violated by the caller | Unresolved |
| Plain versus observed LLVM bodies, and tags enabled versus suppressed | Unchanged |
| Focused source/context unit and generated-certificate KVM controls | Pass |

[Results](results.csv) records raw evidence under
`results/verifier-f8-shared/`. Reusable inputs, the preceding header and guest
checkers stay in `/workspaces/VERIFIER-inputs/build/f8-shared-inputs`.

Limits: the source context summary records held/not-held obligations; a shared
annotation grants no exclusive write authority and does not establish all
nested reader or lifetime behavior. Conditional ownership and arbitrary
resource aliases remain obligations. The guest image predates this
annotation-only header change; KVM executes the unchanged C metadata checker
on certificates produced from the changed source header. It executes no
source function or BPF body, and no new kernel-image boot is claimed. No
verifier rule or ordinary call path changes. Complete physical IRQ, reference
and lifetime derivation, and MEASURE's program-context parity remain open.
The maintainer owns the hourly full suite; this workstream ran focused tests only.

Conclusion: shared source duties now survive diagnostic configuration and
reach the existing context checker without duplicate effects or executable
changes. Focused controls preserve rejection of missing scope.
