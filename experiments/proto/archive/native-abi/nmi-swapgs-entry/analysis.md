# Real NMI entry while GS names either mapped owner

Question: can an NMI interrupt an IRQ-disabled SWAPGS sequence while saved
privilege still says kernel, and does selecting GS from that privilege reach
the correct per-CPU owner?

Setup: a minimal one-vCPU, native x86 KVM guest maps two self-pointer slots:
kernel slot A at `0x30000`, other slot B at `0x60000`. Both remain mapped.
The guest installs a vector-2 interrupt gate and keeps IRQs disabled. It asks
the host to inject an actual `KVM_NMI` at four boundaries around a SWAPGS pair,
32 repetitions per boundary and selection mode. The host records stopped
RIP, CS, RFLAGS and GS base at every request. The handler's assembly saves
registers, calls a native C++ body and returns through the hardware frame
with `IRETQ`; the interrupted guest checks each delivered count and GS value.
No direct call to the handler body substitutes for NMI delivery.

Mode 0 chooses whether to swap from saved CS privilege. Mode 1 reads the
active GS base with `RDMSR`, swaps when it names B, reads `gs:0`, and swaps
back before returning. This exact two-base predicate is a diagnostic, not a
Linux entry implementation or proposed product runtime check.

Result: one real KVM run injects and delivers **256 NMIs**, with zero unexpected
failures. Every stopped CS is selector 8/CPL 0 and IF is zero. The handlers
also observe saved CPL 0 and disabled IRQs on all calls. Nevertheless, half
the entries interrupt a state whose active GS base names B.

| Injection boundary | Active base | NMIs per mode | Wrong reads, saved-CPL mode | Wrong reads, active-base mode |
|---|---|---:|---:|---:|
| Before first SWAPGS | A | 32 | 0 | 0 |
| After first SWAPGS | B | 32 | 32 | 0 |
| Before restoring SWAPGS | B | 32 | 32 | 0 |
| After restoring SWAPGS | A | 32 | 0 | 0 |

Saved-CPL selection performs no handler swaps and reads the wrong, still
mapped owner on 64 of its 128 entries. Active-base selection performs 64
paired handler swaps and reads A on all 128 entries. Both modes restore the
interrupted GS base on all entries, so the outer pair completes and final GS
is A. Every delivery, stage, restoration and IRQ/CPL counter check passes.
The negative reads are deliberate measured errors; `failures=0` means the
observed behavior matches each control's expected result. Raw
`expected_wrong_owner=64` sums those observed negative reads.

What it teaches: CLI does not exclude NMI entry, and a saved kernel privilege
level does not establish active GS ownership inside an interrupted sequence.
A wrong-owner read can remain in bounds and return plausible mapped data.
Entry compilation must preserve owner selection and restore the state the
interrupted sequence expects; an unconditional extra swap would likewise
change that state. See the [lesson](../../../../../archive/lessons/gs-and-nmi-entry-state.md#nmi-interrupted-gs-owner).

Scope: native C++/assembly only, Clang 18.1.3, KVM API 12, host Linux
`6.8.0-124-generic` #124-Ubuntu. No Linux guest image, BPF verifier/JIT, custom
JIT, canonical IR/BTF/image copy or whole-image batch is involved. The guest
uses a single 2-MiB writable/executable identity mapping; its flat native ELF
link emits one retained RWX LOAD-segment warning. Strict C++ compilations
otherwise pass. ELF permissions are not applied by the host's raw-image load.
This is not a protection or admission result.

Injection uses explicit guest I/O boundaries, not random arrival or an
interruption within the indivisible SWAPGS instruction. The two middle
boundaries deliberately test the same active state. There is no actual
user-to-kernel privilege transition, Linux paranoid entry, CR3 change, IST
stack, nested NMI, private BPF stack or timing comparison. The result extends
the earlier [non-interrupted GS control](../../../../../archive/experiments/proto/archive/native-abi/swapgs-entry-state/README.md).

Raw: `results/px3-nmi-swapgs-entry-20261010-01/` retains compressed guest ELF,
flat guest binary, KVM host executable, build/disassembly and execution logs,
plus commands and summary. This README analyzes that run; neighboring
[measurements.csv](measurements.csv) commits all 266 records (22,122 bytes):
256 injection observations, eight handler cells, guest verdict and host count.
Counters cover all calls; handler word/base fields are final samples.
Raw remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/nmi-swapgs-entry/run.py --out results/<new-run>`.
