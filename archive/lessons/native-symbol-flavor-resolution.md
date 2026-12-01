# A native symbol was mistaken for a type flavor

libbpf resolves a kfunc declaration after removing its last valid `X___Y`
suffix. A real native symbol can contain that spelling. Importing its literal
name then looks up a shortened, nonexistent symbol even when the complete
function is present and registered.

The [eleven-root paired check and CSV](../archive/experiments/u-imports/literal-native-imports-20261014/analysis.md)
find the two real lock exports in WK125904's image. Ten imports shorten
`__ebpfos_native_abi___mutex_unlock_slowpath` to `__ebpfos_native_abi`; the
other shortens its native unit name to `__ebpfos_native_live`. The compiler
adds a final flavor during BPF name emission, leaving the full native symbol
as libbpf's lookup key. All eleven lookup failures clear; later caller/type
failures still reject every complete load. The stock scalar control admits
and matches 2,048 separate-native records. Raw:
`results/u-literal-native-imports-20261014/`.

Check the actual ELF/BTF symbol and the name libbpf resolves before repairing
registration. The generic rule lives in
[native_import_names.h](../../tools/componentizer/native_import_names.h),
applied by final subprogram emission after source/prototype analysis. Native
IDs, prototypes, annotations, source instructions and write authority remain
unchanged. Unmarked user flavors retain their meaning; collisions refuse.
This namespace repair adds no pointer trust or lifetime fact, verifier
exception, budget, native entry or KOperation. Current safety/evidence rules
remain in [CONTRIBUTING.md](../../CONTRIBUTING.md).

The [marked-call inventory controls/CSVs](../history/wk-runs/wk-native-import-inventory-20261014/analysis.md) find the same distinction in dependency accounting: comparing the local flavored declaration literally with NativeSet's actual target leaves a real import as an ordinary edge. Use the existing essential-name mapping only after requiring the direct marked `.ksyms` declaration; ordinary/mixed calls and definitions remain open. Nineteen native controls/eight extraction controls pass, with 15 unchanged bitcode units. The broader metadata-context fixture fails on both exact baseline and candidate and is not reported as passed. Raw failure, paired outputs and tested producer source remain beside the analysis; completed admission/closure flags stay unchanged pending rerun.

The [scheduler C-export activation/CSVs](../experiments/p-asm-files/scheduler-native-entry-20261017/analysis.md) repeats this failure at a second emission route: a C-exported library reaches ELF preparation without running subprogram finalization. Its two independently admitted scheduler bodies then fail native lookup before verification. Invoke the same final-name rule at ELF emission; do not rename registered native bodies or change their contracts. Eleven paired controls preserve executable sections and refuse collisions; the actual two-entry component retains all1,096 instruction bytes, admits and links together through the common controller. Native-equivalent complete BusyBox blocks and rollback are measured; individual entry hits remain unmeasured.

The [October20 whole-function link replay/CSV](../experiments/p-asm-files/ksym-unit-link-20261020/analysis.md) finds existing numeric-iterator `.ksyms` declarations coalescing with selected compiled Linux definitions, erasing the verifier iterator contract. Namespace these declarations before joining units, preserving their essential native names and BTF scopes; ordinary source calls still select the compiled bodies. The C++ census covers all 15,732 retained units; nine controls and 257 original-`strlen` KVM/native pairs pass. Keep the later `parameq` source-loop limit and the complete matched gains/losses in the CSV; repairing the symbol binding does not guarantee admission. Raw: `results/p-ksym-link-20261020/`.

The [changed Linux native-source versions/CSV](../experiments/v-linking/native-source-20261024/analysis.md) expose the same ELF/BTF naming distinction when a function version is renamed before optimization: renaming its LLVM symbol and debug linkage name still leaves pahole using the old debug function name. The first module loads but lookup refuses before journal creation. Rename both DISubprogram names with the emitted symbol, preserving the source declaration separately; two real Linux source versions then link, restore and retire through the same journal. Keep the failed KVM run under `results/v-native-source-20261024/run01/`; an ordinary module load alone is not a callable BTF binding.

P’s October25 [native result-comparison fixture/CSV](../experiments/p-asm-files/change-result-predicates-20261025/analysis.md) initially emits a standalone scalar-packet import without the standard final subprogram pass. Libbpf shortens packet___ebpfos; invoking that existing pass preserves the full native lookup name. The corrected fixture admits and matches 4,096 native-oracle runs; 8,192 native return/state pairs also pass. The complete study path already runs this finalizer, so no new name rule or contract is added. Raw `results/p-change-error-results-20261024/`.

The [October26 V resolved weak-definition run/CSV](../experiments/v-linking/f1-resolved-20261026/analysis.md) separates an ordinary module fallback from the stock whole-image winner. LLD marks the prevailing final definition with p and l; only that definition may supply the native version, and its original weak linkage remains unchanged. Its resolution rows follow LLVM InputFile symbol order: assembly references can repeat a linker name, so identify the defined IR symbol rather than merging flags by name. The stock target MC/parser registry must be initialized before reading an input with assembly; the first host controls caught its omission. Checking the final link catches a strong override added after preparation. This generic rule gains 238 native entries and 242 complete prepared selections in KVM, with no frozen-name loss or verifier change. The six image controls include bitcode/native overrides, a non-final weak input and an extra assembly reference; native bodies retain ordinary kernel trust.

