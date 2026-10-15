# Common native image: complete component loading

| Rule | Advanced / newly admitted / lost | Differential test |
|---|---|---|
| Compose committed metadata transport and native replacement-context registration into the common image | 3 diagnostic loads advance; 0 prior positive controls lost; original admissions pending | 12 KVM transport controls and 5 context controls; no source execution |
| Preserve native boundary and original per-CPU layout | All5,895 prototype graphs and function contracts unchanged; registry returns0 | Complete graph comparison; per-CPU layout159,040 bytes unchanged |

RT/WK next image: `.build/p-native-binding-bulk-20261014/common-context/image/`.
Use the unchanged [common compiler definition](native-common-catalog-20261015.def)
and this image's matching BTF; regenerate image-local IDs/field bindings.
This supersedes the common image9e5b95be82c8 for future launches; an already
queued watcher is not claimed to have adopted it. The old image stays pinned.

Four C units rebuild from already-pushed kernel05b8a1dbb + d930416c7 on the
same frozen82f7f089e common provider set. No new kernel change, KOperation,
proof, emitter, verifier budget or source-body adapter. Observer and sleepable
contexts still refuse; the syscall control remains admitted. The complete842-row
transport now loads and validates its last record, with invalid inputs refused.
These controls never execute UD2 or any compiled source body. Joint scheduler
activation and per-call cost remain RT/PX2 work; no full module batch ran here.

The first smoke used an ordinary kfunc call to UD2 and correctly rejected it.
The final control uses its existing public KOperation sidecar encoding; no
bytecode is hidden from the verifier. Initial header/compiler and symlink-copy
failures remain in raw `results/p-common-context-20261015/`. The interrupted
source copy followed borrowed symlinks; preserving them reduces the snapshot
from1.85GB to38MB. No canonical IR/BTF/image is copied.

Actual KVM Linux7.1.8#6 / Clang18.1.3. Image SHA256 `0f682802abb43148f2c4985c558b5670ad5d4bef002b8860f415f1b31ee833a2`;
guest BTF SHA256 `4160a29fbc283a1b76f4c7ce1db19231b5d8c4a43118370b4990f1838a301509`. Raw controls, complete command/source snapshots and
compressed derived native IR are retained under the cited run.
[Counts](common-context-20261015-counts.csv),
[transport](common-context-20261015-transport.csv),
[contexts](common-context-20261015-contexts.csv),
[initial refusals](common-context-20261015-ordinary-kfunc-refusals.csv),
[registry](common-context-20261015-registry.csv),
[all prototypes](common-context-20261015-prototypes.csv),
[per-CPU layout](common-context-20261015-percpu.csv),
[inputs](common-context-20261015-inputs.csv).
