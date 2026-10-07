# C++ loop split after generator removal (2026-10-05)

`bf36c005` removed the Python entry generator used by P's tests. The loop
transformation itself remains the C++ LLVM `p-loop-steps` pass. Its tests now
compile fixed C entries with Clang and invoke `opt` directly; they neither
generate a production ABI in Python nor rewrite emitted assembly or ELF.

The pass now handles unbounded loops with no header PHIs. Their state remains
in source memory. A zero-initialized one-byte frame records that the original
prelude has run, and resume branches directly to the loop header. Each step
still executes at most 64 traversals before yielding. The existing scalar
state, early exits and final-only return publication are unchanged.

## Verification

- `tools/componentizer/plan/test_loop_steps.py`: **5,000 native differential
  cases pass**, including 1,000 memory-only cases. Prelude execution, full
  memory results, chunk boundaries and final-only scalar publication match
  the originals. LLVM emits the BPF objects directly.
- Four-vCPU KVM, same image for the memory-only control and transformed
  fixture: the control emits an object but stock verification rejects an
  infinite loop at instruction 24. The transformed object is admitted and
  runs **132 provider entries / 44 logical calls**, ending at counter 128.
  Thus this diagnostic pair moves **1→1 compiled / 0→1 admitted**.
- Fixed C entry regression: **135 entries / 45 logical calls**, counter 128.
- Canonical `set_dumpable` body through the fixed C entry: **40 calls**,
  private `mm.flags=1`, every other private-memory word remains zero.

All KVM fixtures use the diagnostic redirection route. They do not substitute
new native BusyBox functions through the production direct entry. Initial
native fallbacks precede publication; the route oracle checks that publication
adds no ordinary fallback. The original source and memory-only control are
not executed after verifier rejection.

The first memory-only KVM fixture incorrectly shared its progress counter
across CPUs. The corrected fixture binds a per-CPU map value before calling
the root, so resume on the same CPU rebinds the same pointer. A subsequent
libbpf failure exposed internalization of the map declaration; the test
preserves that declaration. Both failed logs remain in the raw directory.

LLVM/Clang **18.1.3**, Linux **7.1.8**, reused image
`.build/p-loop-kernel/arch/x86/boot/bzImage`, SHA-256
`fdbcccaffc174a184149d0f28484eef18e477f08fe55ff26292a27a144cbe3a6`.
No new kernel build, verifier change, or budget change. Raw evidence:
`results/p-loop-cpp-20261005/`, particularly `differential-final.log`,
`kvm-memory-{control,final}/`, `kvm-c-entry-final/` and `kvm-c-source/`.
The source diagnostic reuses `.build/p-loop-steps/source-optimized.bc` from
the previous canonical-body checks. Its emitted object is retained in the
cited raw directory; large IR and the image are not copied there.

## Main metric and remaining work

**No unified-cohort count gain is claimed.** R's preparation round was
abandoned before code generation and KVM after the generator removal:
`results/r-unified-cohort-20261005/INCOMPLETE.md`. The latest M2 headline has
no completed unified round, so compiled, admitted and end-to-end running
movement is unmeasured. The diagnostic admission above is not cohort credit.

Apply this pass after C++ real-entry emission and instruction lifting, before
inlining/codegen. It currently requires one direct root call in an acyclic
raw-tracepoint entry. Pointer checkpoint state, nested loops, pre-loop memory
snapshots, continuation propagation through ordinary callers, and iterator
lowering for derivable bounds remain unsupported. Resource scopes must still
be balanced at each return; `down_read_trylock` remains rejected for yielding
with preemption disabled, as recorded in [CFG.md](CFG.md).
