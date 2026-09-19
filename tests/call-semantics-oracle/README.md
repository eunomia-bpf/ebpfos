# Executable oracle for real callee semantics

The packer replaces most canonical call sites with `call bpf_ktime_get_ns`
(6,149 of 7,112 in `tujr-bounded-memory-v6-auth7`). Such a program verifies and
even JITs, so a load is not evidence about the callee. This fixture is the
check a no-op substitution cannot pass: it asserts the **effects a real callee
has**, over arena words, after the program actually ran.

## Run

```sh
tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir> \
    tests/call-semantics-oracle/probe_call_oracle.c
```

Shared runner, no new kernel. `.build/kernel-x86_64-arena-storage` works and has
`CONFIG_NET`, which `BPF_PROG_TEST_RUN` needs. On a kernel without it the probe
prints `CALL_ORACLE_LOAD_ONLY` and exits non-zero: the programs verified but the
semantic claims are **not** established. Execution-backed and load-only claims
are always reported separately, and the counts appear as
`executed_claim_groups` / `load_only_claim_groups`.

## The claims

| claim | what a real callee does | what a placeholder does |
| --- | --- | --- |
| argument propagation | writes r2..r5 where the caller reads them | nothing |
| return propagation | caller's r0 is `r2+r3+r4+r5` | a timestamp |
| visible mutation | its witness word is there after the call | absent |
| effect multiplicity | three calls leave three increments | zero |
| target discrimination | the selected admitted target's witness, and only it | — |
| out-of-set selector | reaches the fallback, calls nothing | — |
| synchronising effect | an atomic fetch-add whose fetched previous value the caller also sees | both words stay zero |
| callee-created lifetime | a reference acquired in the callee, released by the caller | rejected at load |

## Cases and measured result

`results/call-semantics-oracle-kvm-20260919-v3`, `CALL_ORACLE_PASS:
execution-backed`, `executed_claim_groups=4 load_only_claim_groups=0`:

* `REAL_CALL` — three real `BPF_PSEUDO_CALL`s to a callee: all four claims
  satisfied.
* `PLACEHOLDER` — **the regression**. The same program with the call site
  rewritten exactly as the packer rewrites it. It loads, and it fails all four
  claims — arguments, return (`42726b94`, want `aa`), mutation, multiplicity and
  the atomic effect. If this case ever satisfies the oracle, the oracle is
  broken.
* `DISPATCH` — a bounds-checked selector loaded from the arena chooses one of two
  admitted targets. Selecting A runs A and not B, selecting B runs B and not A,
  running B while asserting A's contract is reported as a mismatch rather than
  passed, and selector 7 reaches the fallback with no callee run. This is the shape an
  erased indirect call has to take, because a `callx` through a loaded register
  is rejected with `unknown opcode 8d` at processed 0 insns
  (`tests/pointer-lifetime-invariant`).
* `CALLEE_REFERENCE` — the callee acquires a ringbuf reservation and returns it;
  the caller stores through it and submits. This verifies and executes, so the
  ABI does carry a callee-created lifetime obligation across a real call. The
  claim asserted is that the path ran (an arena witness); the record's contents
  are not read back from the ring.
* `REFERENCE_PLACEHOLDER` — the same program with the callee replaced by the
  placeholder is **rejected at load** (`R7 invalid mem access 'scalar'`), so this
  substitution is caught even before execution.

This fixture proves nothing about arena object lifetime, and does not claim to:
its lifetime claim is the reference obligation the verifier tracks, witnessed by
execution, not an inference from arena bounds.

## Load-only is not acceptance, and the compiler gate kernel can only be load-only

`results/call-semantics-oracle-loadonly-kvm-20260919` runs the same fixture on
`.build/kernel-x86_64-selfhost-compiler-kvm`, the kernel the compiler gate boots.
Every case verifies, nothing executes, and the probe exits non-zero with
`CALL_ORACLE_LOAD_ONLY ... executed_claim_groups=0 load_only_claim_groups=4`:
that kernel is built with `CONFIG_NET` off, so `BPF_PROG_TEST_RUN` is not
available and no semantic claim can be established there at all.

So a passing load on the compiler gate kernel is necessarily load-only evidence.
Execution-backed call semantics have to come from a kernel that can run the
program — this fixture on `kernel-x86_64-arena-storage`, or the successor image's
own execution path.

## Applying it to generated component calls

The four claims are expressed over a call site and arena words, not over any
metadata, so once the component-call mechanism admits a real callee the same
assertions apply unchanged: give the generated callee the same witness/argument
contract and require `REAL_CALL`'s verdict at the generated site, with
`PLACEHOLDER` retained as the negative control.
