# Review finding — the v49 "debunk" is wrong; fix the vscnprintf return span

Reviewed by the coordinator against raw evidence, 2026-09-06. This overrides the
"v49 blocker — precise semantics (debunked the naive guess)" section of
`20260906-continuation-state.md`.

## The debunk misread the operand roles

That section claims the offending operand at 140577 is "the ARENA ROOT MAP_VALUE
loaded into r9 ... NOT an added length", and concludes a vscnprintf return-span
fact "would not stop this failure by itself". Both claims are false.

Verifier trace (`results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/stdout.log`):

    140564: r9 = 0xffffc90000619dc0   ; map_value imm=0x60cc70
    140566: r1 = 0xffffc90000619dc0   ; SAME address -> arg1
    140568: r2 = 1024                 ; arg2
    140569: r3 = r7                   ; arg3 fmt
    140570: r4 = r6                   ; arg4 va_list
    140571: call pc-10270             ; = vscnprintf(buf, 1024, fmt, args)
    140572: r0 <<= 32
    140576: r0 s>>= 32                ; sext32(ret)
    140577: r0 += r9
    value -2147483648 makes map_value pointer be out of bounds

r9 and r1 hold the *same* value, and r1 is arg1 of the call. So r9 is the buffer
argument, not an arena root. Every global in this design is a map_value inside the
one 32 MiB arena map, so `map_value(vs=33554432, imm=0x60cc70)` means "the object
at arena offset 0x60cc70", not "the arena root". imm=0x60cc70 is `@vpanic.buf`.

## Source of truth (successor.resolved.ll)

    :7979    @vpanic.buf = internal global [1024 x i8] zeroinitializer, align 16
    :724867  %23 = tail call i32 @vscnprintf(ptr @vpanic.buf, i64 1024, ptr %0, ptr %1)
    :724868  %24 = icmp eq i32 %23, 0
    :724872  %26 = sext i32 %23 to i64
    :724874  %28 = getelementptr [1024 x i8], ptr @vpanic.buf, i64 0, i64 %27
    :724876  %30 = icmp eq i8 %29, 10          ; buf[len-1] == '\n'

This is exactly the textbook `vpanic` newline strip. The naive reading was right.

## Why the verifier still rejects

`-2147483648` in the message is R0's smin after `s>>= 32`, i.e. the *scalar*, and the
scalar is `%23`, vscnprintf's return. The `if r1 == 0 goto` at 140575 constrains only
the zero-extended copy in r1, so sign-extended r0 keeps smin = -2^31. The single
missing fact is the span of the callee's returned scalar.

That span is statically provable: vscnprintf returns `i < size ? i : (size ? size-1 : 0)`,
so with size=1024 the return is in [0, 1023]. Two independent static witnesses exist —
the callee's own clamp against `size-1`, and the `[1024 x i8]` array type on the GEP at
:724874.

## Consequence for the pass

`ArenaRootScalarOffset` (the recognizer being written in the working tree at
`ebpfos_pointer_provenance_pass.cpp`) is aimed at a pattern that is not what fails
here, and as written it does not compile: it references a truncated enum `LLVMSe`,
and its opening swallowed the `bool function_writes_parameter(...)` signature, leaving
that function's body orphaned after a `return false;`.

The load-bearing fact to emit is a **callee return-value span**. How to derive and
encode it is the implementer's call; read the existing `scalar_pointer_offsets` and
`bounded_scalar_address_offsets` recognizers first and prefer extending one of them
over adding a third.

## Scope measurement — this is a class of 281, not a one-off

Measured on `successor.resolved.ll`:

    grep -c -E "getelementptr \[[0-9]+ x i8\], ptr @[A-Za-z_.0-9]+, i64 0, i64 %"   -> 281
    grep -c "sext i32 .* to i64"                                                    -> 2480

So "GEP into a fixed-extent byte-array global with a non-constant index" occurs 281
times. The verifier stops at the first unproven one (140577), but clearing only that
one likely just moves the failure to the next site.

This is the actual route decision, and it is yours to make:

- A **per-callee return-span** fact (prove vscnprintf returns [0,1023]) fixes 140577
  and any site fed by a callee you teach it about. It is precise, but it is the same
  shape as the existing literal `kstrdup->strlen->kmalloc->memcpy` recognizer, which
  is why that one already does not generalize. Expect to keep adding callees.
- A **GEP-extent** fact (the `[1024 x i8]` type statically bounds the index) covers all
  281 sites with one recognizer. Note the GEP at :724874 is *not* marked `inbounds`, so
  you cannot assume in-range and simply assert it — and the vpanic case proves the
  danger, since `len == 0` makes `len-1 == -1` genuinely out of range, which is exactly
  why the source guards with `if (len && ...)`. Making this sound means emitting an
  explicit clamp/bounds-check in the generated canonical eBPF before the add. That
  costs a few instructions per site but stays canonical eBPF with no native fallback
  and no project-specific verifier.

The second shape looks more likely to actually reach BusyBox, but you have the raw
evidence and the pass internals; if you judge otherwise, say why and proceed.
