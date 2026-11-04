# A guest TeX cache missed a newly used font

The pointer/TSO paper built on the host, but its KVM build failed because the
older packaged Tectonic cache lacked `cmr8.pfb`. The guest could not resolve
the font bundle's host name. Lean and both native examples passed in that
same run; their success did not make the PDF build pass. The raw failure is
`results/formal-obligations-final/proof/paper-build.log.gz`.

Package the cache populated by the current successful host paper build with
the guest's TeX runtime, then build the paper without network access. Keep
the initial failure and the repaired guest result separately. A cache from an
earlier paper is not a complete dependency set for updated LaTeX. This is
separate from the fresh-output-directory fix in `stale-output-files.md`.

The first paper-only retry also removed the Lean runtime that had provided
GNU make's ELF loader and libc. The binary was present but reported
`/make: not found`; that raw error is under
`results/formal-obligations-paper-cache/paper/`. A small explicit make runtime
plus the warm font cache repairs the independent paper input bundle. The
paper then passes in `results/formal-obligations-paper-complete/paper/`.
