# Original CR4 read boundary

Raw: `results/p-native-cr4-diff-20261012/` (compressed, retained).
[Paired CSV](native-cr4-differential-20261012.csv): 4,096 rows, 564,485 bytes.
[Run counts and identities](native-cr4-differential-20261012-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Import the retained original `native_read_cr4` with the actual image prototype | 0; diagnostic caller only | 4,096/4,096 pairs match across four CPU affinities, including full-width return, complement, shifts and addition |
| Owned, bounded shared family transport requests power-off and always cleans up | 0 | Both KVM guests complete and are reclaimed in 9.572/10.039 seconds; independent timeout remains 240 seconds |

Two separate four-vCPU/1-GB guests reuse SC's existing thirteen-entry image,
Linux 7.1.8 #6, kernel `4de928bd5`; no image or canonical input was copied or
built. The oracle uses BPF only as transport to the existing native C service
`bpf_ebpfos_x86_read_cr4`, whose body calls Linux's original `native_read_cr4`.
The candidate imports the separately retained original header function through
the checked NativeSet pass. Both diagnostic callers admit at 25 instructions
and 124 JIT bytes. Every observed CR4 value is 3,475,120. Original Linux callers,
CR4 writes, other machine configurations and BusyBox execution are untested;
this checks the call boundary, not independent implementations of CR4 semantics.
SC's [original caller loads](../sc-static-calls/NATIVE-INLINE-CR4-20261012.md)
and WK's whole-image counts remain separate.

Initial diagnostic codegen failed on LLVM 18 `FENTRY_CALL` despite
`__no_profile`; removing native entry-instrumentation flags from the diagnostic
source recipe fixes it. Extraction also needs the defined output global as an
explicit root. Failed IR/logs and exact build/run scripts remain compressed.
Both guests request power-off; this image halts instead, so the existing owned
launcher reclaims them. The shared transport now also cleans up on exceptions.
Eight existing host lifecycle checks pass, with no surviving differential guest.
The [prior harness audit](../p-inline-asm/guest-legacy-20261012.md) still names
91 prototype launch gaps for the coordinator; no additional orphan is observed.
