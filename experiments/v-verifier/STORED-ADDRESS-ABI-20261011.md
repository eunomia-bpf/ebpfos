# Stored-address argument ABI

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Full saved-address words use the existing numeric argument ABI; retain logical pointer types and destination checks | Pending WK's next containing full run. Four scoped prototypes lose every unsized pointer: `bpf_dynptr_init`, `__kfifo_init`, `insn_init`, `freader_init_from_file` | 8,192 separate native/eBPF KVM pairs, six output words each, zero differences; representative global independently safe, 56 processed instructions |

WK `052645Z` supplies the 121-function prototype-size cluster. Read-only
screening of WK `081925Z` source finds eight new candidate functions; scoped
compilation checks only those eight. HUF loses one unsized slot but retains
another; both ZSTD bodies and `insn_decode` remain unchanged. No Linux body
was loaded here. All four historical V repairs remain admitted in WK;
the later nullable `is_x86_event` regression remains open.

The generic control uses initialized private output storage and saves opaque
address bits without dereferencing them. LLVM 18.1.3/BPF v3, four-vCPU native
Linux #10 and approved-model eBPF Linux #1 identities are in the
[40-KB key extract](STORED-ADDRESS-ABI-20261011.csv). Host checks pass 25
positive/38 excluded cases plus 14 positive/16 excluded returned views,
logical linking and repeat lowering.

Raw `results/v-stored-address-abi-20261011/` is retained compressed as
`results/v-stored-address-abi-20261011.tar.gz`; digest is in the CSV. It retains
the initial 14-instruction rejection and the old/new plugin-order controls.
Rebuilding both helper consumers fixes the mixed snapshot. The rule adds no
pointer, ownership or write contract; canonical inputs remain in place.

Publication: the exact nine verified V paths landed in concurrent shared-index
commit `e92b14b6a`; its U-only title does not describe this additional scope.
This readback normalizes CSV line endings without changing any result.
