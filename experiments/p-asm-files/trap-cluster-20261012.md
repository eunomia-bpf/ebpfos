# TRAP family readback, 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing exact terminal UD2 | Pending WK. All 317 former TRAP failures clear that refusal; 306 emit BPF. | Reused [UD2 family](terminal-trap-20261012.md): 16 separate-native/L1 KVM pairs, zero differences. |
| Linked exception dependency records | Unmeasured; all 306 objects retain `asm_exc_invalid_op` and `exc_invalid_op`. | No instruction change; ten host dependency methods pass. |

This single scoped compiler check uses WK `032234`'s recorded recipe and
non-P plugins, P's verified plugins and fixture-free image `5595d6a577075294`.
All 317 source hashes match WK. LLVM 18.1.3; no guest load or execution.
Eleven next failures: CLI/STI (3), control-register write (1), LIDT (1),
PUSH (1), protected CALL (1), stack arguments (1), stack size (3).

The linked-record baseline rejected a NUL terminator as a handler-name byte;
the repaired reader preserves separate records and alignment. The first test
construction error is retained. `handle_bug` still needs the exception-frame
IRQ contract; compiled hardware entry/return remains open. MSR recovery
already compiles; APIC's current dispatch targets use MMIO.

Raw `results/p-trap-cluster-20261012/`, compressed after publication as
`results/p-trap-cluster-20261012.tar.gz`; [key CSV](trap-cluster-20261012.csv).
Compression diagnostics: `results/p-trap-cluster-20261012-compression.json.gz`;
one streamed archive traversal verifies all 3,477 files before raw removal.
