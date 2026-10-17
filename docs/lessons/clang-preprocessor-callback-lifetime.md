# Preprocessor callback state must outlive the plugin action

The [source-context contract step/CSVs](../../experiments/p-asm-files/native-context-contracts-20261017/analysis.md)
initially stores capture state inside a Clang18 `PluginASTAction` and gives its
preprocessor callback a reference to that state. Real configured-source
capture segfaults in `MacroExpands`. The consumer and preprocessor callback
have lifetimes independent of the action object; sharing an owned state
between them removes the crash. Both configured source units and13 family
controls then complete. This changes compiler bookkeeping, not kernel code.

The initial crash, source capture recipes and corrected controls are retained
under `results/p-native-context-20261017/`. A second invocation accidentally
starts before its replacement plugin finishes building and uses the old
binary; retain it separately. Finish building a plugin before invoking its
consumer, and keep callback state alive for that consumer's entire lifetime.
