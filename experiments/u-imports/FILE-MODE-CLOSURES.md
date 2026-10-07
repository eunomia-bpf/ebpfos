# Private file-mode closures — 2026-10-07

Three original configured Linux bodies compile together, pass the stock
verifier and run in a private compiled caller context. Each has a complete
singleton source closure; the generic-file-open checks in `shmem_file_open`
were already inlined by the original LTO build and remain intact.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `nonseekable_open` | 1 | 1 | 1 |
| `stream_open` | 1 | 1 | 1 |
| `shmem_file_open` | 1 | 1 | 1 |

The existing private-write design keeps the original four-byte stores to
`file.f_mode` (offset 4), masks, branches and prototypes. The write report
contains three exact source records. It grants no shared write permission,
lock state, lifetime or ownership. Static subprogram verification follows
the compiled fixture's real writable allocation.

The C++ fixture declaration builder now selects read-only pointer argument
layouts from their exact source BTF prototypes too. Previously only write
arguments selected a layout, so the read-only inode fell back to an ambiguous
tag name. Arguments unused by the IR do not select or conflict with an
accessed layout; actually used read/write parameters with different layouts
still fail. Typedef chains retain their exact source identity. This changes
fixture declarations only: no read, store, branch, pointer or executable
instruction is replaced. It introduces no native argument-access helper.

The compiled driver constructs private source-layout objects: a 504-byte
inode and 168-byte file, with size/offset assertions. It applies all three
source exports in two orders. Sixteen initial mode patterns, eight nonnegative
inode sizes, presence/absence of `O_LARGEFILE` and two guard patterns yield
**1,024 paired cases with zero differences** in separate native/eBPF
four-vCPU KVM guests. Native execution independently checks the expected
mode after every operation and the original `-EOVERFLOW` return. In particular,
the source `FMODE_CAN_ODIRECT` store still occurs on that failure path.
File flags, position, inode size, every other object byte and surrounding
guards remain unchanged. Nonzero file positions and arbitrary mode patterns
are source behavior diagnostics, not valid live stream-file construction.

The exact object also passes fresh stock admission in the canonical
four-vCPU guest: **7,467 analyzed instructions**, unchanged **1,000,000**
limit; max states 4 / total 137 / peak 130. Actual loaded kernel BTF records
all three original bodies and the driver: **four JIT subprograms, 1,036
JIT bytes**. No external source implementation or native import is present.
The loader's `functions=2` denotes operation orders, not source bodies.

Source/config/saved raw BTF are canonical Linux `2d3e88d9f` / LLVM18.1.3.
Paired execution uses separately identified `e5604910b` with NET/test-run;
canonical admission uses its original NET=n image. The overwritten canonical
ELF is not used. Kernel remains clean; verifier semantics and limits unchanged.

All **68 host write-contract controls** pass (62 existing plus six fixture
layout controls). These exercise exact read-only layout selection, unused
parameter exclusion, typedefs, conflicting read/read and read/write layouts,
and ambiguous unknown prototypes. Replaying the prior inode analysis produces
byte-identical closure bitcode and declarations. ELF/entrypoint checks,
the 100,000-call runtime reference model and **164 current M2 host tests** pass.
Initial ambiguous-name and unused-parameter conflicts are retained in raw
output. Removed Python producer presence remains **0/82**.

Distinct U pilots move **23→26 compiled/admitted/running (+3 each)**.
The latest independently committed M2 headline is **40/21,462**; these three
bodies await its independent join. `shmem_file_open` has eight events in the
historical BusyBox trace; that does not prove its live workload calling context.
Full subsystem/switching admissions remain zero, all-eBPF boot untested.
Shared authority, locking, ownership and file lifecycle remain open. Twelve
foreign dirty transitional performance recipes are preserved under the shared
git rule; this pilot does not complete their removal.

Raw: `results/u-file-mode-closures-20261007.tar.gz`, with commands, identities,
write sets, actual admitted BTF membership, canonical verifier output, both
execution logs, initial failures and host controls. Large IR/objects stay in
`.build/u-file-mode-closures/`; existing kernel images are reused.

```sh
python3 experiments/u-imports/run-write-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --pilot filemodes --build .build/u-file-mode-closures \
  --results results/u-file-mode-closures-20261007/final
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-file-mode-closures/write-contract
```
