# Shared operations-map creator in loader consumers

## Question

Can the production load-only executable and include-based loader fixtures use the existing operations-map creator after its implementation moved out of the header?

## Setup

TEST attributed the undefined `rt_operations_map_create` reference to AUDIT commit `6728977455`. `rt_btf_operations_prepare` now calls the existing implementation in `runtime/link/entry_bpf.c`. The production `component_census.build_loader` command and the source-context fixtures had omitted that translation unit.

The repair adds that existing source to those compiler commands. Map creation remains implemented once in `entry_bpf.c`. The load-only executable keeps section garbage collection, so it links without supplying the image publication entry point. No map stub, alternate creator, eligibility condition or call-path change is added.

The old production command was run without the shared source and reproduced the undefined reference. The repaired command builds the executable and its no-argument invocation prints the expected usage. This invokes the loader builder only; no component census or measurement runs.

The existing operations KVM check uses a freshly linked image loader and the previously prepared direct returned-argument fixture. The guest is retained Linux 7.1.8 #62, with the matching context-entry producer and allocated module-table BTF. The fixture has no owner hook. Inputs are under `/workspaces/link-inputs/map-link-integration`; raw commands and logs are under `results/autobind-l9/map-link-integration`.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Production link before the repair | Undefined reference to the shared creator | `before-loader-build.log` |
| Production load-only link and CLI | Links and prints expected usage | Input `loader-build.log`, raw `load-only-cli.log` |
| Loader/source-context focused host checks | Pass | `unit.log` |
| Actual shared creator and publication in KVM | Caller and getter verify; selected table/direct result is 337, restored result is 37, other method remains 49 | `kvm-rerun.log`, `kvm-rerun/image/run/constant-result-image.json.gz` |
| Mapping rollback and identity | Selected table/code mappings restore; original table address and native entry bytes stay intact; module unload succeeds | Same guest directory, selected/restored check extracts |

The host checks complete in 13.24 seconds and the KVM check in 9.28 seconds. TEST independently reported that the original shared-map symbol failures pass. No full suite was run by this workstream.

## Limits

The load-only census executable is built and its CLI is exercised on the host; this report does not claim a census run. KVM exercises the same shared map-creation implementation through the image loader. The guest and prepared source interface are retained inputs, not a clean build of current kernel HEAD. The current direct-entry interface mismatch and final whole-system call-path condition remain outside this build integration repair.

The pending readonly-table caller-discovery changes are excluded from this commit. Their first KVM attempt failed and is not credited here. Complete automatic late binding and L5 remain unfinished.

## Conclusion

The affected consumers now link the existing shared operations-map creator. Focused host checks and real KVM publication with rollback pass without duplicating map creation.
