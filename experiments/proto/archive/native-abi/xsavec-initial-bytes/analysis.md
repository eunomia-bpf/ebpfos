# A successful compacted save retained initial-state payload

The question was whether XSAVEC initializes its whole save buffer. In this
AMD/KVM control it did not: all 80 initial-state saves changed only the first
16 header bytes, even in the 16 full-mask cases. Their legacy and AVX payload
retained the chosen filler. The [adjacent CSV](measurements.csv) contains 320
paired case rows, the setup/result/CPU/exit rows, and three rows retaining the
initial host-build failure: 327 rows, 367,036 bytes.

## Runs and setup

- `results/px3-xsavec-initial-bytes-20261010-01/` contains the initial host-only
  build failure. GCC rejected two cleanup lines under
  `-Werror=misleading-indentation`; each had adjacent `if` statements. No guest
  ran. Splitting the statements fixed it. Its four gzip files retain executed
  sources, commands, build log, and frozen headers/build source. CSV contains
  both compiler error notices and the make failure; this is not an execution
  result or a new compiler capability.
- `results/px3-xsavec-initial-bytes-20261010-02/` contains the corrected build
  and one real KVM guest, exit 0, one module initialization, 320 pairs and 640
  studied save instructions. Fourteen gzip files retain executed sources,
  frozen build source, commands/build/disassembly, module, image configuration
  and compiler description, host description, QEMU command, console, guest
  logs, serial summary and independent audit. Raw remains retained.

The existing guest image was read in place. Linux was
`7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC` (2026-10-03), GCC
13.3.0, GNU ld 2.42. Module headers were frozen at `b809cfaaf37b` to avoid the
previously observed live-header/build races. QEMU 8.2.2 used KVM, `-cpu host`,
four vCPUs and 512 MiB. Host Linux was `6.8.0-124-generic`; guest vendor/model
was AuthenticAMD / AMD EPYC 7R12. CPUID advertised XSAVEC and enabled state
size 832; XCR0 and supported mask were 7, AVX offset/size 576/256. These are
native guest instructions, with no BPF program, verifier invocation or JIT.

Four separately allocated 4 KiB pages held the original image, a valid initial
image, and two diagnostic destinations. A kthread bound to CPU 1 owned the FPU
through `kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` with preemption disabled.
In one IRQ-disabled assembly block it captured the original YMM0/MXCSR and
saved the original full state, restored initial state from a valid zero-header
image, prepared one state below, saved it with both opcodes, captured post-save
state, then restored the original full image before ordinary C resumed.
Only original/initial images with valid headers were restored; the diagnostic
images contain deliberately invalid reserved bytes. Both destinations were
fully mapped and page-aligned; no fault injection or exception table was
needed. No XCR0 change or interrupt-side FPU API was used.

State modes: 0 has initial x87/SSE/AVX and MXCSR `0x1f80`; 1 changes only MXCSR
to `0x3f80`; 2 sets two known XMM0 words with upper YMM0 zero; 3 sets all four
YMM0 words. All other vector registers start from initial state. Each mode
uses five masks (0, 2, 4, 6, 7), two fillers (`0x5a`, `0xa5`) and eight trials.
The original physical register contents were measured, not assumed to equal
a test pattern. The 640 count excludes 320 original-state saves and 640
setup/original restores.

## Observed bytes

Each individual mask covers 16 pairs (two fillers × eight trials). Compacted
XSTATE_BV was constant within each cell. Numbers count bytes different from
the filler, not necessarily all bytes physically written.

