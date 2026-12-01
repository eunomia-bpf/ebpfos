# VABI daily whole-class replay, 2026-11-03

All 1,753 canonical `btf_prototype` roots from the passing Native49/AOT51 cohort were compiled and offered to both matched minimal-config validator kernels. The latest repair increases **verified roots from 17 to 20 (+3)**, with no verified regression. This is a class replay, not a new whole-image M2 total; the recorded 2,042/21,236 reference remains unchanged.

| Outcome | Before | After |
| --- | ---: | ---: |
| Verified | 17 | 20 |
| Trusted | 1,714 | 1,711 |
| Pipeline failure | 22 | 22 |
| Native | 0 | 0 |
| Unattempted | 0 | 0 |

There are 1,753 root receipts per arm and 1,731 paired normal tier outcomes. The same 22 roots have pipeline failures in both arms. These include failed trusted fallbacks after a verified BTF rejection, as well as static-symbol binding failures. Their error codes and raw rejection text remain in `results.csv`; they are not converted into trusted or native outcomes. Ten continuation guests per arm offered all entries left unattempted after a driver-aborting error.

The new verified roots are `bpf_dynptr_clone`, `bpf_dynptr_is_null`, and `bpf_dynptr_is_rdonly`. The baseline already verifies ten roots whose original rejection was an opaque pointer extent and seven whose original rejection was a callback prototype. All seventeen remain verified. These are reproduced earlier gains, not another seventeen gains from the latest repair. The earlier 32-root opaque sample showed zero gain; the complete class now exposes ten verified opaque-address roots. The largest observed verified family here is opaque-address (10), followed by callback (7) and dynptr tags (3). These family totals are not isolated causal marginal measurements of every earlier repair.

The whole class contains twenty original dynptr tag conflicts: eighteen at argument zero and two at argument two (`bpf_dynptr_from_file` and `bpf_dynptr_from_file_sleepable`). All twenty tag conflicts clear. They next produce three verified roots, eleven call-side dynptr protocol rejections, three pointer-provenance rejections, and three native-call-contract rejections. The latter include `freader_cleanup` and `make_file_dynptr`; those contracts remain VERIFY's scope. The overall BTF-prototype first-rejection count falls 764 to 755, but the measured verified gain is three.

The complete candidate's next trusted rejections are 755 BTF prototypes, 553 native call contracts, 339 pointer-provenance failures and 64 other failures. `config.json` records the full distribution and `results.csv` identifies every canonical root. No function is moved to native to improve the count.

Both kernels use the frozen passing source's minimal configuration. The baseline changes only the early Native-frame return in `btf_is_dynptr_ptr`, using a source snapshot outside the shared checkout; the build log confirms Kbuild retained that substituted BTF object. All objects, frames and pools are identical across the two load arms. Compiler tools, source IR, the recorded source type image, native object and original-verdict exporter are retained under `/workspaces/vabi-inputs/daily-2026-11-03`.

Six focused host tests pass. The paired Native dynptr KVM control passes all ten loads: the candidate accepts the two valid address/carrier reads and rejects three typed-store/bounds violations; the baseline rejects all five. Ordinary BPF dynptr role preservation is covered by the actual predicate unit test, not a new ordinary-BPF KVM claim. Production kernel fix: `59b5faca14a6b39f40b6755859fdf054d98d8d44`.

The Workspace container automatically restarted at 05:10:37 UTC with Kubernetes reason `OOMKilled`, after agent watchdog messages. No restart was initiated by this workstream. Interrupted work was resumed from retained inputs. A later type-image comparison exposed two differing internal AOT record layouts in the initial historical type image; that partial lowering was discarded and all final objects use the recorded Native49 type image. Neither interrupted run contributes a function count.

Next work stays on Native ABI/prototype derivation and uses newly verified canonical roots as its progress metric. After two consecutive zero-gain repairs, switch to the mechanism with the best demonstrated verified yield. Native call contracts remain with VERIFY; typed-store authority and ordinary call paths remain intact. No recurring job or scheduling change was added.

Observed owned-input usage before cleanup was 9,233,055,744 bytes; retained usage is 2,135,379,968 bytes, below the 15 GB bound. Kernel build caches, compilation caches, extracted/compiled intermediates, 3,506 prepared LLVM IR files and test scratch were deleted. Replay objects, frames, pools, kernels, frozen source/compiler inputs and raw command/verdict receipts remain.
