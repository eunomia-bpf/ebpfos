# Task-view model after shared cold entry lookup

## Question

Does the callback-lifetime host model match the shared lookup and tracing ownership used by current task views?

## Setup

TEST's full run `20261031T204058Z` reported a compile failure in the extracted task-view host model. Kernel AOTDEMO commit `69d81c4f1`, carried by parent `e4de73f54b`, already changed task views to use `bpf_entry_text_location` and retain whether each entry belongs to ftrace. The host model still supplied only `ebpfos_ftrace_entry` and a text-entry structure without `ftrace`. Captured compiler diagnostics confirm both mismatches and the now-unused old stub.

This repair updates that existing model. The shared lookup stub describes ftrace, recorded canonical and recorded noncanonical sites. The model uses the actual zero-entry reservation behavior: recorded sites acquire no tracing reservation, even when the ftrace reservation path is busy. It retains the original callback code leases, syscall and private-member controls, allocation failures, reservation failures, visitor failures, duplicate rejection and sleepability controls. Recorded-site cleanup and out-of-range jumps are exercised in the same test. No host test registration or production implementation is added.

The focused host test compiles the current extracted kernel bodies under the existing warning-as-error settings. The related KVM function check reuses AOTDEMO's prepared `component-aot-fixed` image and BTF, containing the real overlay-fsync component's recorded entry. It runs concurrent container workloads, independent selection and rollback, shared-page/data checks and resource retirement. Inputs remain under `/workspaces/AOTDEMO-inputs`; no kernel or duplicate build is created.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Central run's original model | Compiler reports the missing shared helper and missing `ftrace` field | `before-host.log` |
| Refreshed lifetime/error model | Passes with current kernel bodies and tracing-versus-recorded ownership controls | `unit.log` |
| Real recorded AOT entry | Concurrent container selection and independent rollback pass | `kvm.log`, `kvm/scope-aot/` |
| Data and retirement | Shared backing identities remain intact; declared BPF objects retire; teardown succeeds | Same KVM check extracts |

The focused host run passes in 3.49 seconds and KVM in 12.56 seconds. The original full run remains failed; this report does not relabel it as passing.

## Limits

This is a host-model repair after the production cold-lookup change, not a new kernel mechanism. The model's callback-lease and injected-error cases remain host diagnostics. KVM exercises actual recorded entry selection, concurrent work and retirement, rather than every injected host case. The retained AOT image is the supplied matching fixture, not a clean build of current kernel HEAD. The introducing change remains attributed to AOTDEMO; no new guest failure was established by the stale host declarations.

## Conclusion

The existing callback model now represents the shared lookup and actual tracing ownership while retaining its lifetime/error controls. Focused host and real recorded-entry KVM checks pass.
