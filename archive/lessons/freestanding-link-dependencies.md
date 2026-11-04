# Host builds concealed unavailable freestanding library calls

A loader compiled against host libc can pass while the actual static boot-stage link fails. Its supported library surface is determined by the stage’s real flags and headers.

## What happened

An earlier mismatch on 2026-09-20 went in the other direction: the nolibc compiler-service build obtained the `ioctl` declaration from its forced headers, while the host-header build failed an implicit declaration under `-Werror`. The [September 20 compiler-service include repair](https://github.com/eunomia-bpf/ebpfos/commit/23a11d5d13c6a603eca94b0cbe8a534b2d54f435) adds `<sys/ioctl.h>` explicitly. Its full body reports both the production nolibc build and two host PointerProvenance compile checks passing, while retaining a separate sidecar-schema failure. The one-file patch has no named raw result or KVM run. The [whole production build script](https://github.com/eunomia-bpf/ebpfos/blob/23a11d5d13c6a603eca94b0cbe8a534b2d54f435/scripts/build-upstream-jit-compiler.sh) force-includes nolibc and uses `-Os -nostdlib -static -Wall -Wextra -Werror`; its implicit declaration coverage therefore differs from ordinary host includes.

On 2026-09-22 [commit 95c63cdd](https://github.com/eunomia-bpf/ebpfos/commit/95c63cdd) reproduced the stage link with -Os -nostdlib -static and nolibc: qsort and strcspn were unresolved. It separately found no provider/continuation binding fields in the then-live publication UAPI. [commit 8fc93d19](https://github.com/eunomia-bpf/ebpfos/commit/8fc93d19) and [commit 71504216](https://github.com/eunomia-bpf/ebpfos/commit/71504216) repaired freestanding support and replaced sort/scan with bounded local implementations. This was link evidence, not a KVM workload result.

The September 22 [a1ab05a7 correction](https://github.com/eunomia-bpf/ebpfos/commit/a1ab05a71c8ac0c3554e00cf74e1d04ec95eb916) replaced that reproduction with the actual donor-loader build script. The report distinguished the real compile failures: implicit declarations of qsort/strcspn and an unavailable PRIu64 macro, rather than describing every error as an unresolved link symbol. The fixture generated the needed contract constants with the existing emitters, invoked the production script and printed success only when that build succeeded. Its failed-build path retained the raw compiler errors and the separate publication-structure diagnosis. This is the commit's attributed build diagnosis and inspected fixture change, with no named new KVM execution or raw run supplied here. [Whole corrected script](https://github.com/eunomia-bpf/ebpfos/blob/a1ab05a71c8ac0c3554e00cf74e1d04ec95eb916/tests/component-provider-oracle/run-package-link-abi.sh).

A second September 20 include omission recurred after adding a repeated-placement count: [c9390832](https://github.com/eunomia-bpf/ebpfos/commit/c9390832b026fc827eea6aeb7d86345e944286ff) adds `<stdlib.h>` for `atoi()`. Its full body reports the implicit declaration under `-Werror=implicit-function-declaration`; the complete one-line source patch changes no parsing or execution semantics. The earlier [negative-control repair](https://github.com/eunomia-bpf/ebpfos/commit/ed7c089825131cf07eaf6994c245b5f789d2d8c2) had kept that build error separate from its repaired IR-shape assertions. The include repair names no raw build log or KVM rerun. It closes a C declaration defect, not the remaining compiler fixture/API errors or proof of the repeat-count input contract.

## Root cause

Inference from the [September 20 compiler-service include repair](https://github.com/eunomia-bpf/ebpfos/commit/23a11d5d13c6a603eca94b0cbe8a534b2d54f435): a declaration supplied transitively or by a forced stage header concealed a missing direct source include. This was an observed host compilation error, distinct from the later stage library-surface errors and from a verifier rejection. Passing one build environment did not establish that the same source declared every API it used in the other.

The package module relied on host-library operations absent from its deployed environment. The separate UAPI gap could not be repaired merely by linking.

## Options and trade-offs

Adding the API's own header is inexpensive and preserves the same operation in both supported historical builds. Relying on forced/transitive declarations saves one include but makes source validity depend on that recipe. Weakening `-Werror` would conceal the diagnostic without supplying a correct declaration. Checking both real recipes costs host compilation rather than KVM time and changes neither Linux behavior, stock verifier rules nor product performance. Today product compiler code remains C++ with the libbpf C API; the retired native C service is historical evidence only. [September 20 compiler-service include repair](https://github.com/eunomia-bpf/ebpfos/commit/23a11d5d13c6a603eca94b0cbe8a534b2d54f435), [Design Compilation](../../docs/design.md).

Adding libc expands the bootstrap closure and footprint. Small faithful bounded operations reduce dependencies but need ordering/duplicate semantics preserved. Compiling the real loader’s complete dependencies fits the present design at greater compiler effort. Host tests remain useful diagnostics; they cannot establish stock admission, boot execution or performance.

A copied flag set is inexpensive for isolation but can omit sources, generated contracts or flags from the deployed build; its failure then describes the reproduction. Calling the real build script costs setup and compilation work but reports the stage that actually fails and naturally stops reporting a repaired blocker. Compilation errors, link errors and absent publication fields need separate remedies. This adds no verifier rule or runtime-performance claim and supports [P8/P9](../../docs/design.md) without keeping the old native donor loader. [Production-build correction](https://github.com/eunomia-bpf/ebpfos/commit/a1ab05a71c8ac0c3554e00cf74e1d04ec95eb916).

## Decision and rule location

The compiler service includes `<sys/ioctl.h>` explicitly; both historical build checks are reported repaired. No guest result follows from that source include. [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) and [Design Compilation/Bootstrap](../../docs/design.md) own current build-versus-execution scope, without creating another header inventory gate. [September 20 compiler-service include repair](https://github.com/eunomia-bpf/ebpfos/commit/23a11d5d13c6a603eca94b0cbe8a534b2d54f435).

[Design Bootstrap/P8](../../docs/design.md) owns compiled loader dependencies; [AGENTS.md](../../AGENTS.md) requires real execution evidence. The historical nolibc link defect was repaired; full compiled loader closure remains open.

## Notice it early

Compile through each supported actual recipe when adding an API call, and retain the implicit-declaration error separately from link errors or sidecar-schema failures. Read direct includes alongside forced headers before diagnosing the function as unavailable. These are proposed diagnostics for the reported mismatch, not checks rerun by this audit. [September 20 compiler-service include repair](https://github.com/eunomia-bpf/ebpfos/commit/23a11d5d13c6a603eca94b0cbe8a534b2d54f435).

Compile and link through the deployed build script early, with its generated headers. Preserve the first compiler diagnostic as well as unresolved link symbols; confirm that the diagnostic check becomes successful when the real stage builds. Test the real publication structure independently of provider preparation.

When a new API call extends a previously passing C diagnostic, include that API's declaration and rerun its actual build recipe. A neighboring compiler-test assertion repair can leave this build failure untouched; report those outcomes separately. This is an attributed historical repair, not a build run here. [atoi include repair](https://github.com/eunomia-bpf/ebpfos/commit/c9390832b026fc827eea6aeb7d86345e944286ff).

## Native pipe observer recurrence, October 10

The [moved-page append prototype](../../experiments/proto/archive/process-versions/splice-moved-page-append/analysis.md)
first failed its real Kbuild compile at `probe.c:54:13`: implicit declaration
of `page_ref_count`, under `-Werror=implicit-function-declaration`. Including
`pipe_fs_i.h` did not declare that API; adding its own `linux/page_ref.h`
header repaired the build without relaxing warnings. The original failed
source and compiler output are compressed under
`results/px1-splice-moved-page-append-20261010a/`; no client or guest ran in
that attempt. The corrected build's first KVM execution passed 48 actual
pipe cases under `results/px1-splice-moved-page-append-20261010b/`. The linked
analysis and adjacent CSV cover both attempts. The compile repair establishes
a declaration, while the separate guest output establishes the measured
pipe behavior; neither is stock BPF admission.
