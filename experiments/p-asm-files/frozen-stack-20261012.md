# Frozen stack-register identity

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Follow a frozen aggregate's proved RSP field through the existing identity/escape/CFG checks | WK pending; `copy_siginfo_to_user` newly compiles to **58 instructions**, from a named-register failure | 1,024 native/L1 protected-CALL pairs, zero differences; ten host controls pass |

[Key CSV](frozen-stack-20261012.csv); raw
`results/p-frozen-stack-20261012/`, compressed as the same-name `.tar.gz`
after publication. The paired source hash and all non-P plugins are identical;
only the assembly plugin changes. One actual frozen RSP round trip closes.
Poison/undef fields, escapes, arithmetic and stack changes remain refused.
Other aggregate fields retain their source behavior.

LLVM 18.1.3; native Linux 7.1.8 #10 and fixture-free L1 #17.
The family admits at 99 instructions / 296 JIT bytes. Guests are sequential,
independently bounded and parent-owned, with power-off and host reclamation.
Native CALL faults and compiled exception entry remain untested. Only this
affected original was checked; the preceding complete assembly catalog stays
[46 definitions / 47 aliases / 27 unavailable](df-extraction-20261012.md).
The initial missing test-header build and failed dependent probe are retained.
