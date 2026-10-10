# A masked byte equality loop admitted but amplified caller-context work

[Prototype and analysis](../../experiments/proto/paired-byte-equality/README.md),
[eight-row CSV](../../experiments/proto/paired-byte-equality/results.csv), raw
`results/proto-paired-byte-equality-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

Changing only `completed < pairs` to `completed != pairs` in the source
retained an i8 loop PHI and increment where the
[previous upward loop](px2-paired-byte-up-counter.md) widened to i64.
The source bound stays unsigned 32-bit, 0–31, and the recurrence/arguments
stay 64-bit. Zero initialization, increment by one and this bound establish
equal source work without wrapping; they do not justify changing arbitrary
Linux loop comparisons. All eight static/global and caller-mask variants
loaded and matched 32,768 native cases.

Emitted byte BPF carries `w3`, copies it to `r6`, masks that copy with 255
and tests equality against the bounded `r2`. The actual carried register
remains unmasked. This form admitted, despite the
[byte countdown](px2-paired-byte-counter.md) also using a masked exit copy
and exhausting the pending-path limit. Mask/copy presence alone therefore
does not diagnose a stock rejection. The u32 control is also transformed:
optimized IR counts upward, while emitted BPF counts down to zero. The
measurement identifies final forms without assigning an individual LLVM
pass or isolating comparison from width and direction.

The byte loop costs 22 callee slots, 84 program slots and 427 JIT bytes,
versus 19/81/408 for u32. Static/global callee pairs match and all loaded
callee bytes match emitted bytes. With ascending caller masks, byte/u32
process 569/330 instructions, total states 24/22 and peaks 22/22.
Reversing the same masks yields 13,077/322 instructions, total states
199/19 and peaks 186/19: 40.6 times the control's processed work. Named
globals verify independently at 322/259 instructions, total/peak states
11/11 for both widths and mask assignments. No stock limit was reached.
Cycles and verification time were not measured; aggregate counts do not
establish the exact state-pruning cause.

Equality preserves byte source semantics here and stock admission, but
adds code and highly uneven caller-context proof cost. A source width or
an admitted global alone cannot predict static verification cost. Inspect
optimized IR, actual progress/exit registers and representative caller
bounds together. This is a prototype finding, with no product rule or WK
credit. [AGENTS.md](../../AGENTS.md) and
[design P2–P4 and Measurement](../design.md) own unchanged stock semantics,
semantic preservation and evidence scope; LS owns the lesson index.
