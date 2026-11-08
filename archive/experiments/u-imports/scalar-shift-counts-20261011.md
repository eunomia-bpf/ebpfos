# Pure scalar shift-count boundaries

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Extract a same-block pure shift-count slice with one scalar input into an independently verified global scalar helper | **1 focused original:** `int_sqrt`. Containing WK run pending. | **4,446/4,446** canonical source results match original Linux IR in a separate stock KVM guest; all five input/guard words remain unchanged. |

Canonical LLVM 18.1.3 source, fixture-free L1 `3fde97bea`, image
`2cb639d4f871`. Baseline rejects at **1,000,001** processed instructions;
integrated source and helper independently verify in **14,597**, with
**75 loaded instructions** versus 70. Execution uses the existing generic
scalar driver, unrestricted scalar arguments and an ordinary BPF syscall
program; no source checks, branch freezing, loop truncation, pointer facts
or verifier-budget changes. Annotations **0 added / 1 total**. Host generic
controls compare 6,095 values across five functions, retaining volatile
source state; these are diagnostics, not KVM evidence.

The constant two-bit-shift bound alone still rejects; its counter extension
is withdrawn. Diagnostic outline-plus-counter admits but is not landed.
A missing compile unit first broke IR verification. The first execution
adapter omitted the existing subprogram finalizer: optional program BTF
failed EINVAL and static checking exceeded the instruction limit. Both
failures remain; the normalized adapter loads and executes all cases.
The final rebuilt compiler produces the byte-identical loaded object
`b52d6626e9a0c2485be1c6964344b52403ef6b3a304cbff868c49dc92f007e3d`.

Raw: `results/u-radix-shifts-20261011/` (compressed source, compiler recipes,
objects, failed controls and separate guest outputs). [Key CSV](scalar-shift-counts-20261011.csv)
records every differential pair, verdict, 33 paired compiler products and
identities. Only `loop-counts.so` differs; the new pass also enters the shared
recipe before physical subprogram finalization. No own full-image round was
run. WK `175901Z` already includes the four earlier halving gains; this rule
needs its next containing full run. The two remote CPU-offset regressions
remain open, and all-eBPF boot/BusyBox is untested.
