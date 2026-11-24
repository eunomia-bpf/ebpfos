# Missing case 5 userspace reproducers on will (RQ7)

Question: can the previously missing regression executables run inside and
outside the census-selected view?

Setup: c6426300d8's tracked overlayfs selftests, unchanged source and Makefile,
the installed host userspace compiler and libcap. The existing view command
now offers an explicit userspace-only build action, using two parallel make
workers and one output set at inputs/correctness/case5/overlayfs. It invokes
no Kbuild, headers build, image producer or kernel compiler. The view runner
stages these programs and their runtime dependencies through its existing
file map. Original retained executables and raw records remain untouched.

| Executable | Build | Inside/outside |
|---|---|---|
| dev_in_maps | Job 1425: build 0, ELF check 0, 21,400 bytes | Not run |
| set_layers_via_fds | Job 1425: build 0, ELF check 0, 135,072 bytes | Not run |
| CVE-2023-0386 | Public FUSE reproducer still to prepare | Not run |
| CVE-2022-0847 | Public disposable-file reproducer still to prepare | Not run |
| CVE-2016-5195 | Public disposable-file reproducer still to prepare | Not run |

The old mremap_vdso SKIP remains a SKIP. Compilation is not execution or
defect reproduction. Runtime tier flags must come from normal admission and
the actual loaded-program receipts; the old trusted view is not relabelled
verified. Guest data disk and the original view runtime package are absent
on will at intake, so no guest is submitted from this preparation.

Job 1425/trial1795548295206848252 ran committed 3057a71301 and returned 0.
Both userspace compilations completed in under one second, in parallel with
the existing functional jobs and without a quiet marker. The compiler log,
make command, ELF descriptions and queue receipt accompany this report.
No reproducer was executed on the host. The shared code is committed before
the job, and the two binaries remain in the single canonical output set.
