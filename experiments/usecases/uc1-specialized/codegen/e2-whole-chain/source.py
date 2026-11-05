"""Reconstruct E2 inputs with upstream Kbuild and the existing chain generator."""
import gzip
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE/'config.json').read_text())
RAW = ROOT/'results/uc1-specialized/codegen/e2-reconstruction'


def command(name, arguments, **kwargs):
    RAW.mkdir(parents=True, exist_ok=True)
    arguments = list(map(str, arguments))
    with (RAW/(name+'.log')).open('w') as stream:
        stream.write(json.dumps(arguments)+'\n')
        stream.flush()
        subprocess.run(arguments, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, **kwargs)


def main():
    settings = CONFIG['reconstruction']
    work, retained = Path(settings['work']), Path(settings['retained'])
    work.mkdir(parents=True, exist_ok=True)
    retained.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(settings['config'], work/'.config')
    make = ['make', '-C', settings['source'], 'O='+str(work), 'LLVM=-18',
            '-j'+str(settings['jobs']), 'PAHOLE='+settings['pahole']]
    command('olddefconfig', [*make, 'olddefconfig'])
    flags = Path(settings['native_flags']).read_text().strip()
    command('linux-objects', [*make, 'KCFLAGS='+flags, *settings['objects']])
    source = work/'source.bc'
    command('link-source', ['llvm-link-18', *(work/name for name in settings['objects']),
                            '-o', source])
    chain = work/'chain.bc'
    command('extract-chain', ['llvm-extract-18', '--recursive', '--keep-const-init',
        '--func='+CONFIG['root'], '--func=vfs_read', '--func=shmem_file_read_iter',
        '--glob=shmem_file_operations', source, '-o', chain])
    tool = work/'version-object'
    llvm_flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags',
        '--ldflags', '--system-libs', '--libs', 'core', 'irreader', 'bitwriter',
        'analysis', 'transformutils', 'passes'], text=True))
    command('build-generator', ['clang++-18', '-O2',
        ROOT/'tools/componentizer/component_link/version_object.cpp', '-o', tool,
        *llvm_flags])
    assumed, optimized = work/'assumed.bc', work/'specialized.bc'
    fact = CONFIG['assumption']
    field = ':'.join(map(str, [fact['function'], fact['argument'],
                              fact['byte_offset'], fact['value']]))
    command('generate', [tool, chain, assumed, 'uc1_e2_', '--share-data',
        '--constant-field='+field, '--inline-chain='+CONFIG['root']])
    command('optimize', ['opt-18', '-passes=default<O2>', assumed, '-o', optimized])
    for path in (chain, optimized):
        with path.open('rb') as source_stream, gzip.open(retained/(path.name+'.gz'), 'wb') as output:
            shutil.copyfileobj(source_stream, output)
    shutil.copyfile(work/'.config', retained/'kernel.config')
    print('Linux chain and specialized IR retained', flush=True)


if __name__ == '__main__':
    main()
