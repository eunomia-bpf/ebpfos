"""Reuse UC1's completed source/ABI results for the common frame cohort.

The archived source-result records remain the compiler outcomes. Materialize
only their already-packaged ABI modules, then let the existing census close
imports and run the selected backend. This does not assign admission tiers.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from runtime.link.pipeline import run
from tools.aot.build import compile_pass
from tools.aot.census import prepare
from tools.aot.link import write_tiers
from tools.aot.prepare_image_inputs import prepare_entry
from tools.aot.reemit import PREPARATION_FIELDS


def materialize(config):
    retained, standalone = (Path(config[key]) for key in ('retained', 'standalone'))
    standalone.mkdir(parents=True, exist_ok=True)
    records = []
    for inventory in sorted(retained.glob('source-inventory-*.tsv')):
        module = inventory.stem.removeprefix('source-inventory-')
        with inventory.open() as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                folder = retained/(module+'_'+row['id'])
                records.append(json.loads((folder/'source-result.json').read_text()))

    def restore(record):
        original = retained/str(record['id'])
        folder = standalone/str(record['id'])
        folder.mkdir(exist_ok=True)
        source = folder/'source.bc'
        if not source.exists():
            temporary = folder/'source.bc.new'
            with gzip.open(original/'source-abi.bc.gz', 'rb') as stream, temporary.open('wb') as output:
                shutil.copyfileobj(stream, output)
            temporary.replace(source)
        load = folder/'load.bc'
        if not load.exists():
            os.link(source, load)
        command = json.loads((original/'package.json').read_text())
        section = command[command.index('--native-entry')+1] if '--native-entry' in command else ''
        return dict(id=record['id'], function=record['function'], native_sections=section,
                    status='prepared', error='')

    with ThreadPoolExecutor() as workers:
        packaged = list(workers.map(restore, records))
    write_tiers(standalone/'preparation.csv', packaged, fieldnames=PREPARATION_FIELDS)
    (standalone/'providers.json').write_text(json.dumps({
        record['function']: str(standalone/str(record['id'])/'load.bc')
        for record in records}, indent=2)+'\n')
    (retained/'compilation.json').write_text(json.dumps(records, indent=2)+'\n')


def emit(config):
    compiler = Path(config['compiler'])
    compiler.parent.mkdir(parents=True, exist_ok=True)
    compile_pass(ROOT/'tools/aot/census_unit.cpp', compiler, plugin=False, libraries=('all',),
                 extra_flags=('-I'+str(ROOT/'kernel/tools/lib'),
                              '-I'+str(ROOT/'kernel/tools/include'), config['libbpf'],
                              '-lelf', '-lz', '-lzstd'))
    standalone = Path(config['standalone'])
    with Path(config['bindings']).open() as stream:
        bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                    for row in csv.DictReader(stream)}

    def finish(entry):
        entry = prepare_entry(entry, bindings, codegen=Path(config['codegen']))
        folder = Path(entry['object']).parent
        run(folder, 'strip-debug', ['llvm-strip-18', '--strip-debug', entry['object']])
        (folder/'load.bc').unlink()
        return entry

    prepare(config['retained'], config['native'], config['output'], compiler,
            Path(config['codegen']), jobs=len(os.sched_getaffinity(0)),
            reuse_prepared=standalone, reemit_codegen=True,
            providers=standalone/'providers.json',
            native_symbols=Path(config['retained'])/'native-symbols.txt', finalize_entry=finish)


def native(config):
    """Relink the retained native pair with the normal boot-capture producer."""
    settings = config['native_capture']
    output, source, work = (Path(settings[key]) for key in ('output', 'source', 'work'))
    output.mkdir(parents=True, exist_ok=True)
    plugin = output/'init-sections.so'
    compile_pass(ROOT/'tools/aot/function_sections.cpp', plugin)
    header = source/'include/linux/bpf_native_seq.h'
    original = header.read_text()
    try:
        for arm, floor in (('before', 16), ('after', 8)):
            folder = output/arm
            folder.mkdir(exist_ok=True)
            header.write_text(original.replace('alignment = max_t(u32, alignment, 8);',
                                               f'alignment = max_t(u32, alignment, {floor});', 1))
            capture = dict(native_object=str(folder/'native.o'), capture_native=True,
                           lto_pass=str(plugin))
            (folder/'link.json').write_text(json.dumps(capture, indent=2)+'\n')
            (work/'vmlinux.o').unlink(missing_ok=True)
            run(folder, 'native-build', ['make', '-C', source, 'O='+str(work), 'LLVM=-18',
                '-j'+str(settings['jobs']), 'PAHOLE='+settings['pahole'], 'KCFLAGS=',
                'LD='+str(ROOT/'tools/aot/ld.py'), 'bzImage', 'vmlinux'],
                environment={'AOTLINK_CONFIG': str(folder/'link.json')})
            shutil.copyfile(work/'vmlinux', folder/'vmlinux')
            shutil.copyfile(work/'arch/x86/boot/bzImage', folder/'bzImage')
            shutil.copyfile(work/'.config', folder/'kernel.config')
            print('native '+arm+' complete', flush=True)
    finally:
        header.write_text(original)


def captures(config):
    """Load the actual failing init bodies, then boot the existing workloads."""
    from runtime.link.image import prepare as prepare_image
    from tools.aot.frames import frames
    from tools.aot.prepare import prepare as prepare_export
    from tools.eval.whole_image.image_workloads import run as workloads
    settings = config['native_capture']
    output, raw = (Path(settings[key]) for key in ('output', 'results'))
    inputs = output/'focused-inputs'
    inputs.mkdir(exist_ok=True)
    entries = json.loads((Path(config['output'])/'entries.json').read_text())
    selected = [entry for entry in entries if entry['target'] in settings['targets']]
    prepare_image(selected, inputs, frame_reader=frames)
    (inputs/'entries.json').write_text(json.dumps(selected)+'\n')
    prepare_export(inputs, inputs/'export')
    for arm in ('before', 'after'):
        folder = output/('export-'+arm)
        folder.mkdir(exist_ok=True)
        run(folder, 'capture-export', [sys.executable, '-u', '-m', 'tools.aot.export',
            '--files', inputs/'export/files.json', '--constant-pools', inputs/'export/pools.json',
            '--driver', settings['driver'], '--kernel-image', output/arm/'bzImage',
            '--run', raw/arm, '--output', folder, '--native', output/'before/native.o',
            '--objtool', Path(settings['work'])/'tools/objtool/objtool',
            '--config', output/arm/'kernel.config',
            '--source-config', output/arm/'kernel.config', '--memory-mib', '4096'])
    control = json.loads(Path(settings['control_config']).read_text())
    control.update(native_image=str(output/'before/bzImage'),
                   aot_images={'after-native': str(output/'after/bzImage')},
                   mode='native-boot-capture-correctness-control')
    with tempfile.TemporaryDirectory(prefix='uc1-capture-workloads-', dir='/var/tmp') as temporary:
        workloads(control, raw/'native-workloads', Path(temporary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('materialize', 'emit', 'native', 'captures'))
    parser.add_argument('--config', type=Path,
                        default=Path(__file__).with_name('prepare-config.json'))
    arguments = parser.parse_args()
    config = json.loads(arguments.config.read_text())
    print(arguments.phase+' starting', flush=True)
    {'materialize': materialize, 'emit': emit, 'native': native,
     'captures': captures}[arguments.phase](config)
    print(arguments.phase+' complete', flush=True)


if __name__ == '__main__':
    main()
