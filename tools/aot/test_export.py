"""Reject the configuration mismatch observed in the first A1 image boot."""
import pytest
import subprocess

from tools.aot.elf import ELF
from tools.aot.export import source_layout


def test_source_and_image_member_layout(tmp_path):
    source, image = tmp_path/'source.config', tmp_path/'image.config'
    source.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=131\n')
    image.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=125\nCONFIG_EBPFOS_KOPERATION=y\n')
    source_layout(source, image)
    source.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=131\nCONFIG_EBPFOS_KOPERATION=y\n')
    image.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=125\n')
    source_layout(source, image)
    image.write_text('# CONFIG_CGROUPS is not set\nCONFIG_PAHOLE_VERSION=125\n')
    with pytest.raises(ValueError, match='CONFIG_CGROUPS'):
        source_layout(source, image)


@pytest.mark.parametrize('error,tier,load_tier', [('7', '1', 'trusted'), ('0', '1', 'diagnostic_pass'), ('0', '1', 'trusted')])
def test_export_errors_raise_recorded_pipeline_bugs(tmp_path, error, tier, load_tier):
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
    (objects/'loads.csv.gz').write_bytes(gzip.compress(f'function,tier,load_error,verified_error\nbody,{load_tier},0,-13\n'.encode()))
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
mov fixture_pool(%rip),%eax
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
    (objects/'loads.csv.gz').write_bytes(gzip.compress(b'function,tier,load_error,verified_error,program,verifier_log_level,rejection\n'
        b'orphan,trusted,0,-13,entry-0,5,"8: (79) r0 = *(u64 *)(r1 +0)\n'
        b"R1 invalid mem access 'scalar'\nprocessed 9 insns (limit 1000000)\n" b'"\n'))
    (objects/'orphan.o.gz').write_bytes(gzip.compress(exported.read_bytes()))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(
        ('program,index,function,tier,error,file,bytes\nentry-0,1,orphan,1,0,orphan.o,'+
         str(exported.stat().st_size)+'\n').encode()))
    config = tmp_path/'config'
    config.write_text('')
    pool = tmp_path/'producer/constants.o'
    pool.parent.mkdir()
    data = ELF.empty()
    section = data.add_section('.rodata.aot.fixture', (41).to_bytes(4, 'little'), flags=2, align=4)
    data.add_global('fixture_pool', section, size=4)
    data.write(pool)
    for _ in range(2):
        entries = collect(raw, tmp_path/'objects', native, tool/'objtool', config,
                          constant_pools={'entry-0': str(pool)})
    rejection = entries[0]['verifier_rejection']
    from tools.eval.whole_image.verifier_diagnostics import verifier_failure, classify
    prior = 'native function helper requires a complete memory contract\n'
    raw = prior + 'R2 !read_ok\nverification time 10 usec\nlibbpf: failed to load next object\n'
    assert verifier_failure(raw) == ('R2 !read_ok', None)
    model = 'The function formatter with variable args is unsupported.\n'
    assert verifier_failure(model + raw) == ('R2 !read_ok', None)
    assert verifier_failure(model + prior + 'verification time 1 usec\nstack depth 8\nprocessed 8 insns\n') == (prior.strip(), None)
    # A sole/last refusal remains real; a later program's log is not evidence
    # that this attempt recovered through the Native ABI model.
    assert verifier_failure(model + 'verification time 1 usec\nprocessed 0 insns\n' + raw) == (model.strip(), None)
    assert verifier_failure(model + 'verification time 1 usec\nprocessed 0 insns\n') == (model.strip(), None)
    assert classify(verifier_failure('verification time 1 usec\nprocessed 0 insns\n')[0]) == 'no_diagnostic'
    for message, category in [
            ('R1 is not a scalar', 'scalar_argument'),
            ('misaligned context access off 0+149 size 2', 'memory_alignment'),
            ('recursive call from lock() to lock()', 'call_structure'),
            ('The function writer arg1 type STRUCT is unsupported.', 'btf_prototype'),
            ('native sequence requires the privileged trusted kernel tier; x86 bytes are not verified', 'native_sequence'),
            ('eBPFOS component context range crosses a forbidden or differently-permissioned region', 'context_memory_contract')]:
        assert classify(verifier_failure(message+'\nverification time 1 usec\n')[0]) == category
    assert rejection == dict(function='orphan', error=-13, log_level=5, instruction=8,
                             cause="R1 invalid mem access 'scalar'",
                             **{'class': 'pointer_provenance'})
    retained = Path(entries[0]['data'])
    assert retained.parent == tmp_path/'objects'
    assert retained.read_bytes() == pool.read_bytes()
    pool.unlink()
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
    def export_units(inputs, args, block_inputs):
        assert inputs['source.o'] == obj and inputs['image.tsv'] == plan
        assert args.driver == tmp_path/'driver'
        assert memory_minimums == [12]
        seen.append(block_inputs)
    monkeypatch.setattr(export, 'export_units', export_units)
    memory_minimums = []
    monkeypatch.setattr(export, 'wait_for_guest_memory',
                        lambda **options: memory_minimums.append(options['minimum']))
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
    assert memory_minimums == [12]


