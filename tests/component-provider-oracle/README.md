# The call oracle on the real component provider ABI

`bpf_ebpfos_executor_root_call` runs a provider as
`bpf_prog_run(provider, context)`, where `context` is the 304-byte
`struct ebpfos_component_call_frame` and the provider's return value becomes
`call->provider_status` (`kernel/ebpfos/executor_root.c`). The provider must be a
component-marked sleepable `BPF_PROG_TYPE_SYSCALL` program
(`ebpfos_executor_provider_supported`). This probe tests that callee half with
real, verifier-admitted BPF programs rather than a kernel test double.

```sh
tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir> \
    tests/component-provider-oracle/probe_component_provider.c
```

Needs a kernel with `CONFIG_EBPFOS_BUILD` **and** `CONFIG_NET`;
`.build/kernel-x86_64-arena-storage` has both. No new kernel is built.

## The finding that shapes the rest

`bpf_prog_test_run` refuses a component-marked program outright with `-EPERM`
(`kernel/bpf/syscall.c`, alongside `kop_terminal_effect` and unadmitted meta
programs). **A component provider is invocable only through the executor.** So
the callee half of a generated call cannot be shown by a `BPF_PROG_TEST_RUN`
shortcut, and a kernel test double installed in a `struct bpf_prog` is not a
substitute either: acceptance evidence has to come from a real
`bpf_ebpfos_executor_root_call` with a published binding.

The probe reports its two halves separately and never merges them.

## Half 1 — the component ABI, load-only by kernel policy

| case | result |
| --- | --- |
| `COMPONENT_PROVIDER` | verifies; execution refused by policy (`-EPERM`) |
| `WRITES_READONLY_HALF` | rejected: `eBPFOS component context range crosses a forbidden or differently-permissioned region` |
| `PAST_FRAME_END` | rejected: `R1 min value is outside of the allowed memory range` |
| `ATOMIC_ON_FRAME` | rejected: `BPF_ATOMIC stores into R1 ctx is not allowed` |
| `PROVIDER_USES_MAP` | rejected: `eBPFOS component-call programs are mapless` |

So a provider's entire effect surface is plain stores into the frame's writable
half (`status` at 168 through 304); the caller's arguments below `status` are
read-only to it, and it has neither maps nor atomics. That is a useful constraint
for whoever generates provider code.

## Half 2 — the frame contract, execution-backed on a non-component twin

The twin runs the same instructions over the same frame and *can* be executed, so
the semantic claims are established there. It is not a provider — the executor
would refuse it for lack of the component mark — and the probe says so.

```
TWIN_A        executed retval=42 (the executor's provider_status)
              frame oracle satisfied, 0 of 5 claims failed, and again on repeat
TWIN_NOOP     4 of 5 failed  <- the callee-side placeholder cannot satisfy it
TWIN_B_AS_A   2 of 5 failed  <- wrong callee: right sum, wrong identity and status
TWIN_B        satisfied under its own contract
```

The five claims: the memory effect is present after return, the callee's identity
witness is present, the arguments were propagated (the method is echoed back),
the return is derived from the arguments, and the caller's read-only half is
unmodified. `TWIN_B_AS_A` is the discriminating case — it writes the same sum, so
an oracle that only checked "something was written" would pass it.

Measured: `results/component-provider-oracle-kvm-20260919-v2`,
`PROVIDER_ORACLE_PASS`, `executed_claim_groups=3 load_only_claim_groups=1`.
`-v1` is kept as the raw first run, where the `-EPERM` policy was discovered.

## Where this meets the integration lane

The remaining gap is exactly the executor invocation: publishing a binding needs
an admitted publisher meta program
(`ebpfos_admission_root_publisher_program`), so the lookup, epoch pin, import
validation and discriminator check are not exercised here. When a real
`bpf_ebpfos_executor_root_call` reaches a published provider, these same five
claims apply unchanged to the returned frame, with `TWIN_NOOP` and `TWIN_B_AS_A`
kept as the negative controls.

## The stage's provider consumption, and where it stops

Three checks cover what the selfhost stage does with the donor contract's
provider set. Two pass; one fails on purpose.

```sh
# The published roots resolve to one coherent provider set.
tests/component-provider-oracle/run-publication-provider-set.sh \
    <donor-contract-dir> <result-dir-with-root-publication-transaction.bin>

# The image's continuation segment agrees with the contract that names it.
tests/component-provider-oracle/run-continuation-segment.sh <donor-contract-dir>

# Why the providers cannot be prepared. Exits non-zero.
tests/component-provider-oracle/run-package-link-abi.sh [kernel-dir]
```

`run-package-link-abi.sh` is a blocker demonstration, not a regression. The
stage authenticates the provider set it is handed and cannot prepare it,
for two reasons it measures rather than asserts:

- `cmd/ebpfos-package.c` calls `qsort` (lines 320 and 500) and `strcspn`
  (line 54). The stage is built `-nostdlib -static` against the kernel's
  nolibc, which exports neither, so reproducing that link with the stage's own
  flags leaves both unresolved.
- `struct ebpfos_runtime_successor_publish` and `..._commit` carry an epoch and
  a transaction digest and no provider or continuation field, so even a stage
  that could prepare the set has nowhere to put the binding it verified.

Neither is fixable from this lane: which objects the build links is
`scripts/build-selfhost-successor-donor-loader.sh`, the two functions belong to
nolibc and `cmd/ebpfos-package.c`, and the request layout is kernel uapi. The
test passes and prints `EBPFOS_PACKAGE_LINK_ABI_RESOLVED` once the link
succeeds.
