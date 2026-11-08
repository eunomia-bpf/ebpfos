# Complete verifier logs recover the LCM admission regression

The actual `lcm` object with its real `gcd` body and five scalar helpers
**admits with all eight global functions** when the complete level-two log
fits. Its original 8-MiB load returns **ENOSPC** with exactly 8,388,607 captured
bytes and no retained LCM success. A 32-MiB diagnostic replay of the identical
ELF/authority retains **8,852,098 bytes**, the LCM success and **22,496 processed
instructions**. Source, image, authority, logging level and verifier limits
are unchanged. The failed load remains a failed load; it is not relabeled.

The C++ measurement loader now reopens the same ELF and authority only after
load-stage ENOSPC with a full log. Buffers grow from 8 through 16/32/64 MiB;
the last size bounds diagnostic memory, not verifier work. Each saturated
attempt retains its own capacity-named JSON/log. The final result reports
capacity, captured bytes and fullness. Genuine rejections remain rejections.
The same-object KVM control demonstrates both outcomes:

| Original | Attempts and final result |
| --- | --- |
| `lcm`, real GCD and all scalar helpers | 8 MiB ENOSPC; **16 MiB admits**, complete 8,852,098-byte log, 296 translated instructions, all eight globals |
| `dma_get_required_mask`, real DMA callee | 8/16 MiB ENOSPC; **32 MiB rejects E2BIG**, complete 22,378,308-byte log, 8,193 jumps / 229,347 processed instructions |

This is one focused load recovery, not a new verifier rule or completed WK
total. No proof budget, bytecode, field permission or source check changes.
Annotations **0 added / 1 total**. The DMA source walks a variable array until
its size-zero sentinel, not a bounded sparse bitmap; its construction/extent
and termination obligations remain open. The rejected DMA program never runs.

The actual canonical LCM/GCD source also executes in separate four-CPU,
1-GiB KVM guests: **4,466/4,466** unsigned LCM values and five unchanged packet
words match native Linux, with independently computed expected values. Both
GCD feature-flag branches use private source-described scalar state. The
source functions and complete callees remain unchanged; a C++ packet adapter
adds observation/input code only. The initial leaf-only adapter refusal is
retained before using that complete-module adapter. No source replacement,
kernel-state modification or native fallback supplies the BPF results.

LLVM 18.1.3; fixture-free L1 **35c68d729**, image `1d1d9af62b94`, BTF
`ed0d10932447`; native Linux separately, image `b068d04e3e74`. Canonical inputs
are used in place; only scoped source units are extracted. No whole-image
batch ran. WK's next run with the new loader must measure admission movement.

Raw: `results/u-bitmap-cpu-regressions-20261012/lcm/`, including every failed
and final attempt, full logs, both execution guests and exact C++/build recipes.
[Small extract](verifier-log-capacity-20261012.csv). The image and object hashes
remain distinct from WK's completed `210138Z` baseline.
