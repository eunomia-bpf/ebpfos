# Component producer 2546

Job 2546 returned 1 after 1.342500338 s. Its ended worker CC/LD/AR line counts are 0/0/0. The producer attempted the new component frontend once and produced no source bitcode or component entry. It ran no guest, image/Native build, kernel link or tool build.

The exact frontend command loads the existing source-declarations.so twice: as the Clang AST declaration plugin and as an LLVM pass plugin. The latter reports “Plugin entry point not found”. The retained binary has the AST registration but no llvmGetPassPluginInfo export. Current source_type_command assumes the combined plugin interface; the restored binary predates that interface. This is a host producer invocation mismatch, not a C error, verifier refusal or application result. The unrelated header warnings and complete failed command are retained in frontend.log.gz.

The correction will make the producer's plugin roles explicit for this existing frontend-only binary. Its AST capture remains requested; no tool is rebuilt and no newer plugin is substituted. Component behavior, rule contracts, frozen image and measurement settings remain unchanged. The per-request context/handoff, destructor context, whole-ext4 and rollback coverage remain open; no loading or execution is claimed.
