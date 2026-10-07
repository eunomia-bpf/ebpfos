# Original module-assembly store helper

**Confirmed coverage: 86/21,462 configured functions (0.4007%), in checked
private-fixture caller contexts.** This adds `int3_selftest_callee` from
`arch/x86/kernel/alternative.c`. The source INT3 caller and arbitrary kernel
entry contexts remain unmeasured. The configured ledger now has 47 selections,
76,864 paired cases and zero differences. Complete subsystem admissions,
concurrent switches and two-view tests remain zero.

## Source, compiler replay and stock admission

P-ASM commits `22b2b2cc` and `4ce8299f` attribute module assembly through
LLVM MC and lower immediate stores by opcode. Rebuilding their committed C++
module assembler and whole-function lifter reproduces the original module
object byte-for-byte. Its seven-byte plain helper is:

```text
MOV32mi: *(uint32_t *)RDI = 0x1234
RET64
```

The structured source census records an exact match to the saved configured
image, LLVM C calling convention and `void (ptr)` declaration. No function
name selects the lowering. The new rule handles byte/word/dword immediate
stores and sign-extended qword immediates using decoded MC memory operands;
registers and flags are retained. The canonical ELF discrepancy remains;
this review uses the recorded image denominator and the saved original-image
source match, without replacing the persistent ELF or its BTF.

Original driver compilation, MC lifting, the committed constant-loop and
constant-pointer-offset passes, ordinary LLVM O2 and C++ subprogram placement
reproduce lifted IR, final IR and BPF object byte-for-byte. The object hash is
`d551aeb1b8adced9d37b1463826b283b0e1c59ca2d77f0622ddaf5259782454f`.
Source and final graphs have the helper and artificial driver with no external
source implementation; the actual loaded program retains both FUNC records.

Fresh canonical four-vCPU KVM stock admission analyzes **78 instructions**,
with unchanged limit 1,000,000 and max/total/peak states **0/2/2**.
The image is Linux 7.1.8 `#10`, hash
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`,
LLVM18.1.3, stock verifier source SHA
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
libbpf archive SHA is
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

## Independent execution review

The recorded separate four-vCPU native guest uses the canonical image path
and reports Linux7.1.8 `#10`; the BPF execution guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63`. Its execution-image hash was not recorded.
This review repeats canonical admission and validates the recorded execution
guests, with their exact raw outputs retained.

The native oracle links the image-matching original instruction bytes. Only
symbol visibility and unrelated export/initcall records are changed for
linking; code bytes are unchanged. LLVM-native lifted execution is retained
as a separate diagnostic and adds no paired cases.

For seed `s=0..511`, each of eight words initially equals
`(s*0x01010101) XOR (i*0x1234567) XOR 0xa5a5a5a5`, modulo 32 bits.
The two case banks choose index `(s>>3)&7` and `s&7`. The source helper sets
that word to `0x1234`; the other seven words remain equal to their initial
values. Both reported result fields equal zero. The review decodes each
guest's compressed output, compares it byte-for-byte with its recorded case
stream and checks the complete seed banks before calculating expectations.

Both guests match all **1,024 cases**, **32,768 buffer bytes per guest** and
6,144 reported values per guest. All eight write positions are exercised.
This proves only the recorded private buffer behavior and stock admission
in that caller context. It supplies no exceptional-entry, concurrent field
ownership, object lifetime, migration or view-interleaving proof.

## Closure and attribution update

The compiler graph now retains nine lifted original assembly definitions,
including the plain helper and `nop_func`. All 20,965 original IR bodies
retain their direct edges, unresolved-indirect sites and assembly-site counts.
The existing 374 binding nodes and four generated helpers retain their own
target/context obligations. There are 20,974 available source bodies.

| First structural barrier | Before | After |
| --- | ---: | ---: |
| No available root body | 490 | 488 |
| Closure reaches unavailable body | 13,709 | 13,709 |
| Closure reaches unresolved indirect call | 1,324 | 1,324 |
| Closed direct graph, unverified | 5,854 | 5,855 |
| Confirmed closure-complete | 85 | 86 |

No additional existing caller leaves the unavailable-body class. Closed
graphs increase from5,939 to5,941, with2,676 idiom-free observations. Those
observations are not admission evidence. Conditional gains remain518 for
field writes, then1,178 after adding global writes/unknown loop bounds/per-CPU.
The original idiom records and legacy first-failure agreement remain
339/367 (92.4%),28 mismatches and438 unclassified.

The read-only file census attributes47 weak module aliases to the existing
`sys_ni_syscall` body, with equal saved-image addresses and sizes. These add
names, not implementations or admissions. Configured alias linking/entry ABI
still needs measurement. Matching assembled sources increase66→69; four
decoded extents remain unattributed. [FILE-ASSEMBLY.md](FILE-ASSEMBLY.md)
retains the complete497-name original missing-IR set, distinct from the
compiled-body overlay.

## Historical failures and switching scope

The initial composed helper/no-op attempt refused `MOV32mi` during MC lifting;
its failure JSON is retained, and its process return status was not recorded.
Historical compiler selections now total11: six MC, three BPF code-generation
and two write-declaration failures. Historical load controls remain23.

The later two-body fixture passes stock admission, but its empty `nop_func`
call is optimized away and has no surviving body record; it remains
unqualified. This is a body-evidence limitation, not a stock rejection.
`int3_selftest_asm` still requires the exception operation/context and compiled
notifier/register/stack-edit closure. The plain store pilot does not discharge
those obligations. Pipes remain the smallest measured construction/lifecycle
envelope; exact complete candidate closures and the compiled switching runtime
remain open. [MILESTONE.md](MILESTONE.md) and
[switching design](../../docs/idioms/component-switching.md).

Raw: `results/m2-module-store-round-20261007.tar.gz`, with recorded source
censuses, the cited352KiB compilation-unit IR/module object, C++ snapshots,
replay commands/artifacts, fresh canonical load, original guest outputs,
independent state review, graph overlay and recomputed closure/milestone data.
Whole-kernel IR, images and ELF stay outside this directory. Python remains
report/orchestration code; removed product generators are absent (0/82).

```sh
python3 experiments/m2-busybox-set/review-module-store.py \
  --raw results/m2-module-store-round-20261007
```
