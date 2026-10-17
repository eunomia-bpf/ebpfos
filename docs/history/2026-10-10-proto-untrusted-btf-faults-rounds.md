# Untrusted btf faults — retained report

Commands retain their original repository working-directory context.

## Original README

# Untrusted BTF reads at unmapped kernel addresses

Question: does an admitted typed field read preserve an exception load's
value and status when the address is genuinely unmapped?

Setup: a native test module allocates one `vmalloc` page, confirms the next
guard page is unmapped with `vmalloc_to_page`, and invokes two stock raw
tracepoint programs. One reads the first 64-bit field of `timespec64` through
stock `bpf_rdonly_cast`; CO-RE supplies the running kernel's type ID and field
offset. The other uses `bpf_probe_read_kernel`. The native comparison is a
single x86 MOV with `EX_TYPE_UACCESS`, initialized destination
`0x1122334455667788`, and a separate fault flag. No verifier or JIT changes.
Ten addresses cover a mapped nonzero word, a mapped zero word, the guard
page, and seven word loads with 1–7 readable bytes before that guard. Each
compiled program receives each address 64 times through the stock entry.

Result: a real four-vCPU x86 KVM guest completed 1,280 compiled calls with
zero deviations from the contracts below; all ten native controls matched.

| Address | Native value / fault flag | Typed field value | Helper value / status |
|---|---|---|---|
| Mapped nonzero | `0xa5a5a5a5a5a5a5a5` / 0 | Same | Same / 0 |
| Mapped zero | 0 / 0 | 0 | 0 / 0 |
| Unmapped guard, seven crossing loads | Initialized sentinel / 1 | 0 | 0 / `-EFAULT` |

The typed component has 36 BPF instructions and 202 JIT bytes; the helper
component has 49 instructions and 240 bytes, including their different
reporting work. These are complete component sizes, not isolated load costs.
The verifier logs `untrusted_ptr_timespec64()` for the cast result and admits
the read. A plain C cast still rejects as `invalid mem access 'scalar'`;
a store through the typed result rejects with `only read is supported`.
Both negative controls return `-EACCES` and are never executed.

What it teaches: stock fault recovery can keep a read safe while losing the
source fault observation. A field value of zero cannot distinguish a valid
zero from this fault. A value-plus-status KOperation needs its own faithful
exception contract; neither replacing it with a field read nor adding the
helper preserves the native initialized destination in this control.
Read admission also does not establish object lifetime or write authority.
This measures scalar 64-bit reads at fixed addresses, not concurrent
reclamation, interrupts, NMI, every pointer class or an eBPF kernel boot.

The first run additionally tried a native NULL load and oopsed at
`native_load+0xf`: SMAP rejects a supervisor access to the user address range
before exception-table lookup. The compiled NULL read was never reached.
The final fixture therefore studies kernel-range addresses. Run 02's guest
passed; its initial report parser expected the word `write` in the store
rejection, whereas the stock message is `only read is supported`. That parser
was corrected and the same saved guest output was reprocessed successfully.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
GCC 13.3 / GNU ld 2.42. Components: Clang 18.1.3, BPF v3; controller:
C++ and libbpf's C API. The image and running BTF were read in place.

Raw: `results/px3-untrusted-btf-faults-20261010-02/` contains compressed
serial, native diagnostics, verifier logs, object and admitted machine bytes,
plus `summary.json` and commands. The failed NULL control is retained under
`results/px3-untrusted-btf-faults-20261010-01/`.
The committed [CSV extract](../../experiments/proto/archive/native-abi/untrusted-btf-faults/measurements.csv) retains both runs' admission
verdicts, component sizes, final native and compiled values, and completion
counts; run 01 is explicitly marked as an incomplete native oops.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/native-abi/untrusted-btf-faults/run.py --out results/px3-btf-fault-repeat
```
