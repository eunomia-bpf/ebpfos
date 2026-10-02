# Generated file I/O above the frame quantum, 2026-10-02

The generated file wrapper can process at most 65,536 bytes per call. A prior
KVM run showed that a 131,072-byte `/dev/zero` read returned only 65,536 bytes
through the component, while native Linux returned 131,072. The generic L1
file route now sends an oversized read, read_iter or write to the original
callback **before** entering the provider. It never retries natively after
provider effects. Calls within the quantum retain their component route.

On the clean committed kernel `7.1.8-00224-g2ae23dc8ff87` in real KVM, the
unchanged-source generated package passed the stock verifier and live
null/zero/full takeover, fault fallback and return to native. At 65,536 bytes,
scalar and vectored zero reads and a null write completed in the component
phase with zero new native entries. At 131,072 bytes, all returned the full
count: the route recorded two native zero entries (read and readv) and one
native null entry (write). The page-fault checks also passed in both runs.

Raw build, BTF sealing and guest logs:
`results/m3-char-native-cap-20261002/{kernel-build-clean.log,generated-clean-64k/,generated-clean-128k/}`.
Incremental cost: zero new effects, zero arch headers, zero driver code;
13 generic kernel lines (including the UAPI quantum) and char oracle/runner
coverage. This preserves Linux results for oversized calls by using native
execution; it does not provide component ownership beyond 65,536 bytes or a
source-resumable continuation contract. The provider does not use an arena.
