# Scheduler bindings on the complete native image

Scheduler **213/827 linked in place**, unchanged: core85/331, fair16/87,
rt5/42, deadline15/76. [Baseline files](baseline-files.csv).

Raw: `results/sch-native-link-20261016-01/`. Append the already tested RT
cold entry linker object to P's frozen native machine aggregate. Retain the
existing initializer ordering and add its initializer last. The ordinary native
image linker rebuilds BTF, registered native bindings and the boot image.
No native kernel body is recompiled; no verifier, budget or kernel source changes.
This image contains the previously missing CPU-instance getters and registers
7,369 native IDs successfully in the guest.

Rebind all255 existing functions (RT's smaller254 bodies plus SCH's counter)
and their owner rows to the new image. All255 pass entry ABI checks. Three
owned four-vCPU/2GB KVM boots run a separate native oracle, activation and forced
workload failure. Both switching arms admit/link255 together, restore255, and
report zero load, cold-link or controller failures. The positive workload passes;
the injected workload fails as intended. [Arms](baseline-arms.csv).
This preserves213 scheduler and42 other bindings; it adds none yet.
Individual source hits, state/return equivalence and per-call costs remain
unmeasured. Linux7.1.8 build6, LLVM/Clang/LLD18.1.3, BPFv4; the historical
2,048-subprogram cap remains unchanged.

The raw directory retains the execution ELF/boot image,255 stable artifact
triples and `baseline-stable.json.gz`. Build/setup failures are retained:
absolute archive handling in the initializer-order script, an attempted
system-header lookup during source capture, and a compiler build log mistakenly
used as a plugin. None receives execution or admission credit. Source is frozen
from a committed compiler tree before building. Core's unresolved functions are
replayed first against this image; remaining files follow in source-size order.

P/RT can use this combined image and the rebound255-function snapshot. U/V/SC
retain all current pointer, storage, ABI and dispatch obligations.