| Prepared state | Mask | XSAVEC XSTATE_BV | XSAVEC changed bytes | XSAVE changed bytes |
|---|---:|---:|---:|---:|
| Initial | 0 | 0 | 16 | 0 |
| Initial | 2 or 4 | 0 | 16 | 264–265 |
| Initial | 6 | 0 | 16 | 521 |
| Initial | 7 | 0 | 16 | 673 |
| Changed MXCSR | 0 | 0 | 16 | 0 |
| Changed MXCSR | 2 | 2 | 280 | 264–265 |
| Changed MXCSR | 4 | 0 | 16 | 264–265 |
| Changed MXCSR | 6 | 2 | 280 | 521 |
| Changed MXCSR | 7 | 2 | 280 | 673 |
| Active XMM0 | 0 | 0 | 16 | 0 |
| Active XMM0 | 2 | 2 | 280 | 264–265 |
| Active XMM0 | 4 | 0 | 16 | 264–265 |
| Active XMM0 | 6 | 2 | 280 | 520–521 |
| Active XMM0 | 7 | 2 | 280 | 672–673 |
| Active YMM0 | 0 | 0 | 16 | 0 |
| Active YMM0 | 2 | 2 | 280 | 264–265 |
| Active YMM0 | 4 | 4 | 272 | 264–265 |
| Active YMM0 | 6 | 6 | 536 | 521 |
| Active YMM0 | 7 | 6 | 536 | 673 |

Across all states, 160 compacted saves changed only header bytes. The 144
selected-but-initial AVX saves retained all 256 AVX payload bytes; 48
selected-but-initial SSE saves retained the entire legacy region. Conversely,
all 144 compacted saves with SSE present changed 264 legacy bytes, and all 48
with AVX present changed 256 AVX bytes. The known XMM0/YMM0 words matched.
For changed-MXCSR mode, all 48 SSE-selected compacted saves marked SSE present
and saved its otherwise-zero vector payload. All 64 AVX-only compacted saves
retained the destination MXCSR filler, whereas XSAVE saved the prepared MXCSR,
including the 16 nondefault-MXCSR cases.

XSAVEC replaced the whole XSTATE_BV and set XCOMP_BV to bit 63 plus the request
mask in every pair. XSAVE retained filler in all unselected XSTATE_BV bits and
all of XCOMP_BV. Both opcodes retained all 48 reserved header bytes (offsets
528–575), and every byte outside the 832-byte measured state span, in every
case. Thus even full-mask saving did not make these canary images valid
restore inputs. The two fillers expose retained destination data; writes that
happen to reproduce a filler remain invisible to changed-byte counting.

These observations agree with Intel's description of XSAVEC initialization
optimization, compacted header updates, the nondefault-MXCSR SSE exception,
and AVX selection not saving MXCSR. Its description also permits initial
components to be tracked as present; the measured absent tracking should not
be generalized to every CPU. [Intel SDM volume 1, §13.10](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

## State checks, timing and limits

All 320 cases retained the prepared four YMM0 words and MXCSR through both
saves; restored/caller values matched the captured original. Both opcodes
retained full input RAX/RDX/address values and flags. CPU 1, task context,
owned-FPU preemption count 513, IRQ-disabled attempt windows and returned
preemption/IRQ/page-fault state checks passed. There were no semantic failures,
build warnings on the corrected build, guest warnings, watchdog notices,
transport recovery or log loss. The initial build failure is kept separately.

The complete paired assembly window, including original save, initial
restore, preparation/snapshots, both saves, original restore and clock-call
overhead, had median 360 ns, minimum 340 ns, maximum 440 ns. It does not isolate
either opcode, establish cycle costs, or compare native and compiled code.

`analyze.py` independently joined all 12,160 semantic raw records (38 per
case), reconstructed both 832-byte images from thirteen 64-byte chunks each,
and recomputed counts and 104-byte change bitmaps. It matched every retained
scalar field to CSV, checked the complete case matrix, state/register/flag
checks, known payload words, header rules and exit status, and checked gzip
integrity. The longest raw log line was 332 characters. Full bytes remain in
compressed raw; CSV retains the two bitmaps, component words, headers, counts,
state checks and timing. Executed sources are archived before each attempt.

The result teaches a compiler memory-effect distinction: a save instruction
can produce a usable state description while leaving payload bytes untouched.
A mask or allocated capacity alone cannot establish initialization of all
bytes for later ordinary reads or publication. This test does not admit an
FPU KOperation to the stock verifier, construct a new verifier/JIT, test
supervisor or larger state layouts, establish fault atomicity, or boot an
eBPF kernel. [Lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsavec-save-does-not-initialize-whole-image).
