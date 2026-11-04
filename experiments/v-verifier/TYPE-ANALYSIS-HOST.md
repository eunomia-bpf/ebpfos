# Source type/view host regressions

These six regression families test the retained C++ source/BTF and enclosing
view analyses. They insert no native cast, bind no kernel symbol and run no
substitution route. Read-only candidate discovery must preserve its input
bitcode byte-for-byte, including addresses, guards, stores and atomics. Source
type/return-view recovery adds descriptions, not verifier pointer authority.

The fixtures retain alias/CFG mutations, embedded union/bitfield exclusions,
anchored loop facts, finite-index choices, atomic/tag exclusions, genuinely
opaque returns, null guards and the source return-view carrier. Each family
also compares original source behavior on 2,000 host inputs. These are host
diagnostics, not stock admission, configured-image closure or KVM execution
evidence. Native Linux remains a separately run closure oracle.

Build from the current C++ sources:

```sh
build=.build/u-endstate-compiler/native-read-removal
python3 tools/compiler.py btf build-btf-types "$build"
python3 tools/compiler.py btf build-btf-container "$build"
clang++ -O2 -shared -fPIC tools/componentizer/source_return_types.cpp \
  $(llvm-config --cxxflags --ldflags --system-libs --libs core passes) \
  -o "$build/source_return_types.so"
for name in container_aliases union_containers loop_pointer_facts \
            member_pointer_facts void_pointer_facts; do
  python3 "experiments/v-verifier/test_$name.py" \
    --types "$build/btf-types.so" --container "$build/container-reads.so"
done
python3 experiments/v-verifier/test_source_return_types.py --build "$build"
```

Frozen native-cast plugin/control options and helper stubs are removed. Their
prior measurements are [history](../../archive/history/toolchain-before-end-state/v-native-read-trials/README.md).
All six current families pass, including unchanged read-only IR, with 12,000
host input cases. ELF/entrypoint checks, the runtime reference model and 154
M2 host tests also pass. Raw: `results/u-native-view-removal-20261007.tar.gz`.
This removal adds zero compiled/admitted/running source closures. The latest
M2 committed lower bound is 40/21,462; all-eBPF boot remains untested.
