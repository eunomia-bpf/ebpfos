# Release consumed Native DWARF inventory

## Question

Can the component reader release its initial Native DWARF graph after copying function identities and ranges, before the independent table-storage analysis opens the same image, without changing holder discovery?

## Setup

The actual whole-image component catalog was deferred with SIGTERM at TEST's request after Source memory contention. That interruption remains in `results/link-rung1-retained-components/catalog-deferred-for-source-recovery.json` and `catalog-status.json`; it is not a compiler refusal or completed catalog.

The existing reader copies Native source keys into owning string tuples, and records addresses, unresolved ranges and private conventions by value. Its first DWARF context was nevertheless retained until program exit. Later static-table discovery opens its own Native DWARF context. The reader now destroys the consumed initial context immediately after the traversal. The original image buffer, copied inventories and LLVM source module remain live. There is no input selection, new cache, budget, refusal, report generator or Linux call-path change.

Existing focused host cases check private native conventions and original static-table coordinates, including the configured objtool and different Native naming/debug variants. The existing real KVM callback-holder case executes the supplied native control and the newly built reader on the supplied LLVM/native inputs, then checks component membership, entry bindings and storage holders. No test item is added.

The guest uses retained Native49 and 2048 MiB. LLVM/Clang 18 builds the reader. The guest executable is statically linked; exact commands, file hashes and source/native/image paths are retained in `results/link-dwarf-lifetime/static-input-commands.json` and `inputs.json`. The shared dynamic build also succeeds. Its initial guest attempt could not start that reader because the dynamic interpreter was absent; this is retained as a setup failure, not execution. The first static link also retained llvm-config's unavailable optional Polly libraries and failed; the corrected static link omits those unused libraries. Production dynamic linking is unchanged.

## Results

| Check | Result | Evidence |
|---|---|---|
| Private-convention and static-storage host controls | Pass with configured objtool; no skipped private-convention control | `results/link-dwarf-lifetime/host-complete-status.json`, `host-complete.log` |
| Original native control in KVM | Pass | `results/link-dwarf-lifetime/kvm-static/holders/native.rc.gz` |
| Actual new reader and callback-holder checks in KVM | Pass | `results/link-dwarf-lifetime/kvm-static/holders/reader.rc.gz`, `components.json.gz`, `kvm-static-status.json` |
| Initial dynamic-reader guest | Reader not executed: interpreter unavailable | `results/link-dwarf-lifetime/kvm.log` |

## Limits and conclusion

The consumed debug context no longer overlaps subsequent independent storage discovery. Focused host and actual KVM controls preserve the copied identities and holder results after destruction. No whole-image peak-memory or timing comparison was run, and this does not establish that the Source OOM is solved. The full catalog remains deferred; neither a new Source extraction nor a complete runtime guest is scheduled by this change.

Full Native9/private-holder publication and current AOT51 L1 publication remain failed. The separate weak-symbol relocation diagnosis is handed to COMPILER in `../l1-weak-symbols/analysis.md`; this preparation-only lifetime change is not its repair and proves no publication or rollback.