The [October26 V source-intake comparison/CSV](../experiments/v-linking/f1-source-closure-20261026/analysis.md) finds existing source definitions absent from the prepared entry list. LLVM's numeric suffixes depend on module link order: select the actual declaration by file, line, C name and compilation unit, then restore its symbol before code generation while LLVM preserves references. Recompile the configured C unit before interprocedural optimization to retain its complete source ABI; an optimized fast calling convention cannot supply that ABI. Public assembler names remain the archive lookup key when present, while the C declaration name supplies the type witness. The intermediate lookup incorrectly preferred debug implementation names and lost three syscall definitions; restoring exact public-symbol preference repairs that regression. Thirty real Clang/archive controls cover reordered static names, missing compilation units, assembler labels and typed aliases. Raw corrected and intermediate records remain under `results/v-f1-source-closure-20261026/`.

The [October26 V inliner-input readback/CSV](../experiments/v-linking/f1-inline-inputs-20261026/analysis.md) finds equal static C names conflated across optimizer outputs when a record omits its callee location. A record names LLVM globals in its actual optimizer input module; use that module's definition and DISubprogram, recovered from the successful compiler command, rather than guessing from the caller's filename. Copied records with indistinguishable bytes keep every plausible input, and conflicting declarations remain ambiguous. Thirty-seven source-unit controls and one association control pass. All twenty-three declaration ambiguities clear while all ninety-seven unresolved owners remain; two complete historical selections return against the same executed KVM journal with no frozen loss. The first control invocation lacked its extractor environment path and remains raw. This is source-unit readback, with no new kernel execution, generated instructions, ABI permission or verifier admission.

The [October26 V entry-alias readback/CSVs](../experiments/v-linking/f1-entry-aliases-20261026/analysis.md) finds forty-nine alias names for physical entries already switched by the F1 journal. Two have matching direct LLVM alias types; forty-seven are direct assignments parsed by LLVM MC. The named target must remain a simple C definition, and its final ELF address and size must equal the alias. An assembler assignment supplies no new prototype or callable permission; source-unit membership names the existing checked target entry once. Forty controls retain incompatible typed aliases and aliases overridden at another native address. The initial private fixture lost its target's ELF name and correctly supplied no equivalence; the passing fixture retains the named public target. Two complete historical selections return with zero frozen losses and no extra kernel execution.

The [RT proc root execution and owner-label CSVs](../archive/experiments/rt-linking/proc-root-data-20261027/analysis.md)
retain another numeric-label change after an export-only LTO rebuild. A full
ownership-record equality assertion stops on five already-refused device/BPF
rows whose secondary native owner labels change. All 6,754 keyed decisions
and all 313 complete requested rows remain equal. The reporting correction
retains literal old/new labels, every refusal and the stopped comparator;
it does not strip suffixes, claim those private objects are identical or
change the product ownership check. A changed private label alone is neither
a lost accepted binding nor permission to merge allocations. Actual source
identity remains necessary when a later accepted binding depends on it.

The [October 29 L2 repair](../../experiments/v-linking/l2-fix/analysis.md) exposes another native-import failure after separating private components: an emitted compiler helper has no implementation in the execution image's BTF. Link preparation now resolves every strong undefined object symbol using the existing essential-name rule, and permits absent weak imports. It also applies libbpf's native-data type comparison before preparing publication. Any refused import leaves its entire component native. Fixtures retain a separate valid component and cover missing strong imports, weak imports, flavored names and incompatible array descriptions. Raw load refusals remain under `results/compfix-l2/`.

The rung 1 full-source AOT export exposed the same binding problem inside a
carried assembly operand. The eBPF address import had the correct `ksym:name`
tag, but the native assembly emitter printed the compiler alias, so the
upstream JIT could not resolve it. Both forms now reuse the existing native
import-name reader. Function and global-address annotation controls retain
literal names and addends; the actual failing input exports through the
original guest after repair. This is a JIT/export control, not full-rung boot
evidence. The [PoC](../../experiments/aot/a3d/rung1/native-asm-bindings/analysis.md)
records the raw kernel diagnostic and the discarded memory-contract diagnosis.

The configured-source SECTION export also reached a live device table whose
name Linux removed from the final ELF and kallsyms. Its allocation still
existed, so retaining source metadata alone could not resolve the import.
Kbuild's final packaging, system-map filtering and the existing native relinker
now preserve device-table names. The original native object and source IR
remain unchanged; relinked oracle and export guest use the same image. The
focused actual JIT/export and final address comparison pass under
`results/section/device-symbols-kvm`; this does not establish the pending full
configured AOT boot.

The [rung6 full-source attempt](../../experiments/aot/a3d/rung6/full-source/analysis.md)
repeats this with an otherwise coherent native/LLVM capture: its frozen build
scripts still contained the older symbol filters. Global-VAR metadata and the
correct native-callee layout did not recover names removed before boot. The
actual native object retained the cstate and uncore table aliases, while the
guest could not resolve them. Reuse the committed final-packaging and system-map
repair in the captured producer source, then relink the matching oracle and
export engine. A successful native object build alone supplies no guest lookup
result.

Rung-1 AOT packaging also found address-taken original definitions emitted as
local BPF subprogram references. A translated body does not change Linux's
original function identity: reuse the shared address-import lowering for the
entry already identified by native ELF packaging, including aliases. Preserve
direct calls, private helper addresses and structural function operands.
An original definition's literal triple underscores are not an import flavor.
The [entry-address PoC](../../experiments/p-compiler/native-self-addresses/analysis.md)
loads and exports the actual failing bodies in their matching retained KVM
guest; it does not establish invocation or full-rung boot.
