# Load boot bodies without relinking retired init text

Question: can the complete Source load transaction keep boot-only programs while excluding their freed native entries from post-boot publication?

The full-rung AOT preparation supplies init bodies as well as resident bodies. Its runtime plan previously treated both as live text targets. The existing live-replacement check instead removed init/exit programs before loading them. Neither expresses the design's distinction: compiled boot bodies still reach the loader, while Linux init text is not relinked after boot.

## Setup

The existing AOT packager now carries each function's native ELF source sections into its entry record. The shared runtime plan builder marks an entry as load-only when every source section is `.init.text` or a subsection of it. It retains the object, program, frame records, original type and verifier-first tier. Mixed or unknown section identities retain their live binding. The existing unbound-program plan form and loader do the work; no new loader, program filter, kernel check or call instruction is added.

Focused host controls cover init-only, mixed, unknown and similarly named sections, frame preservation and the original Source-to-packager path. The existing real-KVM live-replacement check now includes the supplied boot programs rather than filtering them out. It checks their loaded program records and absent live publication, while the resident Linux Source entry still publishes and restores. Its continuing worker, BusyBox and virtio checks retain their output and original-entry comparisons.

The KVM input is the retained startup-class AOT image and matching fixture under `/workspaces/LIVEAOT-inputs`, with its original compiled Source objects and production loader. This is a focused existing fixture, separate from the ongoing full Native9 runtime attempt. Actual guest version, image/loader/module hashes and commands are retained in `results/link-rung1-init-lifetime/inputs.json` and the adjacent command receipts. The guest has 2 GiB memory and uses the existing KVM runner. Host diagnostics use Clang/LLVM 18.1.3; the executed Source products use the retained production BPF producer described in `experiments/aot/liveaot/analysis.md`.

## Results

| Check | Result | Evidence |
|---|---|---|
| Source ELF lifetime metadata and runtime plan/frame controls | Pass | `results/link-rung1-init-lifetime/host-status.json`, `host.log` |
| Boot program admission with no retired-text publication in KVM | Pass | `results/link-rung1-init-lifetime/kvm/aot-entry/run/transaction.json.gz` |
| Resident publication, continuing outputs and original-entry restoration in the same guest | Pass | `results/link-rung1-init-lifetime/kvm-status.json`, `kvm.log`, `kvm/aot-entry/run/` |

## Limits and conclusion

Boot-only programs are loaded after boot as an admission check; they are not executed again. This does not replace the AOT boot check. The guest proves the supplied Source fixture's behavior, not complete-rung runtime publication or a coverage result. Module exit functions and unknown/mixed section identities are not inferred to be retired init code. Normal verifier rejections retain their actual trusted retries and do not become native decisions.

The shared preparation now separates boot-program admission from live text lifetime without dropping compiled inputs. Focused host and real KVM checks pass. The complete matching rung-1 runtime continuation remains responsible for full publication, output equality and rollback.
