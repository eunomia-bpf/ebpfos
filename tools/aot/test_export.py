"""Reject the configuration mismatch observed in the first A1 image boot."""
import pytest
import subprocess

from tools.aot.elf import ELF
from tools.aot.export import source_layout


def test_source_and_image_member_layout(tmp_path):
    source, image = tmp_path/'source.config', tmp_path/'image.config'
    source.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=131\n')
    image.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=125\n')
    source_layout(source, image)
    image.write_text('# CONFIG_CGROUPS is not set\nCONFIG_PAHOLE_VERSION=125\n')
    with pytest.raises(ValueError, match='CONFIG_CGROUPS'):
        source_layout(source, image)


@pytest.mark.parametrize('error,tier', [('7', '1'), ('0', '9'), ('0', '1')])
def test_export_errors_raise_recorded_pipeline_bugs(tmp_path, error, tier):
    import gzip
    import json
    from runtime.link.pipeline import PipelineBug
    from tools.aot.export import collect

    source = tmp_path/'source.c'
    source.write_text('int body(void) { return 1; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    objects = tmp_path/'raw/run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(b'function,tier,load_error,verified_error\nbody,trusted,0,-13\n'))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(
        f'program,index,function,tier,error,file,bytes\nentry,0,body,{tier},{error},body.o,3\n'.encode()))
    (objects/'body.o.gz').write_bytes(gzip.compress(b'bad'))
    output = tmp_path/'output'
    with pytest.raises(PipelineBug):
        collect(tmp_path/'raw', output, native, None, None)
    receipt = json.loads((output/'aot-export.pipeline-bug.json').read_text())
    assert receipt['outcome'] == 'pipeline_bug'
    assert not (output/'manifest.json').exists()


@pytest.mark.parametrize('jit_error', [False, True])
def test_actual_jit_export_refusal_keeps_the_native_body(tmp_path, jit_error):
    import csv
    import gzip
    from runtime.link.pipeline import PipelineBug
    from tools.aot.export import collect
    source = tmp_path/'native.c';source.write_text('int body(void){return 1;}')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    raw = tmp_path/'raw/run';objects = raw/'objects';objects.mkdir(parents=True)
    (raw/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(
        b'function,tier,load_error,verified_error\nbody,trusted,0,-13\n'))
    (objects/'objects.csv.gz').write_bytes(gzip.compress((
        'program,index,function,tier,error,file,bytes,jit_error\n'
        f'entry-0,1,body,1,95,,0,{int(jit_error)}\n').encode()))
    output = tmp_path/'output'
    if jit_error:
        assert collect(tmp_path/'raw', output, native, None, None) == []
        row, = csv.DictReader((output/'functions.csv').open())
        assert row['load_tier'] == 'native' and row['reason'] == 'jit_export_errno_95'
    else:
        with pytest.raises(PipelineBug):collect(tmp_path/'raw', output, native, None, None)


