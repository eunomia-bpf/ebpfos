"""Prepare an unchanged Native definition with the existing component builder."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
TREE = Path('/workspaces/store/trees/edit-loop-native')
OUT = TREE/'inputs/correctness/final-image-20261202/movss-native'
FUNCTION = 'hw_breakpoint_exceptions_notify'
SOURCE = ROOT/'kernel/arch/x86/kernel/hw_breakpoint.c'
RECIPE = TREE/'build/arch/x86/kernel/.hw_breakpoint.o.cmd'
COMPONENT = dict(id='movss-native', members=[FUNCTION], entry_points=[FUNCTION],
                 entry_bindings=[dict(function=FUNCTION, target=FUNCTION)])
CONFIG = dict(source_tree=str(ROOT/'kernel'), build=str(TREE/'build'),
              module='movss_native', codegen=str(TREE/'compiler/bpf-codegen'),
              pahole=str(TREE/'pahole'),
              translation_units=[dict(source=str(SOURCE), recipe=str(RECIPE))])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['dry-run', 'prepare'])
    args = p.parse_args()
    command = [sys.executable, str(Path(__file__).resolve()), args.mode]
    inputs = [SOURCE, RECIPE, TREE/'inputs/aot.bzImage', TREE/'inputs/native.bzImage',
              TREE/'compiler/bpf-codegen', TREE/'pahole']
    record = dict(command=command, commit=subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        component=COMPONENT, source=CONFIG, output=str(OUT), guest_runs=0,
        missing=[str(path) for path in inputs if not path.exists()])
    if record['missing']:
        raise SystemExit(json.dumps(record))
    if args.mode == 'dry-run':
        from tools.componentizer.native_set.compile_original_unit import recipe_commands
        from tools.eval.composition.alternate import scan
        record.update(recipe_commands=len(recipe_commands(RECIPE)),
                      source_definitions=sum(row[0] == FUNCTION for row in scan(SOURCE.read_text())),
                      image_build=False, guest=False)
        print(json.dumps(record, indent=2))
        return
    from runtime.link.native_component import NativeComponent
    OUT.mkdir(parents=True, exist_ok=True)
    description = OUT/'source.json'
    description.write_text(json.dumps(CONFIG, indent=2)+'\n')
    (OUT/'execution.json').write_text(json.dumps(record, indent=2)+'\n')
    NativeComponent.build(COMPONENT, description, work=OUT/'work', out=OUT/'package')
    record['package'] = str(OUT/'package')
    (OUT/'execution.json').write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