def test_cached_aot_verdicts_track_objects_settings_and_plan_positions(tmp_path, monkeypatch):
    import csv
    import gzip
    import io
    import json
    from types import SimpleNamespace
    from tools.aot import export
    args = SimpleNamespace(cache=tmp_path/'cache', run=tmp_path/'first', memory_mib=1024,
                           timeout_seconds=120, kernel_image=tmp_path/'image',
                           native=tmp_path/'native', driver=tmp_path/'driver', config=tmp_path/'config')
    for name in ('image','native','driver','config','a.o','b.o','a.frames','b.frames'):
        (tmp_path/name).write_text(name)
    plan = tmp_path/'image.tsv'
    lines = ['a.o\tfirst\tfirst\tauto\ta.frames', 'b.o\tsecond\tsecond\tauto\tb.frames']
    plan.write_text('\n'.join(lines)+'\n')
    files = {name:tmp_path/name for name in ('a.o','b.o','a.frames','b.frames','image.tsv')}
    calls = []
    def guest(work, out, image, inputs, launch, label, **settings):
        rows = [line.split('\t') for line in inputs['image.tsv'].read_text().splitlines()]
        calls.append([row[2] for row in rows])
        raw = out/'run';(raw/'objects').mkdir(parents=True)
        objects, loads = [], []
        for index, row in enumerate(rows):
            name = f'entry-{index}-0.o'
            data = b'host cache fixture, not executable: '+inputs[row[0]].read_bytes()
            (raw/'objects'/(name+'.gz')).write_bytes(gzip.compress(data))
            objects.append(dict(program=f'entry-{index}',index='0',function=row[2],tier='0',error='0',file=name,bytes=str(len(data)),jit_error='0'))
            loads.append(dict(function=row[2],tier='trusted',load_error='0',verified_error='-13',
                              program=f'entry-{index}',verifier_log_level='5',
                              rejection="8: (79) r0 = *(u64 *)(r1 +0)\nR1 invalid mem access 'scalar'\n"))
        for name, records in [('objects', objects), ('loads', loads)]:
            stream = io.StringIO();writer = csv.DictWriter(stream, records[0]);writer.writeheader();writer.writerows(records)
            (raw/'objects'/(name+'.csv.gz')).write_bytes(gzip.compress(stream.getvalue().encode()))
        (raw/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
        (raw/'export.stderr.gz').write_bytes(gzip.compress(b'host fixture verdict log'))
    monkeypatch.setattr(export, 'guest', guest)
    def run(name):
        args.run = tmp_path/name;args.run.mkdir()
        export.export_units(files, args, False)
        return json.loads(gzip.decompress((args.run/'verdict-cache/cache-metrics.json.gz').read_bytes()))['operations']
    assert run('first')['aot_verdict_executed'] == 2
    plan.write_text('\n'.join(reversed(lines))+'\n')
    assert run('reordered')['aot_verdict_reused'] == 2
    assert len(calls) == 1
    restored = list(csv.DictReader(io.StringIO(gzip.decompress(
        (args.run/'run/objects/loads.csv.gz').read_bytes()).decode())))
    assert {r['function']:r['program'] for r in restored} == {'first':'entry-1','second':'entry-0'}
    assert all(r['verifier_log_level'] == '5' and "invalid mem access" in r['rejection'] for r in restored)
    assert gzip.decompress((args.run/'run/objects/entry-0-0.o.gz').read_bytes()).endswith(b'b.o')
    (tmp_path/'a.o').write_text('changed bytecode')
    stats = run('changed-object')
    assert stats['aot_verdict_reused'] == stats['aot_verdict_executed'] == 1
    assert calls[-1] == ['first']
    assert len(list((args.run/'run').glob('cached-*-export.stderr.gz'))) == 1
    (tmp_path/'b.frames').write_text('changed stack contract')
    assert run('changed-frames')['aot_verdict_executed'] == 1
    (tmp_path/'image').write_text('changed verifier build')
    assert run('changed-image')['aot_verdict_executed'] == 2


@pytest.mark.guest
def test_aot_verdict_cache_kvm(request, tmp_path, monkeypatch):
    """A warm export preserves actual verifier/JIT output without another boot."""
    import gzip
    import json
    import os
    from pathlib import Path
    from types import SimpleNamespace
    from tools.aot import export
    supplied = os.environ.get('EBPFOS_AOT_EXPORT')
    if not supplied:
        pytest.skip('set EBPFOS_AOT_EXPORT to the production image_export driver')
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'aot-cache'
    output.mkdir(parents=True, exist_ok=True)
    plan = tmp_path/'image.tsv'
    files = {'image.tsv':plan}
    for name in ('units_first', 'units_second', 'units_log_growth', 'units_log_rejection'):
        source, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        body = 'return 9;' if name == 'units_first' else 'return *(volatile int *)(long)42;'
        if name in ('units_log_growth', 'units_log_rejection'):
            body = 'unsigned long v=0; asm volatile(".rept 140000\\n%0 += 1\\n.endr" : "+r"(v)); return v;'
        if name == 'units_log_rejection':
            body = body.replace('return v;', 'return *(volatile int *)(long)42;')
        source.write_text(f'__attribute__((section("syscall"))) int {name}(void *ctx) {{{body}}}\n'
                          'char LICENSE[] __attribute__((section("license"))) = "GPL";\n')
        subprocess.run(['clang-18','-target','bpf','-O2','-g','-fstack-size-section','-c',source,'-o',obj],check=True)
        files[obj.name] = obj
        from tools.aot.frames import frames
        sizes = tmp_path/(name+'.frames')
        sizes.write_text(''.join(f'{function}\t{size}\n' for function,size in frames(obj).items()))
        files[sizes.name] = sizes
    rows = [f'{name}.o\t{name}\t{name}\tauto\t{name}.frames' for name in ('units_first', 'units_second', 'units_log_growth', 'units_log_rejection')]
    plan.write_text('\n'.join(rows)+'\n')
    config = tmp_path/'config';config.write_text('generic syscall control\n')
    args = SimpleNamespace(cache=tmp_path/'cache', run=output/'cold', memory_mib=1024,
                           timeout_seconds=180, kernel_image=image, native=image,
                           driver=Path(supplied), config=config)
    boots = []
    launch = export.guest
    def observed(*arguments, **options):
        boots.append(True)
        return launch(*arguments, **options)
    monkeypatch.setattr(export, 'guest', observed)
    args.run.mkdir()
    export.export_units(files, args, False)
    assert gzip.decompress((args.run/'run/export.rc.gz').read_bytes()).strip() == b'0'
    import csv
    import io
    from tools.eval.whole_image.verifier_diagnostics import verifier_failure
    loads = list(csv.DictReader(io.StringIO(gzip.decompress(
        (args.run/'run/objects/loads.csv.gz').read_bytes()).decode())))
    assert {r['function']:r['tier'] for r in loads} == {
        'units_first':'verified', 'units_second':'trusted', 'units_log_growth':'verified',
        'units_log_rejection':'trusted'}
    rejected = next(r for r in loads if r['function'] == 'units_second')
    long_rejection = next(r for r in loads if r['function'] == 'units_log_rejection')
    assert int(long_rejection['verified_error']) == -13
    assert 'invalid mem access' in long_rejection['rejection']
    assert rejected['function'] == 'units_second'
    cause, _ = verifier_failure(rejected['rejection'])
    assert 'invalid mem access' in cause
    cold = {p.name:gzip.decompress(p.read_bytes()) for p in (args.run/'run/objects').glob('*.o.gz')}
    assert cold
    for data in cold.values():
        assert list(ELF(data).functions())
    plan.write_text('\n'.join(reversed(rows))+'\n')
    args.run = output/'warm';args.run.mkdir()
    export.export_units(files, args, False)
    assert len(boots) == 1
    warm = {p.name:gzip.decompress(p.read_bytes()) for p in (args.run/'run/objects').glob('*.o.gz')}
    assert sorted(cold.values()) == sorted(warm.values())
    # Shared loader defaults need not request an instruction trace. Preserve
    # its actual rejection text and verdicts, including statistics-only logs.
    def retained_logs(folder):
        rows = csv.DictReader(io.StringIO(gzip.decompress(
            (folder/'run/objects/loads.csv.gz').read_bytes()).decode()))
        return {r['function']:tuple(r[k] for k in ('tier','load_error','verified_error',
                                                 'verifier_log_level','rejection')) for r in rows}
    assert retained_logs(output/'cold') == retained_logs(args.run)
    metrics = json.loads(gzip.decompress((args.run/'verdict-cache/cache-metrics.json.gz').read_bytes()))
    assert metrics['operations']['aot_verdict_reused'] == 4
    assert list((args.run/'run').glob('cached-*-export.stderr.gz'))
    monkeypatch.setenv('EBPFOS_WK_CACHE_POLICY', 'read-only')
    args.run = output/'read-only-warm';args.run.mkdir()
    export.export_units(files, args, False)
    assert len(boots) == 1
    reused = {p.name:gzip.decompress(p.read_bytes()) for p in (args.run/'run/objects').glob('*.o.gz')}
    assert sorted(cold.values()) == sorted(reused.values())
    assert retained_logs(output/'cold') == retained_logs(args.run)
    args.cache = tmp_path/'read-only-cache'
    args.run = output/'read-only-cold';args.run.mkdir()
    export.export_units(files, args, False)
    assert len(boots) == 2
    emitted = {p.name:gzip.decompress(p.read_bytes()) for p in (args.run/'run/objects').glob('*.o.gz')}
    assert emitted and all(list(ELF(data).functions()) for data in emitted.values())
    fresh_loads = list(csv.DictReader(io.StringIO(gzip.decompress(
        (args.run/'run/objects/loads.csv.gz').read_bytes()).decode())))
    decisions = lambda rows: {r['function']:(r['tier'],r['load_error'],r['verified_error']) for r in rows}
    assert decisions(fresh_loads) == decisions(loads)
    assert not list((args.cache/'records').glob('*/*.zip'))