def test_census_root_absent_from_native_still_enters_the_image(tmp_path):
    # This is a collector/linker ELF fixture, not a verifier or JIT receipt.
    import csv
    import gzip
    from pathlib import Path
    from tools.aot.export import collect
    from tools.aot.link import link

    root = Path(__file__).resolve().parents[2]
    tool = tmp_path/'objtool'
    tool.mkdir()
    subprocess.run(['make', '-s', '-C', root/'kernel/tools/objtool', 'O='+str(tool), '-j2'], check=True)
    source = tmp_path/'native.c'
    source.write_text('int resident(void) { return 1; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    '-c', source, '-o', native], check=True)
    assembly = tmp_path/'orphan.S'
    assembly.write_text('''
.section .text.orphan,"ax",@progbits
.globl orphan
.type orphan,@function
orphan:
push %rbp
mov %rsp,%rbp
mov $41,%eax
leave
ret
.size orphan,.-orphan
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
    exported = tmp_path/'orphan.o'
    subprocess.run(['clang-18', '-c', assembly, '-o', exported], check=True)
    raw = tmp_path/'raw'
    objects = raw/'run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(b'function,tier,load_error,verified_error\norphan,trusted,0,-13\n'))
    (objects/'orphan.o.gz').write_bytes(gzip.compress(exported.read_bytes()))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(
        ('program,index,function,tier,error,file,bytes\nentry-0,1,orphan,1,0,orphan.o,'+
         str(exported.stat().st_size)+'\n').encode()))
    config = tmp_path/'config'
    config.write_text('')
    entries = collect(raw, tmp_path/'objects', native, tool/'objtool', config)
    assert len(entries) == 1 and entries[0]['function'] == 'orphan' and entries[0]['new']
    output = tmp_path/'image.o'
    result = link(native, output, tmp_path/'tiers.csv', replacements=entries)
    assert result['trusted'] == 1 and result['native'] == 1
    source.write_text('extern int orphan(void),resident(void);int main(void){return orphan()!=41||resident()!=1;}')
    subprocess.run(['clang-18', '-no-pie', source, output, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_exporter_failure_cannot_publish_an_empty_or_stale_manifest(tmp_path):
    import gzip
    from runtime.link.pipeline import PipelineBug
    from tools.aot.export import collect
    raw = tmp_path/'raw/run'
    raw.mkdir(parents=True)
    (raw/'export.rc.gz').write_bytes(gzip.compress(b'2\n'))
    output = tmp_path/'output'
    output.mkdir()
    (output/'manifest.json').write_text('[]\n')
    with pytest.raises(PipelineBug) as error:
        collect(tmp_path/'raw', output, tmp_path/'unused-native', None, None)
    assert error.value.__cause__.returncode == 2
    assert not (output/'manifest.json').exists()


@pytest.mark.parametrize('tier,error', [('native', -95), ('pipeline_bug', -2), ('trusted', -13)])
def test_empty_export_requires_success_or_a_real_jit_verdict(tmp_path, tier, error):
    import csv
    import gzip
    from runtime.link.pipeline import PipelineBug
    from tools.aot.export import collect
    source = tmp_path/'native.c'
    source.write_text('int body(void) { return 1; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    objects = tmp_path/'raw/run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(b'program,index,function,tier,error,file,bytes\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(
        f'function,tier,load_error,verified_error\nbody,{tier},{error},-13\n'.encode()))
    output = tmp_path/'output'
    if tier != 'native':
        with pytest.raises(PipelineBug):
            collect(tmp_path/'raw', output, native, None, None)
        assert not (output/'manifest.json').exists()
    else:
        assert collect(tmp_path/'raw', output, native, None, None) == []
        records = list(csv.DictReader((output/'functions.csv').open()))
        assert records[0]['load_tier'] == 'native'
        assert records[0]['reason'] == 'jit_errno_-95'


@pytest.mark.parametrize('drivers,block', [
    ('# CONFIG_BLOCK is not set\n', False),
    ('CONFIG_BLOCK=y\nCONFIG_VIRTIO_PCI=y\nCONFIG_VIRTIO_BLK=m\n', False),
    ('CONFIG_BLOCK=y\nCONFIG_VIRTIO_PCI=m\nCONFIG_VIRTIO_BLK=y\n', False),
    ('CONFIG_BLOCK=y\nCONFIG_VIRTIO_PCI=y\nCONFIG_VIRTIO_BLK=y\n', True),
])
def test_export_cli_preserves_inputs_without_guest_block_drivers(tmp_path, monkeypatch, drivers, block):
    import json
    import sys
    from tools.aot import export
    source = tmp_path/'source.c'
    obj = tmp_path/'source.o'
    source.write_text('int root(void){return 1;}')
    subprocess.run(['clang-18', '-target', 'bpf', '-c', source, '-o', obj], check=True)
    plan = tmp_path/'image.tsv'
    plan.write_text('source.o\troot\troot\tauto\t-\n')
    files = {'source.o': str(obj), 'image.tsv': str(plan)}
    (tmp_path/'files.json').write_text(json.dumps(files))
    config = tmp_path/'config'; config.write_text(drivers)
    seen = []
    def guest(work, out, image, inputs, launch, label, **kwargs):
        assert inputs['source.o'] == obj and inputs['image.tsv'] == plan
        assert inputs['image_export'] == tmp_path/'driver'
        assert '/image_export /image.tsv' in launch
        seen.append(kwargs['block_inputs'])
    monkeypatch.setattr(export, 'guest', guest)
    monkeypatch.setattr(export, 'wait_for_guest_memory', lambda: None)
    monkeypatch.setattr(export, 'collect', lambda *args, **kwargs: [])
    argv = ['export', '--files', str(tmp_path/'files.json')]
    for flag, path in [('driver', tmp_path/'driver'), ('kernel-image', tmp_path/'bzImage'),
                       ('run', tmp_path/'run'), ('output', tmp_path/'out'),
                       ('native', tmp_path/'native.o'), ('objtool', tmp_path/'objtool'),
                       ('config', config), ('source-config', config)]:
        argv += ['--'+flag, str(path)]
    monkeypatch.setattr(sys, 'argv', argv)
    export.main()
    assert seen == [block]
