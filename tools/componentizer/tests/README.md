# Compiler controls

The compiler-root controls live here: Python test drivers, their shared BTF/ELF
readers, and C++ fixtures. Tests for individual compiler stages remain beside
those stages. Source fixtures stay under `../idioms/fixtures` and `../fixtures`.

Run a driver directly with its required compiler tools, for example:

```sh
python3 tools/componentizer/tests/test_byval_arguments.py \
  --plugin /var/tmp/compiler/abi.so --units /var/tmp/compiler/units \
  --linker /var/tmp/compiler/linker --out /var/tmp/byval-control
python3 tools/componentizer/tests/test_binding_domains.py /var/tmp/compiler/binding-domains
```

Each driver's `--help` lists its inputs. Some historical differential controls
require distinct pre-change and post-change plugins; using the current plugin
for both inputs does not reproduce their historical experiment. The
[relocation report](../../../archive/experiments/org-20261025/componentizer-tests/analysis.md)
records the matched current-tool checks, including unchanged failures.
