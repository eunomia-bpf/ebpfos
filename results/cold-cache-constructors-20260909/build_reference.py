"""Build host-only references from the original authenticated LLVM artifacts."""
from pathlib import Path
import subprocess

out = Path('/tmp/cold-ctor-source-reference')
out.mkdir(exist_ok=True)
names = ('anon_vma_ctor', 'init_once', 'sighand_ctor', 'radix_tree_node_ctor')
for version, suffix in (('v32', '-v32'), ('v82', '')):
    source = Path('.build/selfhost-successor-load-image-compiler-kvm-' + version) / 'successor.resolved.ll'
    extracted = out / ('constructors' + suffix + '.ll')
    subprocess.run(['llvm-extract', '--recursive', *['--func=' + n for n in names],
                    '-S', str(source), '-o', str(extracted)], check=True)
    ir = extracted.read_text()
    for name in names:
        ir += '\ndefine void @reference_' + name + '(ptr %object) {\n call void @' + name + '(ptr %object)\n ret void\n}\n'
    reference = out / ('reference' + suffix + '.ll')
    reference.write_text(ir)
    bitcode = reference.with_suffix('.bc')
    subprocess.run(['opt', '-strip-debug', str(reference), '-o', str(bitcode)], check=True)
    with (out / ('reference' + suffix + '-compile.log')).open('w') as log:
        subprocess.run(['clang', '-shared', '-fPIC', '-O2', str(bitcode), '-o',
                        str(reference.with_suffix('.so'))], check=True, stdout=log, stderr=subprocess.STDOUT)
