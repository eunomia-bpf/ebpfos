# Core nofault-copy handoff

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing late-output register binding (`d0e409c99`); retain the incoming address on exception recovery | Unmeasured: WK `210138` emits the standalone copy at 91 instructions, but linked preparation stops at GS-relative current-task storage (U). Both real callees admit | Existing 8,192 separate-native/eBPF pairs across four bounded load widths, zero differences; actual faults untested |
| Correct stale fault-store controls: late outputs accept, early-clobber outputs retain refusal | No product rule change; four host methods pass | No new execution |
| Source-ABI screen: preserve the existing readable-range obligation | No rule shipped: read footprints cannot size an advancing `const void *` input | No new execution; existing bounded-reader controls inspected |

The October 12 checkpoint supersedes the earlier CPU preparation stop: [U's pushed initializer repair/CSV](../u-imports/cpu-initializer-witnesses-20261012.md) opens the real three-function link (125 load instructions), then rejects `arg#0 reference type('UNKNOWN ') size cannot be determined: -22`, five processed instructions, **own body not checked**. This is U's scoped KVM evidence, not a new V load or a containing WK gain. Global memory formals derive fixed size from BTF in `kernel/kernel/bpf/btf.c`; a runtime length argument does not size this void destination. The already-recorded advancing source-range obligation remains independent.

The existing single-MOV KOperation supplies value and fault status. Source recovery retains the old register's low bits; 64/32/16-bit copy fault paths store those bits, while the byte fault path skips its store. Typed source footprints remain 1/2/4/8 bytes; this supplies no arbitrary-address authority. Standalone BTF still has a void destination and const-void source; their complete call ABI remains open. U owns current-task/pagefault binding.

The source-only follow-up checks [KOperation reader controls](../../tools/componentizer/test_btf_koperation_readers.py), [memory metadata](../../tools/componentizer/plan/koperation_result.h), and [the proof service](../../kernel/kernel/ebpfos/fault_loads.c). The controls deliberately retain the bounded pointee and decline void-input promotion: `arg:untrusted` would supply a zero-byte range, insufficient for the MOV proof. Fault-address observations additionally lack the [complete scalar output slot](../../tools/componentizer/idioms/numeric_address_uses.h) required by the existing numeric-use profile. These are independent ABI obligations after U's GS binding, not observed caller verifier rejections. No extent, annotation, new contract or results directory was added.

A narrow fast-path variant also emits 91 instructions but changes executable bytes. It is withheld without an admission or execution gain. Initial stale assertions and corrected direct/PHI, tied/untied and early-clobber controls remain raw. No independent load or whole-image run was launched.

Raw: `results/v-nofault-hub-20261011/raw.tar.gz`; [48-row CSV](NOFAULT-HUB-20261011.csv). Scoped original-function checks use LLVM 18.1.3 and WK `210138` frozen stages, canonical assets in place. The differential is the already published [late-output control](LATE-OUTPUT-ABI-20261011.md).
