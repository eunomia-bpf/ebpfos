# REVIEW-006: total native import name allocation

## Question

Can the native import allocator expose its existing total result without unreachable refusal branches?

## Setup

Changed the existing `nativeImportName` return type to `std::string`. Its existing search for an available spelling is unchanged. Removed impossible empty-result branches in final name emission, census packaging, trusted component packaging and source-static rebinding; every caller now uses the returned name directly. Native targets, prototypes and occupied symbols retain their existing behavior.

The existing source-import integration tests use the real compiler helpers. A real KVM guest boots the retained Linux 7.1.8 IMAGE native image with four CPUs and 2048 MiB. The freshly rebuilt census packager runs on an IR fixture with an occupied base flavor and occupied numbered flavor, and the exported LLVM text retains those symbols and calls the next free spelling. Fixture inputs remain under `/workspaces/AUDIT-inputs/build/review006`; raw output is under `results/review-006/`.

## Results

| Control | Result |
|---|---|
| Existing source-import integration tests | 14 passed |
| Actual changed packager in KVM | Passed; occupied symbols retained and free import spelling selected |

## Limits

This removes dead checks; it does not add a new naming policy or alter the existing search. The KVM control executes the compiler helper, not a new kernel eBPF body. No BPF admission, kernel coverage or performance gain is claimed. No full make test or measurement was run.

## Conclusion

REVIEW-006 is fixed across every caller of the total allocator. Existing integration tests and the focused real KVM packager control pass.
