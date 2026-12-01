# Quoted guest initialization suppressed the requested setup

A host environment setting does not automatically become a command inside a generated guest script. Quoting a here-document preserves literal variable references, so setup intended to load modules and bring devices online may never execute.

## What happened

On 2026-10-02 [46a7ca89](https://github.com/eunomia-bpf/ebpfos/commit/46a7ca89) found that the quoted `/init` here-document retained `${DIFTTEST_INIT_PRE:-}` rather than expanding the host-provided commands. The correction wrote the supplied text to `/bin/init-pre` and sourced it in the guest before replay. The complete [runner at that commit](https://github.com/eunomia-bpf/ebpfos/blob/46a7ca89/tools/difftest/kvm-run.sh) shows both expansion stages. The full [differential status](../history/toolchain-before-end-state/difftest/STATUS.md) records three real KVM dummy-device comparisons at seeds 7/300, 99/500 and 1234/800 with zero divergences. Raw: `results/omp-net-difftest-20261002T013257Z.tar.gz`, `results/omp-net-difftest-20261002T013411Z.tar.gz`, and `results/omp-net-difftest-20261002T013420Z.tar.gz`. The early adapter printed `component=405 linux=0 faults=0 mask=0xfe`; the report distinguishes that adapter mask from the generated package's `0x7e`. These are historical bounded native-route comparisons, not an eBPF kernel boot.

## Root cause

The commit identifies the host/guest shell expansion boundary. The guest did not inherit the host setup variable, so the literal default expansion supplied no setup commands.

## Options and trade-offs

Unquoting the entire here-document would expand the setting but also prematurely expand guest variables, creating another correctness risk. Writing a dedicated setup file keeps the two shells' expansion stages explicit at small orchestration cost. Executing setup twice would risk duplicate attachment and teardown; the archived runner deliberately replayed once. Setup success does not supply stock admission, source fidelity or performance evidence by itself. Today's separate Linux oracle and compiled-kernel execution still need their intended initial device state, without restoring transitional native dispatch.

## Decision and rule location

The historical runner sourced the setup file. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest KVM evidence, and [design Verification](../../docs/design.md) owns the separate native Linux oracle. This shell repair is an experiment-initialization fact, not product code or an additional admission policy.

## Notice it early

Read the generated `/init`, not only its host template. Confirm the guest's required module and interface state before replay, and use guest observations to distinguish successful setup from a host variable merely being set.
