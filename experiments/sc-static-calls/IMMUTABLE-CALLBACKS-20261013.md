# Immutable callback objects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Use a definite constant object's complete callback initializer, including actual getter arguments; retain its BTF field prototype | Original gain: WK pending; shared controls admit before/after | 9,216 native/eBPF matches in each arm; 11 boundary controls and existing callback suite pass; canonical stock verification 509→503 instructions |

The immutable getter now calls its exact target, removing one generated
dispatcher (28→27 loaded functions; 1,766→1,722 JIT bytes). Mutable,
externally initialized, volatile, atomic, partial and out-of-bounds loads,
discovery-only object partitions and incompatible BTF targets stay refused.
The object proof does not close public receiver domains or unrelated mutable
fields; the five largest hubs remain open. Their overlapping WK barriers
are 13,270–13,277 compiled functions each, including 1,584–1,586 CORE paths.

No kernel, native entry, KOperation, verifier-budget change or full run.
Raw: `results/sc-immutable-callbacks-20261013/`, retaining both successful
arms and failed host setup attempts. Execution image `11d33b167c3e`;
canonical stock admission also passes. [Key data](immutable-callbacks-20261013.csv)
and [all paired observations](immutable-callbacks-pairs-20261013.csv).
