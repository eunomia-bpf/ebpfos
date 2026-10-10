# MULX uses original inputs and keeps the high half in a shared destination

The native [overlapping-register prototype](../../experiments/proto/mulx-overlapping-registers/README.md)
measured 512 MULX calls at 32/64 bits in a real four-vCPU KVM guest,
including 256 hard timers. Its README analyzes
`results/px3-mulx-overlapping-registers-20261010-01/`; the adjacent
[CSV](../../experiments/proto/mulx-overlapping-registers/measurements.csv)
retains every full-register observation, flag seed/result, context and timing.

RDX supplied the implicit input and R10 the explicit source. Eight destination
assignments included separate outputs, either output overwriting either input,
and both outputs sharing R8, R10 or RDX. All 384 input-overlap calls matched
the product of the original inputs. All 192 shared-destination calls left the
high half, including 168 cases where it differed from the low half. A shared
destination for 64-bit `3*5` therefore held zero rather than 15.

All 416 written registers in the 32-bit calls had their upper halves cleared;
all 608 other register observations retained their complete initial values.
CF, OF, SF, ZF, AF and PF all retained their initial states across each MULX.
The two seeds exercised each flag both set and clear. Native register,
flag and context checks passed, as did independent unbounded-product checks
and all 514 raw-record/CSV comparisons. The guest reported AMD EPYC 7R12
with BMI2 support. No BPF admission or compiled replacement was exercised.

The [MULX instruction contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=158)
specifies unsigned multiplication with an implicit EDX/RDX input, preservation
of arithmetic flags and the high-half result when the destinations coincide.
The bounded native observations agree with that contract.

A compiler must compute both halves using the old inputs before committing
outputs. Writing the low half over an input and then recomputing the high
half from that register changes the product. Resolving a shared destination
by retaining the low half also changes the result. The final write must use
the instruction's width, including zero extension for 32-bit destinations.
Substituting an ordinary MUL additionally needs to preserve flags: the
related [full-product control](multiply-high-half-and-signed-overflow.md)
measured MUL writing CF/OF. These are requirements for future lowering,
not evidence that a particular compiler currently violates them.

Memory-source behavior, an explicit source equal to RDX, other processors
and execution mixed with ADX carry chains remain unmeasured. The 40 ns
medians include the clocks, dispatch, flag preparation/capture and stores;
they are not instruction cycles or a native/BPF cost comparison.
