# Exception-table loads against an unmapped guard page

Question: what value and status does the faulting-load machine operation
return when its address is genuinely unmapped or crosses into an unmapped
page?

Setup: a test-only native module allocates one `vmalloc` page and uses its
reserved guard page. `vmalloc_to_page` confirms the source page is mapped and
the guard is unmapped. Four-vCPU Linux KVM. Native x86 MOV instructions use
Linux's own `EX_TYPE_UACCESS` exception table, matching the current L1
fault-load instruction semantics. Status starts at one and is cleared only
after the MOV succeeds; value is initialized before the load. No arbitrary
address is fed to BPF, and no verifier change or new KOperation admission is
claimed. This prototype studies the exception substrate, not compiler output.

Result: **56 cases, zero mismatches**. Eight-, 16-, 32- and 64-bit loads at
page offsets 4088–4099 matched readable data or returned value zero/status one
for faults. A separately initialized destination retained
`0x1122334455667788` after an entirely unmapped load, status one: the handler
does not automatically clear an arbitrary destination. Seven 64-bit
`EX_TYPE_ZEROPAD` page-crossing loads returned their 1–7 readable bytes with
zero high bytes. Their interface reports success, including after recovery.
A single 10,000-call batch measured 2.446 ns per mapped load and 1433.989 ns per
unmapped/recovered load. These include native calls and VM timing effects,
not isolated instruction latencies.

What it teaches: zero cannot distinguish a valid zero from a fault; value and
status both matter. The exception-table type is semantic, not decorative.
Type 3 skips the status-clear instruction and preserves the initialized
register; type 20 reconstructs a readable prefix. Zero-padding requires the
first aligned word to be readable, so the test never applies it to a wholly
unmapped first word. A recovery mechanism also does not prove that a
component has authority to read the address: that remains a typed entry and
lifetime problem.

Raw: `results/px3-faulting-load-20261010-01/` (`linux-console.log.gz`,
`build.log.gz`, `summary.json`). Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
No canonical input or image copied.

Reproduce: `python3 archive/experiments/proto/archive/native-abi/faulting-load/run.py --out
results/px3-faulting-load-<unique-run>` (optional `--kernel` needs matching
module build files).
