"""AOT packaging keeps boot bodies and their native call operands intact."""
import subprocess
import json
import time
import csv
import gzip
import os
import re
from pathlib import Path

import pytest

from tests.toolchain import build
from tools import toolchain
from tools.aot.frames import frames
from tools.aot.census import prepare


def test_retained_source_refresh_reads_stream_only_for_changed_providers(tmp_path, monkeypatch):
    # Generated Source definitions need not have existed in the old Native
    # inventory. An explicit retained-TU request lowers only the new names.
    from tools.eval.composition import packages as stream
    monkeypatch.setattr(stream, 'ROOT', tmp_path)
    tree=tmp_path/'refresh-tree';stage=tree/stream.STREAM/'stage-13'
    proposal=stage/'producer/candidate-units/fs/example.c'
    unit=proposal/'compiled/0';unit.mkdir(parents=True)
    (proposal/'proposal.json').write_text(json.dumps(dict(functions=['old_root'])))
    index=stage/'producer/candidate-units.tsv'
    index.write_text('function\tunit\nold_root\t'+str(unit/'lowered.bc')+'\n')
    (stage/'production-result.json').write_text(json.dumps(dict(source_units=str(index))))
    result=stream.refresh_stream_inputs(tree,tmp_path/'refresh-plan',[13],
        {'fs/example.c:generated_iterator','fs/example.c:generated_stub'},dry_run=True)
    assert len(result['records'])==1
    request=result['records'][0]
    assert request['additional_functions']==request['lower_functions']==['generated_iterator','generated_stub']
    assert request['units']==[] and json.loads((proposal/'proposal.json').read_text())['functions']==['old_root']
    result=stream.refresh_stream_inputs(tree,tmp_path/'refresh-known',[13],
        {'fs/example.c:old_root'},dry_run=True)
    assert result['records'][0]['lower_functions']==['old_root']
    assert result['records'][0]['units']==[str(unit)]

    # Discovering a provider by name still requires the projected commit's row.
    (stage/'projection.json').write_text(json.dumps({'commit': 'current'}))
    (proposal/'proposal.mk').touch()

    def changed_providers():
        return stream.refresh_stream_inputs(tree, tmp_path/'refresh-changed', [13],
            {'new_root'}, dry_run=True, include_changed_providers=True)

    manifest = tmp_path/'experiments/usecases/update-stream-20261124/stream.csv'
    with pytest.raises(FileNotFoundError) as error:
        changed_providers()
    assert Path(error.value.filename) == manifest
    manifest.parent.mkdir(parents=True)
    manifest.write_text('commit,functions\ncurrent,fs/example.c:new_root\n')
    assert changed_providers()['records'][0]['lower_functions'] == ['new_root']


def test_aot_plan_keeps_the_production_target_binding(tmp_path, monkeypatch):
    # After replacing a retained producer input, logical-path restoration
    # selects its newest bytes and preserves the previous raw input.
    from tools.aot.outputs import compress_retained,restore_retained
    retained_ir=tmp_path/'versioned.bc'
    first=b'first component IR\n';second=b'replacement component IR\n'
    retained_ir.write_bytes(first)
    compress_retained([retained_ir],tmp_path/'retain-first',jobs=2)
    retained_ir.write_bytes(second)
    compress_retained([retained_ir],tmp_path/'retain-second',jobs=2)
    previous=list(tmp_path.glob('versioned.bc.*.zst'))
    assert len(previous)==1
    restore_retained([retained_ir],tmp_path/'restore-current',jobs=2)
    assert retained_ir.read_bytes()==second
    old=tmp_path/'old.bc';previous[0].rename(old.with_name(old.name+'.zst'))
    restore_retained([old],tmp_path/'restore-previous',jobs=2)
    assert old.read_bytes()==first
    # The explicit low-cost xz retention preserves every byte and alias.
    from tools.aot.outputs import share
    import lzma
    alias=tmp_path/'xz-alias.bc';share(retained_ir,alias)
    compressed=compress_retained([retained_ir,alias],tmp_path/'retain-xz',jobs=2,codec='xz',level=1)
    current=retained_ir.with_name(retained_ir.name+'.xz')
    assert compressed['codec']=='xz'and compressed['level']==1
    assert lzma.decompress(current.read_bytes())==second
    assert current.stat().st_ino==alias.with_name(alias.name+'.xz').stat().st_ino
    restore_retained([retained_ir],tmp_path/'restore-xz',jobs=2,codec='xz')
    assert retained_ir.read_bytes()==second
    # Gzip raw retention keeps both aliased bytes and the restore contract.
    import gzip
    gzip_alias=tmp_path/'gzip-alias.bc';share(retained_ir,gzip_alias)
    from unittest.mock import patch
    with patch.object(Path,'read_bytes',side_effect=AssertionError('gzip retention must stream its input')):
        compress_retained([retained_ir,gzip_alias],tmp_path/'retain-gzip',jobs=2,codec='gzip',level=1)
    with gzip.open(tmp_path/'retain-gzip/files.jsonl.gz','rt')as records:
        assert {json.loads(line)['source']for line in records}=={str(retained_ir),str(gzip_alias)}
    current=retained_ir.with_name(retained_ir.name+'.gz')
    assert gzip.decompress(current.read_bytes())==second
    assert current.stat().st_ino==gzip_alias.with_name(gzip_alias.name+'.gz').stat().st_ino
    restore_retained([retained_ir],tmp_path/'restore-gzip',jobs=2)
    assert retained_ir.read_bytes()==second
    # Retention leaves an open/mapped inode and all its aliases alone, while
    # closed object names and make input timestamps survive a gzip round trip.
    import mmap
    held=tmp_path/'held.o';held.write_bytes(b'\x7fELF retained mapped fixture')
    held_alias=tmp_path/'held-alias.o';share(held,held_alias)
    obj=tmp_path/'closed.o';obj.write_bytes(b'\x7fELF retained closed fixture')
    ir=tmp_path/'closed.bc';ir.write_bytes(second)
    stamp=1_700_000_000_123_456_789
    for path in [obj,ir]:os.utime(path,ns=(stamp,stamp))
    with held.open('rb')as stream:mapping=mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ)
    try:
        retained=compress_retained([held,held_alias,obj,ir],tmp_path/'retain-closed',jobs=2,
            codec='gzip',level=1,skip_open=True,keep_suffixes=('.o',))
        assert held.read_bytes()==held_alias.read_bytes()==mapping[:]
        assert len(retained['skipped_open'])==2
    finally:mapping.close()
    assert gzip.decompress(obj.read_bytes())==b'\x7fELF retained closed fixture'
    assert obj.stat().st_mtime_ns==stamp
    assert ir.with_name(ir.name+'.gz').stat().st_mtime_ns==stamp
    restore_retained([ir],tmp_path/'restore-closed',jobs=2,codec='gzip')
    assert ir.read_bytes()==second and ir.stat().st_mtime_ns==stamp
    # A retry keeps its current replaceable products once, without copying
    # the compressed generations that are already retained beside them.
    from importlib import import_module
    from zipfile import ZipFile
    producer=import_module('tools.eval.composition.prepare')
    component=tmp_path/'records/component';component.mkdir(parents=True)
    live=component/'body.bc.gz';live.write_bytes(gzip.compress(second))
    older=component/'body.bc.1795928300042209903.zst';older.write_bytes(b'older retained bytes')
    nested=component/'retention';nested.mkdir();(nested/'files.json').write_text('{}')
    current=producer.current_producer_outputs(component)
    assert current==[live]
    archive=producer.preserve_producer_records(component.parent,names=('absent',),extra_paths=current)
    with ZipFile(archive)as saved:
        assert saved.namelist()==['component/body.bc.gz.gz']
        assert gzip.decompress(saved.read(saved.namelist()[0]))==live.read_bytes()
    assert older.read_bytes()==b'older retained bytes'and (nested/'files.json').is_file()
    failed=tmp_path/'failed.zip';failed.write_bytes(b'failure fixture')
    completed=tmp_path/'completed.bc';completed.write_bytes(second)
    real_open=Path.open
    from threading import Event
    independent_started=Event()
    def interrupted(path,*args,**kwargs):
        if path==completed and args and args[0]=='rb':independent_started.set()
        if path==failed and args and args[0]=='rb':
            independent_started.wait()
            raise MemoryError('retained failed attempt')
        return real_open(path,*args,**kwargs)
    with patch.object(Path,'open',interrupted),pytest.raises(MemoryError):
        compress_retained([failed,completed],tmp_path/'partial-retention',jobs=2,codec='gzip',level=1)
    with gzip.open(tmp_path/'partial-retention/files.jsonl.gz','rt')as records:
        assert [json.loads(line)['source']for line in records]==[str(completed)]
    assert failed.read_bytes()==b'failure fixture'
    from tools.aot.census_export import guest_capacity
    gib = 1 << 30
    cores = max(1, (os.cpu_count() or 4)//4)
    assert guest_capacity(4096, available_bytes=61*gib, budget_bytes=40*gib) == min(8, cores)
    assert guest_capacity(4096, available_bytes=61*gib, budget_bytes=8*gib) == 1
    assert guest_capacity(4096, available_bytes=16*gib, budget_bytes=40*gib) == min(2, cores)
    assert guest_capacity(4096, available_bytes=61*gib, budget_bytes=2*gib) == 0
    # The census guest: 28 GiB of host memory with a 26 GiB job budget holds
    # three 6,144 MiB guests (each costs 6.5 GiB); 24 GiB holds two.
    assert guest_capacity(6144, available_bytes=28*gib, budget_bytes=26*gib) == min(3, cores)
    assert guest_capacity(6144, available_bytes=24*gib, budget_bytes=20*gib) == min(2, cores)
    from tools.aot.prepare import prepare as prepare_export
    source, output = tmp_path/'source', tmp_path/'export'
    source.mkdir()
    (source/'entries.json').write_text(json.dumps([
        dict(object=str(source/'body.o'), program='entry', target='body')]))
    (source/'image.tsv').write_text('body.o\tentry\tbody\ttrusted\tframes.tsv\t123\n')
    authority = source/'field-authority.tsv'
    authority.write_text('function\tbtf_id\toffset\tsize\nbody\t1\t0\t4\n')
    prepare_export(source, output)
    assert json.loads((output/'files.json').read_text())[authority.name] == str(authority)
    assert (output/'image.tsv').read_text() == 'body.o\tentry\tbody\tauto\tframes.tsv\t123\n'
    # '-' is the plan's absent optional-frame-table sentinel, not a file.
    original_plan = (source/'image.tsv').read_text()
    (source/'image.tsv').write_text(original_plan.replace('\tframes.tsv\t', '\t-\t'))
    absent = tmp_path/'without-frames'
    prepare_export(source, absent)
    assert '-' not in json.loads((absent/'files.json').read_text())
    assert (absent/'image.tsv').read_text() == 'body.o\tentry\tbody\tauto\t-\t123\n'
    (source/'image.tsv').write_text(original_plan)
    from runtime.link.image import prepare as prepare_image
    (source/'body.o').write_bytes(b'transport-only object fixture')
    entries = [dict(object=str(source/'body.o'), program='entry', target='body', tier='verified')]
    retained = tmp_path/'retained'
    entries[0]['field_authority'] = str(authority)
    prepare_image(entries, retained)
    assert (retained/authority.name).read_bytes() == authority.read_bytes()
    entries[0].pop('field_authority')
    prepare_image(entries, retained)
    # Without an authority the plan names none; the earlier file is not read.
    assert 'field-authority.tsv' not in json.loads((retained/'files.json').read_text())
    # Retrying the same plan can select a newly retained compiler object.
    # Replace stale links (including dangling ones) and preserve local inputs.
    staged = retained/'object-0.o'
    replacement = source/'replacement.o'
    replacement.write_bytes(b'new compiler object')
    entries[0]['object'] = str(replacement)
    prepare_image(entries, retained)
    assert staged.resolve() == replacement
    replacement.unlink()
    entries[0]['object'] = str(source/'body.o')
    prepare_image(entries, retained)
    assert staged.resolve() == source/'body.o'
    staged.unlink()
    staged.write_bytes(b'local snapshot')
    entries[0]['object'] = str(staged)
    prepare_image(entries, retained)
    assert staged.read_bytes() == b'local snapshot' and not staged.is_symlink()
    entries[0]['object'] = str(source/'body.o')
    prepare_image(entries, retained)
    assert staged.resolve() == source/'body.o'
    # A staged snapshot outlives the compiler output it came from. Reuse
    # that exact object when a producer is re-emitted or retired for space.
    from tools.aot.sections import read_entry_program, load_sections
    original, obj = source/'retiring.c', source/'retiring.o'
    original.write_text('extern int kernel_callback(int) __attribute__((section(".ksyms")));\n'
        'extern int kernel_value __attribute__((section(".ksyms")));\n'
        '__attribute__((noinline)) int implementation(int x){return x+1;}\n'
        '__attribute__((section("component/entry"))) '
        'int entry(void *ctx){return kernel_callback(implementation(6))+kernel_value;}\n'
        'const char records[] __attribute__((section(".BPF.native_sections"),used))='
        '"entry\\0.text";\n'
        'const char operations[] __attribute__((section(".BPF.koperations"),used))='
        '"7\\0first\\0" "7\\0first\\0" "7\\0other";\n'
        'char LICENSE[] __attribute__((section("license")))="GPL";\n')
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-fstack-size-section',
                    '-c',original,'-o',obj],check=True)
    packed = tmp_path/'packed'
    frozen = [dict(object=str(obj),program='entry',target='body',tier='auto')]
    prepare_image(frozen,packed,pack_objects=True)
    (packed/'entries.json').write_text(json.dumps(frozen))
    snapshot = packed/'object-0.o.gz'
    from runtime.link.image import link_objects
    single=link_objects([dict(frozen[0],object=str(snapshot))],tmp_path/'single-object',
                        linker=tmp_path/'unused-linker',jobs=2)
    assert single[0]['program']=='entry'and single[0]['object']==str(snapshot.resolve())
    from tools.aot.elf import ELF
    from runtime.link.image import pack_object
    nested=tmp_path/'coordinator-retained.o.gz';nested.write_bytes(gzip.compress(snapshot.read_bytes()))
    assert list(ELF(nested.with_suffix(''),machine=247).functions())==list(ELF(snapshot,machine=247).functions())
    assert frames(nested.with_suffix(''))==frames(snapshot)
    unpacked=tmp_path/'retained-runtime.o';pack_object(nested,unpacked,compress=False,
        exported_functions={'entry'},symbol_namespace='object0')
    original_elf, packed_elf = ELF(obj, machine=247), ELF(unpacked, machine=247)
    visibility={name:packed_elf.symbols[index][1]>>4 for index,name,*_ in packed_elf.functions()}
    assert visibility['entry___object0']==1 and visibility['implementation___object0']==0
    assert {name+'___object0':size
            for name,size in frames(obj).items()}==frames(unpacked)
    assert next(s.data for s in packed_elf.sections if s.name == '.BPF.koperations') == b'7\0first\0' b'7\0other\0'
    for section in packed_elf.sections:
        if section.header[2] & 4 or section.name == '.BTF.ext':
            assert section.data == next(s.data for s in original_elf.sections if s.name == section.name)
    from tools.aot.elf import btf_types
    before,after=btf_types(obj),btf_types(unpacked)
    assert before.keys()<=after.keys()
    for identity,old in before.items():
        current=after[identity]
        assert (old['kind'],old['target'])==(current['kind'],current['target'])
        if old['kind']==12 and old['name'] in ('implementation','entry'):
            assert current['name']==old['name']+'___object0'
            assert current['count']==(0 if old['name']=='implementation'else old['count'])
        elif old['kind']==12 and old['name']=='kernel_callback':
            assert current['name']=='kernel_callback___object0' and current['count']==old['count']
        elif old['kind']==14 and old['name']=='kernel_value':
            assert current['name']=='kernel_value___object0'
        else:assert current['name']==old['name']
        if old['kind']==14 and old['name']=='LICENSE':assert current['payload']==b'\0'*4
        else:assert current['payload']==old['payload']
    target=next(identity for identity,row in before.items()if row['kind']==14 and row['name']=='kernel_value')
    assert any(row['kind']==17 and row['target']==target and row['name']=='ksym:name:kernel_value'
               for row in after.values())
    # Real ELF joining must rebase compiler Native-sequence handles when
    # the second object's metadata follows the first object's 64 bytes.
    native_objects=[]
    for name in ('first','second'):
        source=tmp_path/(name+'.c');obj_native=tmp_path/(name+'.o')
        source.write_text('const unsigned char native_'+name+'[64] '
            '__attribute__((section(".bpf.native"),used))={1};\n'
            '__attribute__((section("component/'+name+'"))) int '+name+'(void){'
            'asm volatile(".byte 0x85,0x50,0,0; .long 0");return 7;}\n')
        subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',source,'-o',obj_native],check=True)
        native_objects.append(dict(object=str(obj_native),program=name,target=name,tier='auto'))
    combined=link_objects(native_objects,tmp_path/'native-join',linker=toolchain.path('elf-link'),jobs=2)
    merged=ELF(Path(combined[0]['object']),machine=247)
    first=next(s.data for s in merged.sections if s.name=='component/first')
    second=next(s.data for s in merged.sections if s.name=='component/second')
    assert first[:8]==b'\x85\x50\0\0\0\0\0\0'
    assert second[:8]==b'\x85\x50\0\0\x40\0\0\0'
    for retired in (False, True):
        if retired: obj.unlink()
        else: obj.write_bytes(b're-emitted compiler output, not the staged snapshot')
        prepare_export(packed,tmp_path/'packed-export')
        files = json.loads((tmp_path/'packed-export/files.json').read_text())
        assert files[snapshot.name] == str(snapshot)
        assert read_entry_program(snapshot) == 'entry'
        assert load_sections(files) == {'entry-0': {'entry': '.text'}}
    # A complete name/value pair needs no additional terminal NUL to be read.
    from tools.aot.elf import ELF
    image=ELF(snapshot,machine=247)
    for section in image.sections:
        if section.name=='.BPF.native_sections':section.data=section.data.rstrip(b'\0')
    nonterminated=tmp_path/'nonterminated.o';image.write(nonterminated)
    assert read_entry_program(nonterminated)=='entry'
    assert load_sections({**files,snapshot.name:str(nonterminated)})=={'entry-0':{'entry':'.text'}}
    # Several entry bindings can share one compressed IR. The streaming
    # binder restores it for the complete group, preserving input order.
    from tools.aot.bind_koperations import prepare as bind_retained,TargetBindings
    shared_ir=tmp_path/'shared-load.bc';shared_ir.write_bytes(b'captured component IR')
    compress_retained([shared_ir],tmp_path/'shared-retention',jobs=2)
    observed=[]
    class ModuleBindings(TargetBindings):
        def __init__(self):pass
        def __call__(self,ir,program,output):
            observed.append((program,Path(ir).read_bytes()))
            return {}
    shared_entries=[dict(object=str(snapshot),program='entry',target=target,tier='auto',load_ir=str(shared_ir))
                    for target in ('second_target','first_target')]
    shared_out=tmp_path/'shared-binding'
    bind_retained(shared_entries,ModuleBindings(),shared_out,jobs=2,retain_load_ir=True)
    assert observed==[('entry',b'captured component IR')]
    assert not shared_ir.exists() and shared_ir.with_name(shared_ir.name+'.zst').exists()
    assert [row['target']for row in json.loads((shared_out/'entries.json').read_text())]==['second_target','first_target']
    # Replayed components use the same transaction preparer, including its
    # operations, authority and native-member records, after input replacement.
    from tools.eval.whole_image.component_replay import prepare_replay
    baseline = tmp_path/'replay-baseline'
    baseline.mkdir()
    replay_catalog = baseline/'catalog.json'
    replay_catalog.write_text(json.dumps(dict(components=[dict(id='body',members=['body'])])))
    replay_entry = dict(frozen[0],object=str(snapshot),tier='auto',component_id='body',
        field_authority=str(authority),operations_bindings=[dict(table='ops',slot='run')])
    native = [dict(component='native-body',members=['native_body'],reason='BPF backend cannot emit component')]
    (baseline/'programs.json').write_text(json.dumps([replay_entry]))
    (baseline/'native.json').write_text(json.dumps(native))
    replay_out, replay_bundle = tmp_path/'replay-out', tmp_path/'replay-bundle'
    replay_bundle.mkdir()
    legacy = tmp_path/'legacy-producer'
    legacy.mkdir()
    legacy_data = {}
    for name in ('image.tsv','functions.tsv','operations.tsv','frames-0.tsv','field-authority.tsv'):
        legacy_data[name] = b'earlier producer metadata\n'
        (legacy/name).write_bytes(legacy_data[name])
        (replay_bundle/name).symlink_to(legacy/name)
    replay_config = dict(baseline=str(baseline),rebuilds=[],catalog=str(replay_catalog),
                         target_resolver=None,image_btf=None,bundle=str(replay_bundle))
    prepare_replay(replay_config,replay_out)
    for name in ('image.tsv','functions.tsv','operations.tsv','field-authority.tsv'):
        assert (replay_bundle/name).read_text().replace('.o.gz', '.o') == (
            replay_out/name).read_text().replace('.o.gz', '.o')
    assert all((legacy/name).read_bytes()==data for name,data in legacy_data.items())
    assert any(row.split('\t')[0]=='native_body'
               for row in (replay_bundle/'functions.tsv').read_text().splitlines())
    replacement = baseline/'replacement.o.gz'
    replacement.write_bytes(snapshot.read_bytes())
    replay_entry['object'] = str(replacement)
    (baseline/'programs.json').write_text(json.dumps([replay_entry]))
    prepare_replay(replay_config,replay_out)
    assert (replay_bundle/'object-0.o').resolve() == replacement
    # An all-native selection must retire a previous compiled publication plan.
    (baseline/'programs.json').write_text('[]')
    prepare_replay(replay_config,replay_out)
    assert not (replay_bundle/'image.tsv').exists()
    # Census partitioning must preserve the same pre-load source metadata.
    from types import SimpleNamespace
    from tools.aot import census_export
    collected, submitted = [], []
    def export_batch(command, **kwargs):
        collected.append('--collect-only' in command)
        manifest = Path(command[command.index('--files')+1])
        batch = json.loads(manifest.read_text())
        assert Path(batch[authority.name]).read_bytes() == authority.read_bytes()
        destination = Path(command[command.index('--output')+1])
        destination.mkdir(exist_ok=True)
        (destination/'manifest.json').write_text('[]')
        if '--collect-only' not in command:
            raw = Path(command[command.index('--run')+1])/'run'
            (raw/'objects').mkdir(parents=True, exist_ok=True)
            planned = Path(batch['image.tsv']).read_text().splitlines()
            labels = ['entry-'+str(i) for i in range(len(planned))]
            pending = list(range(len(planned)))
            kept = []
            if '--reload-plan' in command:
                update = json.loads(Path(command[command.index('--reload-plan')+1]).read_text())
                labels, pending = update['labels'], update['pending']
                submitted.append(pending)
                if (raw/'objects/loads.csv.gz').exists():
                    from tools.aot.export import csv_rows
                    keep = set(labels) - {labels[i] for i in pending}
                    kept = [row for row in csv_rows(raw/'objects/loads.csv.gz') if row['program'] in keep]
            fresh = [dict(function=planned[i].split('\t')[2], program=labels[i],
                          tier={'trusted_fixture':'trusted', 'native_fixture':'native',
                                'failed_fixture':'pipeline_bug'}.get(planned[i].split('\t')[2], 'verified'))
                     for i in pending]
            (raw/'objects/loads.csv.gz').write_bytes(gzip.compress((
                'function,tier,program\n'+''.join(row['function']+','+row['tier']+','+row['program']+'\n'
                for row in kept+fresh)).encode()))
            (raw/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
        if '--reload-plan' in command:
            from tools.aot.export import save_verdicts
            update = json.loads(Path(command[command.index('--reload-plan')+1]).read_text())
            save_verdicts(SimpleNamespace(run=Path(command[command.index('--run')+1])), update)
        return subprocess.CompletedProcess(command, 0)
    class ExportProcess:
        def __init__(self, command, **kwargs):
            self.returncode = export_batch(command, **kwargs).returncode
        def wait(self, **kwargs):
            return self.returncode
        def terminate(self):
            pass
    with monkeypatch.context() as patch:
        patch.setattr(census_export, 'ELF', lambda _, **options: SimpleNamespace(functions=lambda: []))
        patch.setattr(census_export.subprocess, 'Popen', ExportProcess)
        options = dict(files=output/'files.json', output=tmp_path/'batches',
                       run=tmp_path/'batch-logs', constant_pools=None, batch_size=1,
                       collect_only=False, resume=False, memory_mib=2048, timeout_seconds=1200)
        options.update({name: tmp_path/name for name in
                        ['native','driver','kernel_image','objtool','config','source_config']})
        options['kernel_image'].write_bytes(b'original engine')
        census_export.run(SimpleNamespace(**options))
        assert collected and not any(collected)
        # A later batch fails while the first one is still loading. The
        # scheduler must let the first batch finish and retain both failures.
        from threading import Event
        entered, failed, finished = Event(), Event(), Event()
        class FailingProcess:
            def __init__(self, command, **kwargs):
                self.first = Path(command[command.index('--output')+1]).parent.name == 'batch-000'
            def wait(self, **kwargs):
                if self.first:
                    entered.set()
                    assert failed.wait(5), 'later batch never ran'
                    finished.set()
                    return 7
                assert entered.wait(5)
                failed.set()
                return 7
            def terminate(self):
                raise AssertionError('one batch failure must not cancel other batches')
        patch.setattr(census_export.subprocess, 'Popen', FailingProcess)
        patch.setattr(census_export, 'guest_capacity', lambda *_a, **_k: 2)
        multiple = dict(json.loads((output/'files.json').read_text()))
        plan = tmp_path/'two-batches.tsv'
        plan.write_text(Path(multiple['image.tsv']).read_text()*2)
        multiple['image.tsv'] = str(plan)
        supplied = tmp_path/'two-batches.json';supplied.write_text(json.dumps(multiple))
        original_options = dict(options)
        options.update(files=supplied, output=tmp_path/'failed-batches',
                       run=tmp_path/'failed-logs', jobs=2, resume=False)
        census_export.run(SimpleNamespace(**options))
        assert finished.is_set()
        receipt = json.loads((options['output']/'receipt.json').read_text())
        assert {row['batch'] for row in receipt['failures']} == {'batch-000', 'batch-001'}
        assert all(row['object'] and row['functions'] and row['log'] for row in receipt['failures'])
        assert json.loads((options['output']/'manifest.json').read_text()) == []
        options = original_options
        patch.setattr(census_export.subprocess, 'Popen', ExportProcess)
        collected.clear()
        options['resume'] = True
        census_export.run(SimpleNamespace(**options))
        assert not collected
        snapshot = {str(path): (path.read_bytes(), path.stat().st_mtime_ns)
                    for path in options['output'].rglob('*') if path.is_file()}
        census_export.run(SimpleNamespace(**options))
        assert not collected
        assert snapshot == {str(path): (path.read_bytes(), path.stat().st_mtime_ns)
                            for path in options['output'].rglob('*') if path.is_file()}
        # A collector input change needs recollection, not another guest.
        # Its new outputs then become the next unchanged made batch.
        for name in ('native', 'objtool', 'config', 'source_config'):
            options[name].write_bytes(b'changed collection input')
            collected.clear()
            census_export.run(SimpleNamespace(**options))
            assert collected and all(collected)
            collected.clear()
            census_export.run(SimpleNamespace(**options))
            assert not collected
        # An orchestration error must retire a stale joined success, while
        # leaving each made batch available for the next attempt.
        with monkeypatch.context() as broken:
            def invalid_native(*args, **kwargs):
                raise RuntimeError('invalid native fixture')
            broken.setattr(census_export, 'ELF', invalid_native)
            with pytest.raises(RuntimeError, match='invalid native fixture'):
                census_export.run(SimpleNamespace(**options))
            assert not (options['output']/'manifest.json').exists()
        collected.clear()
        options['kernel_image'].write_bytes(b'repaired engine')
        census_export.run(SimpleNamespace(**options))
        assert collected and not any(collected)
        # A persistent tree keeps a batch's recorded load failures: unchanged
        # inputs collect again, and a newer verifier input loads again.
        class PartialProcess(ExportProcess):
            def __init__(self, command, **kwargs):
                super().__init__(command, **kwargs)
                (Path(command[command.index('--output')+1])/'failures.json').write_text('[]')
                self.returncode = 1
        patch.setattr(census_export.subprocess, 'Popen', PartialProcess)
        verifier = tmp_path/'verifier.a'
        verifier.write_bytes(b'verifier')
        options.update(output=tmp_path/'tree-batches', run=tmp_path/'tree-logs',
                       resume=False, verifier_inputs=[verifier])
        for loads in (True, False):
            collected.clear()
            census_export.run(SimpleNamespace(**options))
            assert (collected and not any(collected)) if loads else not collected
            receipt = json.loads((options['output']/'receipt.json').read_text())
            assert receipt['status'] == 'failed' and receipt['failures'][0]['rc'] == 1
        later = time.time()+60
        os.utime(verifier, (later, later))
        collected.clear()
        census_export.run(SimpleNamespace(**options))
        # An image-path batch does not depend on the verifier: its verdict is a
        # label, not a byte of the image (docs/design/changes.md, 2026-11-14),
        # so a newer verifier input reloads nothing.
        assert not collected
        # A verify-only census keeps them, because its verdicts ARE the
        # verifier's answer: the same edit reruns the batch.
        from tools.aot import export as export_module
        options['verify_only'] = True
        collected.clear()
        with monkeypatch.context() as reading:
            # The batch's objects are transport fixtures here, not ELF files.
            reading.setattr(export_module, 'ELF',
                            lambda *a, **k: SimpleNamespace(sections=[], functions=lambda: []))
            # The fixture's guest returns 0 and writes every planned row, so
            # the batch reruns for its verifier input and lands complete.
            census_export.run(SimpleNamespace(**options))
        assert collected and not any(collected)
        options.pop('verify_only')
        # A tree plan names objects by unit, and a batch holds a range of
        # unit numbers, so a unit added or removed leaves other batches alone.
        numbered = dict(json.loads((output/'files.json').read_text()))
        row = Path(numbered['image.tsv']).read_text().splitlines()[0].split('\t')
        rows = []
        for unit in ('0_5', '0_3000', '0_7'):
            numbered[f'object-{unit}.o'] = numbered[row[0]]
            rows.append('\t'.join([f'object-{unit}.o', *row[1:]]))
        plan = tmp_path/'numbered.tsv'
        plan.write_text('\n'.join(rows)+'\n')
        numbered['image.tsv'] = str(plan)
        supplied = tmp_path/'numbered.json'
        supplied.write_text(json.dumps(numbered))
        patch.setattr(census_export.subprocess, 'Popen', ExportProcess)
        options.update(files=supplied, output=tmp_path/'numbered-batches', run=tmp_path/'numbered-logs',
                       batch_size=2048, verifier_inputs=None, resume=False)
        census_export.run(SimpleNamespace(**options))
        batches = options['output']
        assert sorted(folder.name for folder in batches.glob('batch-*')) == ['batch-000', 'batch-001']
        assert [line.split('\t')[0] for line in (batches/'batch-000/image.tsv').read_text().splitlines()] == [
            'object-0_5.o', 'object-0_7.o']


        # A verifier edit retries every tier; an object edit reloads that one.
        mixed = dict(numbered)
        mixed_rows = []
        for number, function in ((5, 'verified_fixture'), (7, 'trusted_fixture')):
            name = f'object-0_{number}.o'
            path = tmp_path/name; path.write_bytes(b'original object')
            mixed[name] = str(path)
            mixed_rows.append('\t'.join([name, function, function, *row[3:]]))
        mixed_plan = tmp_path/'mixed.tsv';mixed_plan.write_text('\n'.join(mixed_rows)+'\n')
        mixed['image.tsv'] = str(mixed_plan)
        supplied = tmp_path/'mixed.json';supplied.write_text(json.dumps(mixed))
        jit = tmp_path/'jit.a'; jit.write_bytes(b'original JIT')
        options.update(files=supplied, output=tmp_path/'mixed-batches', run=tmp_path/'mixed-logs',
                       verifier_inputs=[verifier], jit_inputs=[jit])
        submitted.clear()
        census_export.run(SimpleNamespace(**options))
        assert submitted == [[0, 1]]
        submitted.clear()
        census_export.run(SimpleNamespace(**options))
        assert submitted == []
        verifier.write_bytes(b'edited verifier')
        census_export.run(SimpleNamespace(**options))
        # The image path loads through the one trusted load, so a verifier edit
        # changes no object's bytes and reloads none of them; the tiers stay as
        # the earlier load recorded them and only the JIT or an object reloads.
        assert submitted == []
        submitted.clear()
        jit.write_bytes(b'edited architecture JIT')
        census_export.run(SimpleNamespace(**options))
        assert submitted == [[0, 1]]
        submitted.clear()
        Path(mixed['object-0_7.o']).write_bytes(b'edited trusted object')
        census_export.run(SimpleNamespace(**options))
        assert submitted == [[1]]
        state = options['run']/'batch-000/verdicts.json'
        verdicts = json.loads(state.read_text())['objects']
        assert verdicts['object-0_5.o']['tier'] == 'verified'
        assert verdicts['object-0_7.o']['tier'] == 'trusted'
        assert verdicts['object-0_7.o']['inputs'][mixed['object-0_7.o']] == Path(mixed['object-0_7.o']).stat().st_mtime_ns
        submitted.clear()
        # Removing the first object keeps the second object's stable label.
        mixed_plan.write_text(mixed_rows[1]+'\n')
        census_export.run(SimpleNamespace(**options))
        assert submitted == [[]]
        verdicts = json.loads(state.read_text())['objects']
        assert set(verdicts) == {'object-0_7.o'} and verdicts['object-0_7.o']['program'] == 'entry-1'


        # Legacy batches can contain distinct objects with one function name.
        # Their original plan labels remain distinct on a fresh verifier.
        legacy_plan = tmp_path/'legacy.tsv'
        legacy_rows = []
        for line in mixed_rows:
            fields = line.split('\t'); fields[1:3] = ['trusted_fixture']*2
            legacy_rows.append('\t'.join(fields))
        legacy_plan.write_text('\n'.join(legacy_rows)+'\n')
        legacy_files = dict(mixed, **{'image.tsv':str(legacy_plan)})
        supplied = tmp_path/'legacy.json'; supplied.write_text(json.dumps(legacy_files))
        options.update(files=supplied, output=tmp_path/'legacy-batches', run=tmp_path/'legacy-logs', verifier_inputs=None)
        census_export.run(SimpleNamespace(**options))
        verifier.write_bytes(b'new verifier after legacy exports')
        options['verifier_inputs'] = [verifier]
        # A verifier edit reloads no image batch (docs/design/changes.md,
        # 2026-11-14). The JIT does, so model a newer JIT.
        jit.write_bytes(b'new architecture JIT after legacy exports')
        stamp = (options['run']/'batch-000/run/export.rc.gz').stat().st_mtime_ns + 1
        os.utime(jit, ns=(stamp, stamp))
        collected.clear(); submitted.clear()
        census_export.run(SimpleNamespace(**options))
        assert collected and submitted == [[0, 1]]
        adopted = json.loads((options['run']/'batch-000/verdicts.json').read_text())['objects']
        assert {entry['program'] for entry in adopted.values()} == {'entry-0','entry-1'}
        assert all(entry['tier'] == 'trusted' for entry in adopted.values())

        # JIT code changes invalidate all attempted tiers, while a verifier
        # edit reloads no image tier and a no-op writes nothing.
        jit = tmp_path/'core.o'; jit.write_bytes(b'original JIT')
        engine = dict(mixed)
        engine_rows = []
        for number, function in enumerate(('verified_fixture', 'trusted_fixture',
                                            'native_fixture', 'failed_fixture')):
            name = f'object-0_{number}.o'
            path = tmp_path/name; path.write_bytes(b'engine fixture')
            engine[name] = str(path)
            engine_rows.append('\t'.join([name, function, function, *row[3:]]))
        engine_plan = tmp_path/'engine.tsv'; engine_plan.write_text('\n'.join(engine_rows)+'\n')
        engine['image.tsv'] = str(engine_plan)
        supplied = tmp_path/'engine.json'; supplied.write_text(json.dumps(engine))
        options.update(files=supplied, output=tmp_path/'engine-batches', run=tmp_path/'engine-logs',
                       verifier_inputs=[verifier], jit_inputs=[jit])
        submitted.clear()
        census_export.run(SimpleNamespace(**options))
        assert submitted == [[0, 1, 2, 3]]
        submitted.clear()
        verifier.write_bytes(b'verifier-only edit')
        census_export.run(SimpleNamespace(**options))
        assert submitted == []
        submitted.clear()
        # Migrate old per-object receipts after a sibling has loaded later.
        # A batch-wide export timestamp cannot certify a retained JIT body.
        state = options['run']/'batch-000/verdicts.json'
        old_state = json.loads(state.read_text())
        for entry in old_state['objects'].values():
            entry.pop('jit')
        state.write_text(json.dumps(old_state)+'\n')
        jit.write_bytes(b'changed JIT')
        raw_stamp = options['run']/'batch-000/run/export.rc.gz'
        later = jit.stat().st_mtime_ns + 1_000_000
        os.utime(raw_stamp, ns=(later, later))
        census_export.run(SimpleNamespace(**options))
        assert submitted == [[0, 1, 2, 3]]
        submitted.clear()
        jit.write_bytes(b'another JIT edit')
        census_export.run(SimpleNamespace(**options))
        assert submitted == [[0, 1, 2, 3]]
        submitted.clear()
        snapshot = {str(path): (path.read_bytes(), path.stat().st_mtime_ns)
                    for folder in (options['output'], options['run'])
                    for path in folder.rglob('*') if path.is_file()}
        census_export.run(SimpleNamespace(**options))
        assert not submitted
        assert snapshot == {str(path): (path.read_bytes(), path.stat().st_mtime_ns)
                            for folder in (options['output'], options['run'])
                            for path in folder.rglob('*') if path.is_file()}


def test_current_source_results_feed_the_existing_aot_packager(tmp_path):
    source = tmp_path/'native.c'
    source.write_text('static __attribute__((always_inline)) inline long source_add(long x) { x^=x>>1; x^=x<<2; x^=x>>4; x^=x<<8; x^=x>>16; return x+17; }\n'
                      '__attribute__((section(".init.text"))) long boot(long x) { return source_add(x); }\n')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    compiled, output = tmp_path/'compiled', tmp_path/'prepared'
    (compiled/'7').mkdir(parents=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', compiled/'7/lowered.bc'], check=True)
    original_ir=subprocess.check_output(['llvm-dis-18',compiled/'7/lowered.bc','-o','-'],text=True)
    scalar=build('idioms/constant_loop_counts.cpp',plugin=True)
    transformed=compiled/'7/scalar.bc'
    subprocess.run(['opt-18','-load-pass-plugin='+str(scalar),
                    '-passes=ebpfos-scalar-computations,verify',compiled/'7/lowered.bc',
                    '-o',transformed],check=True)
    transformed.replace(compiled/'7/lowered.bc')
    (compiled/'compilation.json').write_text(json.dumps([
        dict(id='7', function='boot', stage='compiled'),
        dict(id='8', function='backend_failure', stage='codegen')]))
    logs = compiled/'8/logs'
    logs.mkdir(parents=True)
    (logs/'codegen.gz').write_bytes(gzip.compress(b'{"rc":8,"argv":["bpf-codegen"]}\nbody emission failed'))
    prepare(compiled, native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'))
    entries = json.loads((output/'entries.json').read_text())
    assert [entry['target'] for entry in entries] == ['boot']
    assert entries[0]['source_sections'] == ['.init.text']
    origins = entries[0]['scope_records']['boot']['source_origins']
    assert any(record['definition'] and record['definition']['name'] == 'boot'
               for record in origins.values())
    assert any(member['name'] == 'source_add' and member['file'] == str(source)
               for record in origins.values() for member in record['inlined'])
    assert all('instructions_without_location' in record and
               'locations_without_source_scope' in record for record in origins.values())
    generated=[record for record in origins.values()if record['compiler_generated']]
    assert generated and all(record['definition'] is None for record in generated)
    assert any(owner['name']=='source_add' and owner['file']==str(source)
               for record in generated for owner in record['source_owners'])
    assert all(record['outlined_source_gaps'] is not None for record in generated)
    assert all(not record['outlined_source_gaps']['unavailable'] for record in generated)
    # Lose an actual copied C instruction's location before outlining. The
    # creator must retain that gap even after rebasing it to artificial scope.
    lost=tmp_path/'lost-location'; (lost/'compiled/7').mkdir(parents=True)
    lines=original_ir.splitlines()
    damaged=next(index for index,line in enumerate(lines) if re.search(r' = (?:lshr|ashr) ',line) and '!dbg' in line)
    lines[damaged]=re.sub(r', !dbg ![0-9]+', '', lines[damaged])
    # Parent facts cover its own scope only. An unrelated artificial
    # inline scope is still a lost ordinary owner, even with inherited zeros.
    foreign=next(index for index,line in enumerate(lines) if '!DISubprogram(name: "source_add"' in line)
    lines[foreign]=lines[foreign].replace('flags: ', 'flags: DIFlagArtificial | ',1)
    parent=next(index for index,line in enumerate(lines) if line.startswith('define ') and '@boot(' in line)
    lines[parent]=lines[parent].rstrip().removesuffix('{')+'!ebpfos.source.scope.gaps !100000 {'
    lines.append('!100000 = !{!"0", !"0", !"0"}')
    (lost/'source.ll').write_text('\n'.join(lines)+'\n')
    subprocess.run(['llvm-as-18',lost/'source.ll','-o',lost/'input.bc'],check=True)
    subprocess.run(['opt-18','-load-pass-plugin='+str(scalar),
        '-passes=ebpfos-scalar-computations,verify',lost/'input.bc',
        '-o',lost/'compiled/7/lowered.bc'],check=True)
    (lost/'compiled/compilation.json').write_text(json.dumps([dict(id='7',function='boot',stage='compiled')]))
    prepare(lost/'compiled',native,lost/'prepared',build('../aot/census_unit.cpp'),toolchain.path('bpf-codegen'))
    lost_entries=json.loads((lost/'prepared/entries.json').read_text())
    lost_origins=lost_entries[0]['scope_records']['boot']['source_origins']
    assert any(record['compiler_generated'] and
        record['outlined_source_gaps']['instructions_without_location']>0
        for record in lost_origins.values())
    assert any(record['compiler_generated'] and
        record['outlined_source_gaps']['locations_without_source_scope']>0
        for record in lost_origins.values())
    assert (output/'image.tsv').read_text().strip().split('\t')[-2:] == ['0', 'table']
    scope = json.loads((output/'functions.tsv').read_text().strip().split('\t')[-1])
    assert scope['source_origins'] == origins
    # Exact observed origins join only real native-definition records. An
    # inline-only owner does not create a denominator/member entry.
    from runtime.link.image import source_copies, prepare as prepare_image
    root=next(record['definition'] for record in origins.values()
              if record['definition'] and record['definition']['name']=='boot')
    declared=dict(file=root['file'],line=root['line'],source_function=root['name'],unit=root['unit'])
    catalog=dict(functions=[dict(function='boot',native_definitions=['boot'],
        native_definition_sources=[declared],native_copies=['boot']),
        dict(function='source_add',native_definitions=[])],
        entries=[dict(symbol='boot',section='.init.text')],
        components=[dict(root_function='boot',members=['boot','source_add'],
            entry_bindings=[dict(function='boot',target='boot')])])
    joined=source_copies(entries,catalog)
    assert joined[0]['members']==['boot']
    copy=joined[0]['scope_records']['boot']
    assert copy['source_copy']['observed'] and copy['source_copy']['candidate_only']
    assert copy['source_copy_coverage']['required']==[]
    # Optional baseline inputs stay descriptive; their absence does not add
    # an admission condition to an otherwise observed source copy.
    assert copy['source_copy_coverage']['gaps'] == []
    assert copy['source_copy_coverage']['baseline']['optimization_inline_records'] is None
    prepare_image(entries,output/'copy-plan',component_catalog=catalog,pack_objects=True)
    serialized=json.loads((output/'copy-plan/functions.tsv').read_text().strip().split('\t')[-1])
    assert serialized['source_copy_coverage']==copy['source_copy_coverage']
    # Equal source metadata for a shared callable must retain both target
    # bindings; object/program alone cannot identify a publication copy.
    shared = dict(entries[0], members=['boot'])
    prepare_image([shared, dict(shared, target='boot_alias')], output/'alias-plan')
    alias_rows = [line.split('\t') for line in (output/'alias-plan/functions.tsv').read_text().splitlines()]
    assert len(alias_rows) == 2 and {row[4] for row in alias_rows} == {'boot', 'boot_alias'}
    assert alias_rows[0][-1] == alias_rows[1][-1]
    # A physical reservation cannot override the producer's private role.
    # The program remains a load input even when a catalog offers a site.
    resident=dict(entries[0],source_sections=['.text'],text_target=False)
    catalog['entries'][0]['section']='.text'
    private=source_copies([resident],catalog)
    assert len(private)==1 and not private[0]['text_target']
    assert private[0]['scope_records']['boot']['source_copy']['candidate_only']
    synthetic=dict(definition=None,compiler_generated=True,source_owners=[root],inlined=[],
        instructions_without_location=1,locations_without_source_scope=0,
        outlined_source_gaps=dict(instructions_without_location=0,locations_without_source_scope=0,unavailable=False))
    with_bookkeeping=dict(resident,scope_records=dict(boot=dict(source_origins=dict(helper=synthetic))))
    gap_record=source_copies([with_bookkeeping],catalog)[0]['scope_records']['boot']['source_copy_coverage']
    assert 'incomplete_emitted_source_locations' not in gap_record['gaps']
    assert 'incomplete_outlined_source_locations' not in gap_record['gaps']
    synthetic['outlined_source_gaps']['instructions_without_location']=1
    gap_record=source_copies([with_bookkeeping],catalog)[0]['scope_records']['boot']['source_copy_coverage']
    assert 'incomplete_outlined_source_locations' in gap_record['gaps']
    synthetic['outlined_source_gaps']=None
    gap_record=source_copies([with_bookkeeping],catalog)[0]['scope_records']['boot']['source_copy_coverage']
    assert 'missing_generated_source_ownership_observations' in gap_record['gaps']
    assert (output/'7/source.bc').read_bytes() == (compiled/'7/lowered.bc').read_bytes()
    assert (output/'export/files.json').is_file()
    assert (output/'7/source.bc').samefile(compiled/'7/lowered.bc')
    # A later compiler invocation replaces its output. The prepared object's
    # matching input must retain the earlier bytes without another data copy.
    original = (output/'7/source.bc').read_bytes()
    previous = tmp_path/'previous-source.bc'
    previous.hardlink_to(output/'7/source.bc')
    replacement = compiled/'7/replacement.bc'
    source.write_text('long boot(long x) { return x + 19; }\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', replacement], check=True)
    replacement.replace(compiled/'7/lowered.bc')
    assert (output/'7/source.bc').read_bytes() == original
    prepare(compiled, native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'))
    assert (output/'7/source.bc').samefile(compiled/'7/lowered.bc')
    assert previous.read_bytes() == original


def test_source_pass_failure_is_recorded_without_blocking_independent_functions(tmp_path):
    source = tmp_path/'native.c'
    source.write_text('int boot(void) { return 17; }\nint failed(void) { return 23; }\n')
    subprocess.run(['clang-18', '-c', source, '-o', tmp_path/'native.o'], check=True)
    compiled, output = tmp_path/'compiled', tmp_path/'prepared'
    compiled.mkdir(); output.mkdir()
    (compiled/'7').mkdir()
    lowered = tmp_path/'lowered.c'
    lowered.write_text('int boot(void) { return 17; }\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    lowered, '-o', compiled/'7/lowered.bc'], check=True)
    (compiled/'compilation.json').write_text(json.dumps([
        dict(id='7', function='boot', stage='compiled'),
        dict(id='8', function='failed', stage='assembly')]))
    records = prepare(compiled, tmp_path/'native.o', output, build('../aot/census_unit.cpp'),
                      toolchain.path('bpf-codegen'))
    assert {row['function']:row['status'] for row in records} == {
        'boot':'prepared', 'failed':'lowering_failed'}
    assert [entry['target'] for entry in json.loads((output/'entries.json').read_text())] == ['boot']
    assert (output/'export/files.json').is_file()


    # A changed private provider can occur in both text and table holders.
    # Retry both even if their previous compilations succeeded; an unrelated
    # completed entry and an unrelated Native exception stay retained.
    from runtime.link.components import Components
    from runtime.link.image_source import retry_inputs
    retry=tmp_path/'retry';retry.mkdir()
    groups=[dict(id='function:boot',members=['boot'],source_functions=['shared']),
            dict(id='operations:callbacks',members=['callback','shared']),
            dict(id='function:other',members=['other']),
            dict(id='function:failed',members=['failed']),
            dict(id='function:native',members=['native'])]
    catalog=Components(dict(components=groups));catalog.write(retry/'catalog.json')
    saved=[dict(component_id=name,target=name)for name in
           ['function:boot','operations:callbacks','function:other']]
    (retry/'entries.json').write_text(json.dumps(saved))
    native=[dict(component='function:native',reason='backend exception')]
    (retry/'native.json').write_text(json.dumps(native))
    (retry/'producer-failures.json').write_text(json.dumps([dict(component='function:failed')]))
    pending,reused,retained_native=retry_inputs(catalog,retry)
    assert pending=={'function:failed'} and reused==saved and retained_native==native
    pending,reused,retained_native=retry_inputs(catalog,retry,changed_members=['shared'])
    assert pending=={'function:failed','function:boot','operations:callbacks'}
    assert reused==[saved[2]] and retained_native==native
    for ordinal,row in enumerate(saved):
        row['load_ir']=str(retry/'source'/f'component-{ordinal}'/'component-0.package.bc')
    (retry/'entries.json').write_text(json.dumps(saved))
    moved=Components(dict(components=[groups[2],groups[1],groups[0],*groups[3:]]))
    pending,reused,retained_native=retry_inputs(moved,retry)
    assert pending=={'function:failed','function:boot','function:other'}
    assert reused==[saved[1]] and retained_native==native
    left=dict(id='left',kind='function',members=['root','helper'],entry_points=['root'],
        entry_bindings=[dict(function='root',target='native_root')],bindings=[])
    right=dict(id='right',kind='operations',members=['callback','helper'],entry_points=['callback'],
        entry_bindings=[],bindings=[dict(function='callback',variable='callbacks',field='run')])
    joined=Components(dict(components=[left,right])).coalesced('version',source_members=['new_provider']).list()
    assert len(joined)==1 and joined[0]['entry_points']==['callback','root']
    assert joined[0]['members']==['callback','helper','new_provider','root']
    assert joined[0]['private_members']==['helper','new_provider']
    assert joined[0]['entry_bindings']==left['entry_bindings'] and joined[0]['bindings']==right['bindings']
    replacement=Components(dict(components=[dict(id='replacement',members=['boot','callback','other'],source_functions=[])]))
    pending,reused,_=retry_inputs(replacement,retry)
    assert pending=={'replacement'} and not reused
    # Pool-free bound outputs resolve to emitted-N.o. Rebinding a new group
    # must leave those retained objects and the sidecars at their old paths.
    from tools.aot.bind_koperations import next_binding_index
    assert next_binding_index([])==0
    assert next_binding_index([dict(object='/raw/bound-7.o'),
        dict(object='/raw/emitted-12.o'),
        dict(object='/raw/emitted-0.o',constant_pool='/raw/constants-19.o')])==20
    (retry/'emitted-24.o').write_bytes(b'retained raw output')
    assert next_binding_index([],retry)==25
    graph=retry/'source/component-0';graph.mkdir(parents=True)
    (graph/'calls.tsv').write_text('caller\tcallee\tkind\nboot\tnew_provider\timport_boundary\n'
                                  'boot\tnative_provider\timport_boundary\n')
    graph_other=retry/'source/component-2';graph_other.mkdir(parents=True)
    (graph_other/'calls.tsv').write_text('caller\tcallee\tkind\nother\tother\tcompiled_direct\n')
    units=retry/'providers.tsv';units.write_text('function\tunit\nnew_provider\tnew.bc\nnative_provider\tnative.bc\nother\tother.bc\n')
    symbols=retry/'native-symbols';symbols.write_text('native_provider\n')
    expanded=catalog.with_source_providers(units,symbols,retry).list()
    assert expanded[0]['members']==['boot','new_provider']
    assert expanded[0]['private_members']==['boot','new_provider']
    assert 'native_provider'not in expanded[0]['members']and expanded[1:]==groups[1:]


@pytest.mark.parametrize('returncode', [1])
def test_codegen_stage_bug_is_not_an_all_native_image(tmp_path, returncode):
    from runtime.link.pipeline import PipelineBug
    source = tmp_path/'native.c'
    source.write_text('int boot(void) { return 17; }\n')
    subprocess.run(['clang-18', '-c', source, '-o', tmp_path/'native.o'], check=True)
    compiled, output = tmp_path/'compiled', tmp_path/'prepared'
    logs = compiled/'7/logs'
    logs.mkdir(parents=True)
    (compiled/'compilation.json').write_text(json.dumps([
        dict(id='7', function='boot', stage='codegen')]))
    (logs/'codegen.gz').write_bytes(gzip.compress(json.dumps(
        dict(rc=returncode, argv=['bpf-codegen'])).encode()+b'\nraw error'))
    output.mkdir()
    (output/'entries.json').write_text('[]\n')
    with pytest.raises(PipelineBug):
        prepare(compiled, tmp_path/'native.o', output, tmp_path/'unused', tmp_path/'unused')
    assert not (output/'entries.json').exists()
    assert not (output/'manifest.json').exists()


def test_packaging_bug_retains_diagnostics_without_publishing_partial_image(tmp_path):
    census, output = tmp_path/'census', tmp_path/'prepared'
    (census/'rows').mkdir(parents=True)
    (census/'units').mkdir()
    (census/'rows/0.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(id=0, function='boot', compiled=True)).encode()))
    (census/'units/0.bc.gz').write_bytes(gzip.compress(b'retained compiler output'))
    native = tmp_path/'native.c'
    native.write_text('int boot(void) { return 17; }\n')
    subprocess.run(['clang-18', '-c', native, '-o', tmp_path/'native.o'], check=True)
    compiler = tmp_path/'broken-packager'
    compiler.write_text('#!/bin/sh\necho "unrestored native finite pointer result ABI"\nexit 1\n')
    compiler.chmod(0o755)
    output.mkdir()
    (output/'entries.json').write_text('[]\n')
    with pytest.raises(RuntimeError, match='AOT packaging pipeline bug'):
        prepare(census, tmp_path/'native.o', output, compiler, tmp_path/'unused-codegen')
    assert not (output/'entries.json').exists()
    # The diagnostics go to preparation-failed.csv; preparation.csv is not
    # written, so make runs census again.
    assert list(csv.DictReader((output/'preparation-failed.csv').open()))[0]['status'] == 'package_failed'
    assert not (output/'preparation.csv').exists()
    assert 'unrestored native finite pointer result ABI' in (output/'0/package.log').read_text()


def test_boot_body_and_native_call_survive_packaging(tmp_path):
    qualify_type_names(tmp_path/'type-names')
    qualify_percpu_layout(tmp_path/'percpu-layout')
    # Direct calls, typed callback addresses and integer addresses share the
    # same NativeSet identity while keeping distinct relocation contracts.
    subprocess.run([build('native_set/test_compiler_imports.cpp'),
                    tmp_path/'callback-imports.btf'], check=True)
    # Real BPF emission must describe each fixed-arity extern even when the
    # source declaration has no DISubprogram (the whole-image crash case).
    from tools import toolchain
    from tools.componentizer.btf.btf_report import read_btf
    # Original option B facts from independent packaged units must survive
    # parallel generation, and relocation must retain their candidate scope.
    from runtime.link.source_proposal import original_facts
    from tools.aot.bind_koperations import relocate
    original_entries = []
    for name in ('only_a', 'only_b'):
        folder = tmp_path/name
        folder.mkdir()
        source = folder/'source.c'
        source.write_text('struct link { struct link *next, *other; int value; };\n'
                          'int walk(struct link *p, unsigned n) { int sum=0; '
                          'for(unsigned i=0;i<n;++i,p=p->next) sum+=p->value; return sum; }\n'
                          'int guarded_walk(struct link *p, unsigned n) { int sum=0; '
                          'while(p && n--) { sum+=p->value; p=p->next; } return sum; }\n'
                          'int common(int *p) { return *p; }\n'
                          'int mixed(int *p) { int v = *p; if(p) v += *(volatile int *)p; return v; }\n'+
                          'int '+name+'(int *p) { return *p; }\n')
        subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm',
                        '-fno-delete-null-pointer-checks',
                        '-c', source, '-o', folder/'load.bc'], check=True)
        original_entries.append(dict(object=str(folder/'program.o')))
    facts = original_facts(original_entries, toolchain.path('bpf-codegen'),
                           tmp_path/'original-facts', jobs=2)
    recorded = json.loads(facts.read_text())['functions']
    assert set(recorded) == {'common', 'mixed', 'only_a', 'only_b', 'walk', 'guarded_walk'}
    assert all(recorded[name] == ['arg0:p'] for name in ('common', 'mixed', 'only_a', 'only_b')), recorded
    assert recorded['guarded_walk'] == [], recorded
    assert any('^' in path for path in recorded['walk']), recorded
    # Reordered/split loops may retain the original pointer walk, while a
    # changed next-field cannot acquire its source permission. Neither loop
    # needs a fabricated trip limit or any executable rewrite.
    for label, field in (('same', 'next'), ('different', 'other')):
        source = tmp_path/('walk-'+label+'.c')
        source.write_text('struct link { struct link *next, *other; int value; };\n'
            'int walk(struct link *p, unsigned n) {\n int sum=0;\n'
            ' for(unsigned i=0;i<n;++i,p=p->'+field+') sum+=p->value;\n return sum;\n}\n')
        unit, obj = source.with_suffix('.bc'), source.with_suffix('.o')
        subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm',
                        '-c', source, '-o', unit], check=True)
        subprocess.run([toolchain.path('bpf-codegen'), '--source-invariants-from='+str(facts),
                        unit, '-o', obj], check=True)
        tags = {part for part in obj.read_bytes().split(b'\0')
                if part.startswith(b'source:unchecked:')}
        assert bool(tags) == (label == 'same'), (label, tags, recorded['walk'])
    memory_source, memory_ir = tmp_path/'memory.c', tmp_path/'memory.ll'
    memory_source.write_text('void memory_only(int *p) { asm volatile(""::"r"(p):"memory"); }\n'
        'void guarded_memory(int *p) { if(p) asm volatile(""::"r"(p):"memory"); }\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-S', '-emit-llvm',
                    '-c', memory_source, '-o', memory_ir], check=True)
    memory_ir.write_text('\n'.join(line+', !ebpfos.koperation.func !99000, '
        '!ebpfos.koperation.memory !99001' if 'asm sideeffect' in line else line
        for line in memory_ir.read_text().splitlines())+
        '\n!99000 = !{i32 1}\n!99001 = !{i32 0, i32 4, i1 true}\n')
    memory_facts = tmp_path/'memory-facts.json'
    subprocess.run([toolchain.path('bpf-codegen'), '--source-invariant-facts='+str(memory_facts),
                    memory_ir], check=True)
    assert json.loads(memory_facts.read_text())['functions'] == {
        'memory_only': ['arg0:p'], 'guarded_memory': []}
    candidate = tmp_path/'candidate.c'
    candidate.write_text('int only_a(int *p, int *q) {\n int a = *p;\n return a + *q;\n}\n')
    unit, emitted, rebound = (tmp_path/name for name in ('candidate.bc', 'candidate.o', 'rebound.o'))
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    candidate, '-o', unit], check=True)
    option = '--source-invariants-from='+str(facts)
    subprocess.run([toolchain.path('bpf-codegen'), option, unit, '-o', emitted], check=True)
    relocate(emitted, rebound, {}, ir=unit, codegen=toolchain.path('bpf-codegen'),
             pool_namespace='source-scope', codegen_options=(option,))
    for obj in (emitted, rebound):
        tags = {part.decode() for part in obj.read_bytes().split(b'\0')
                if part.startswith(b'source:unchecked:')}
        assert len(tags) == 1, tags
        coordinates = next(iter(tags)).rsplit('|', 1)[1].split(',')
        assert {int(coordinate) >> 10 for coordinate in coordinates} == {2}, tags
    assert 'arg1:q' not in recorded['only_a']
    varargs=tmp_path/'varargs.c'
    varargs.write_text('extern long variadic(void *,...);\n'
        'long arity_entry(void *p){return variadic(p)+variadic(p,7L)+'
        'variadic(p,(void *)0)+variadic(p,9L,3L);}\n')
    raw=tmp_path/'varargs.bc';packaged=tmp_path/'varargs-packaged.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',varargs,'-o',raw],check=True)
    subprocess.run([build('../aot/census_unit.cpp'),raw,'arity_entry',packaged],check=True)
    for label,unit in [('raw',raw),('packaged',packaged)]:
        obj=tmp_path/('varargs-'+label+'.o')
        subprocess.run([toolchain.path('bpf-codegen'),unit,'-o',obj],check=True)
        functions=read_btf(obj,tool=toolchain.path('btf-versions'))['functions']
        prototypes=[json.loads(row['prototype']) for name,rows in functions.items()
                    if name=='variadic' or name.startswith('variadic___') for row in rows]
        assert sorted(len(row[2]) for row in prototypes)==[1,2,2,3],prototypes
    source = tmp_path/'boot.c'
    source.write_text('''
extern long callee(long, long, long, long, long, long);
__attribute__((section(".init.text"), noinline))
long boot(long a, long b, long c, long d, long e, long f) {
    return callee(a + 1, b + 2, c + 3, d + 4, e + 5, f + 6);
}
''')
    before, after = tmp_path/'before.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', before], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), before, 'boot', after], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert 'section ".ksyms"' in text
    assert 'section "component/boot"' in text
    # Exercise the installed backend's real allocator interface, retaining
    # the original callable body and entry while LLVM allocates registers.
    from tools.aot.elf import ELF
    for allocator in ('greedy', 'pbqp'):
        obj = tmp_path/('boot-'+allocator+'.o')
        subprocess.run([toolchain.path('bpf-codegen'),
                        '--llvm-option=--regalloc='+allocator, after, '-o', obj], check=True)
        assert 'boot' in {name for _, name, _, _, _ in ELF(obj, machine=247).functions()}
    for name, path in [('before', before), ('after', after)]:
        subprocess.run(['llvm-extract-18', '--func=boot', path, '-o',
                        tmp_path/(name+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'before.root.bc',
                    tmp_path/'after.root.bc'], check=True)
    # A retained lowered root may have lost a physical formal while its
    # source debug signature still describes the original argument slots.
    retained = subprocess.check_output(['llvm-dis-18', before, '-o', '-'], text=True)
    retained = re.sub(r', i64 noundef %5(?=\))', '', retained, count=1)
    retained = re.sub(r'%5\b', '0', retained)
    retained = re.sub(r'%([0-9]+)', r'%value\1', retained)
    # Earlier BPF lowering can already encode a pointer result as scalar bits.
    scope = re.search(r'!DISubprogram\(name: "boot".*?type: !([0-9]+)', retained).group(1)
    types = re.search(r'!'+scope+r' = !DISubroutineType\(types: !([0-9]+)', retained).group(1)
    retained = re.sub(r'(!'+types+r' = !\{)![0-9]+', r'\g<1>!1000000', retained)
    retained += '!1000000 = !DIBasicType(name: "__ebpfos_address_result", size: 64, encoding: DW_ATE_unsigned)\n'
    retained = retained.replace('define dso_local i64 @boot(', 'define dso_local ptr @boot(')
    retained = re.sub(r'ret i64 (%value[0-9]+)',
                      r'%address = inttoptr i64 \1 to ptr\n  ret ptr %address', retained)
    pruned, projected = tmp_path/'pruned.ll', tmp_path/'projected.bc'
    pruned.write_text(retained)
    subprocess.run([build('../aot/census_unit.cpp'), pruned, 'boot', projected], check=True)
    actual = subprocess.check_output(['llvm-dis-18', projected, '-o', '-'], text=True)
    scope = re.search(r'!DISubprogram\(name: "boot".*?type: !([0-9]+)', actual).group(1)
    types = re.search(r'!'+scope+r' = !DISubroutineType\(types: !([0-9]+)', actual).group(1)
    assert len(re.search(r'!'+types+r' = !\{([^}]+)\}', actual).group(1).split(',')) == 6
    assert '!ebpfos.source.value-abi' in actual
    assert '!ebpfos.native.constant-formals' in actual
    for label, path in [('pruned', pruned), ('projected', projected)]:
        subprocess.run(['llvm-extract-18', '--func=boot', path, '-o', tmp_path/(label+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'pruned.root.bc', tmp_path/'projected.root.bc'], check=True)

    # IPO splits a source record into a pointer field and raw scalar bits.
    # Extraction exports the root, but only an entry-local debug value retains
    # the pointer field's type. Its original source signature remains separate.
    promoted = tmp_path/'promoted.ll'
    promoted.write_text('''
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
target triple = "bpf"
declare void @llvm.dbg.value(metadata, metadata, metadata)
define dso_local i64 @promoted(ptr %field, i32 %bits, ptr %state, i64 %x, i64 %y, i64 %z) !dbg !4 {
  call void @llvm.dbg.value(metadata ptr undef, metadata !12, metadata !DIExpression()), !dbg !11
  call void @llvm.dbg.value(metadata ptr %state, metadata !13, metadata !DIExpression()), !dbg !11
  call void @llvm.dbg.value(metadata i64 %x, metadata !14, metadata !DIExpression()), !dbg !11
  call void @llvm.dbg.value(metadata i64 %y, metadata !15, metadata !DIExpression()), !dbg !11
  call void @llvm.dbg.value(metadata i64 %z, metadata !16, metadata !DIExpression()), !dbg !11
  call void @llvm.dbg.value(metadata ptr %field, metadata !17, metadata !DIExpression()), !dbg !11
  %sum = add i64 %x, %z, !dbg !11
  ret i64 %sum, !dbg !11
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!2}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "promoted.c", directory: ".")
!2 = !{i32 2, !"Debug Info Version", i32 3}
!4 = distinct !DISubprogram(name: "promoted", scope: !1, file: !1, line: 1, type: !5, scopeLine: 1, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0, retainedNodes: !18)
!5 = !DISubroutineType(types: !6)
!6 = !{!7, !8, !8, !7, !7, !7}
!7 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!8 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !9, size: 64)
!9 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "source_record", file: !1, line: 1, size: 64, elements: !10)
!10 = !{}
!11 = !DILocation(line: 1, column: 1, scope: !4)
!12 = !DILocalVariable(name: "record", arg: 1, scope: !4, file: !1, line: 1, type: !8)
!13 = !DILocalVariable(name: "state", arg: 2, scope: !4, file: !1, line: 1, type: !8)
!14 = !DILocalVariable(name: "x", arg: 3, scope: !4, file: !1, line: 1, type: !7)
!15 = !DILocalVariable(name: "y", arg: 4, scope: !4, file: !1, line: 1, type: !7)
!16 = !DILocalVariable(name: "z", arg: 5, scope: !4, file: !1, line: 1, type: !7)
!17 = !DILocalVariable(name: "field", scope: !4, file: !1, line: 1, type: !8)
!18 = !{!12, !13, !14, !15, !16, !17}
''')
    physical = tmp_path/'physical.bc'
    subprocess.run([build('../aot/census_unit.cpp'), promoted, 'promoted', physical], check=True)
    actual = subprocess.check_output(['llvm-dis-18', physical, '-o', '-'], text=True)
    scope = re.search(r'!DISubprogram\(name: "promoted".*?type: !([0-9]+)', actual).group(1)
    types = re.search(r'!'+scope+r' = !DISubroutineType\(types: !([0-9]+)', actual).group(1)
    assert len(re.search(r'!'+types+r' = !\{([^}]+)\}', actual).group(1).split(',')) == 7
    assert '!ebpfos.source.value-abi' in actual and '__ebpfos_bits32' in actual
    assert re.search(r'!DILocalVariable\(name: "field", scope:', actual)
    assert re.search(r'!DILocalVariable\(name: "state", arg: 3,', actual)
    assert re.search(r'!DILocalVariable\(name: "z", arg: 6,', actual)
    for label, path in [('promoted', promoted), ('physical', physical)]:
        subprocess.run(['llvm-extract-18', '--func=promoted', path, '-o', tmp_path/(label+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'promoted.root.bc', tmp_path/'physical.root.bc'], check=True)

    # A source formal owns its type even when an entry-local alias describes
    # the same pointer with another pointee type, in either debug record order.
    state_binding = '  call void @llvm.dbg.value(metadata ptr %state, metadata !13, metadata !DIExpression()), !dbg !11\n'
    alias_binding = '  call void @llvm.dbg.value(metadata ptr %state, metadata !19, metadata !DIExpression()), !dbg !11\n'
    for local_first in (False, True):
        alias = tmp_path/('alias-first.ll' if local_first else 'formal-first.ll')
        alias.write_text(promoted.read_text().replace(state_binding,
            alias_binding+state_binding if local_first else state_binding+alias_binding)+'''
!19 = !DILocalVariable(name: "alias", scope: !4, file: !1, line: 1, type: !20)
!20 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
''')
        projected_alias = alias.with_suffix('.bc')
        subprocess.run([build('../aot/census_unit.cpp'), alias, 'promoted', projected_alias], check=True)
        actual = subprocess.check_output(['llvm-dis-18', projected_alias, '-o', '-'], text=True)
        scope = re.search(r'!DISubprogram\(name: "promoted".*?type: !([0-9]+)', actual).group(1)
        types = re.search(r'!'+scope+r' = !DISubroutineType\(types: !([0-9]+)', actual).group(1)
        arguments = re.search(r'!'+types+r' = !\{([^}]+)\}', actual).group(1).split(',')
        assert len(arguments) == 7
        formal_type = re.search(r'!DILocalVariable\(name: "state", arg: 3,.*?type: (![0-9]+)', actual).group(1)
        assert arguments[3].strip() == formal_type
        assert re.search(r'!DILocalVariable\(name: "alias", scope:', actual)
        for label, path in [('source', alias), ('projected', projected_alias)]:
            subprocess.run(['llvm-extract-18', '--func=promoted', path, '-o',
                            tmp_path/(alias.stem+'-'+label+'.root.bc')], check=True)
        subprocess.run(['llvm-diff-18', tmp_path/(alias.stem+'-source.root.bc'),
                        tmp_path/(alias.stem+'-projected.root.bc')], check=True)

    # A retained scalar ksym must regain its original record description
    # after the matching image becomes available, including unwrapped VARs.
    source = tmp_path/'native-record.c'
    source.write_text('struct native_record { unsigned long value; };\n'
                      'struct native_record native_record __attribute__((section(".data.native_record")))={7};\n'
                      'unsigned long observe(void){return native_record.value;}\nint main(void){return 0;}\n')
    image, unit = tmp_path/'native-record', tmp_path/'native-record.bc'
    subprocess.run(['clang-18', '-O2', '-g', '-gdwarf-5', '-no-pie',
                    '-Wl,--unique=.data.native_record', source, '-o', image], check=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', unit], check=True)
    binder = build('native_set/typed_kernel_globals.cpp')
    scalar, bound = tmp_path/'scalar.bc', tmp_path/'typed.bc'
    subprocess.run([binder, unit, image, scalar], check=True)
    fixture = tmp_path/'native-record.btf'
    subprocess.run([build('native_set/test_kernel_symbol_addresses.cpp'), fixture], check=True)
    subprocess.run(['llvm-objcopy-18', '--add-section=.BTF='+str(fixture), image], check=True)
    subprocess.run([binder, scalar, image, bound], check=True)
    def loader_type(path):
        text = subprocess.check_output(['llvm-dis-18', path, '-o', '-'], text=True)
        global_line = next(line for line in text.splitlines() if line.startswith('@native_record ='))
        expression = re.search(r'!dbg !([0-9]+)', global_line).group(1)
        variable = re.search(r'!'+expression+r' = !DIGlobalVariableExpression\(var: !([0-9]+)', text).group(1)
        kind = re.search(r'!'+variable+r' = .*?DIGlobalVariable\(.*?type: !([0-9]+)', text).group(1)
        return next(line for line in text.splitlines() if line.startswith('!'+kind+' ='))
    assert 'DW_TAG_const_type' in loader_type(scalar)
    assert 'DW_TAG_structure_type' in loader_type(bound) and '"native_record"' in loader_type(bound)
    subprocess.run(['llvm-diff-18', scalar, bound, 'observe'], check=True)
    repeated = tmp_path/'typed-again.bc'
    subprocess.run([binder, bound, image, repeated], check=True)
    subprocess.run(['llvm-diff-18', bound, repeated], check=True)


@pytest.mark.parametrize('pic,model', [(False, 'small'), (False, 'kernel'), (True, 'small')])
def test_source_pic_setting_survives_aot_packaging(tmp_path, pic, model):
    source = tmp_path/'pic.c'
    source.write_text('extern long value; long address(void) { return (long)&value; }\n')
    native, before, after = tmp_path/'native.bc', tmp_path/'before.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-target', 'x86_64-linux-gnu', '-O2', '-g',
                    '-fPIC' if pic else '-fno-pic', '-mcmodel='+model,
                    '-emit-llvm', '-c', source, '-o', native], check=True)
    subprocess.run([toolchain.path('inlineasm-retarget'), native, before], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), before, 'address', after], check=True)
    # Reusing an ABI-restored module also reuses its BTF annotation tuples.
    # Repackaging must retain the source code model and its existing tag.
    repeated = tmp_path/'repeated.bc'
    subprocess.run([build('../aot/census_unit.cpp'), after, 'address', repeated], check=True)
    text = subprocess.check_output(['llvm-dis-18', repeated, '-o', '-'], text=True)
    assert ('aot:pic' in text) == pic
    assert text.count('!"aot:pic"') == int(pic)
    assert text.count('!"aot:kernel-code-model"') == int(model == 'kernel')
    obj = tmp_path/'program.o'
    subprocess.run(['llc-18', '-filetype=obj', repeated, '-o', obj], check=True)
    btf = tmp_path/'program.btf'
    subprocess.run(['llvm-objcopy-18', '--dump-section=.BTF='+str(btf), obj], check=True)
    assert (b'aot:pic\0' in btf.read_bytes()) == pic
    assert (b'aot:kernel-code-model\0' in btf.read_bytes()) == (model == 'kernel')


def test_register_entry_and_callable_view_keep_distinct_contracts(tmp_path):
    import re
    source = tmp_path/'register.c'
    source.write_text('__attribute__((noinline)) long custom(long n){return n+3;}\n'
                      'long caller(long n){return custom(n);}\n')
    original = tmp_path/'original.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                    '-c', source, '-o', original], check=True)
    text = subprocess.check_output(['llvm-dis-18', original, '-o', '-'], text=True)
    text, replacements = re.subn(r'(^define[^\n]*@custom\([^\n]*?)( !dbg)',
        r'\1 "ebpfos.asm.register-abi"\2', text, flags=re.M)
    assert replacements == 1
    ir = tmp_path/'original.ll';ir.write_text(text)
    subprocess.run(['llvm-as-18', ir, '-o', original], check=True)
    compiler = build('../aot/census_unit.cpp')
    for name in ['custom', 'caller']:
        packaged = tmp_path/(name+'.bc')
        subprocess.run([compiler, '--native-entry', '.ref.text', original, name, packaged], check=True)
        once = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
        assert '@__ebpfos_asm_view_custom(' in once
        assert ('!"aot:native-register-entry"' in once) == (name == 'custom')
        # The native entry shares the existing body; it adds no forwarding call.
        if name == 'custom':
            body = once.split('@custom(', 1)[1].split('\n}', 1)[0]
            assert 'call i64 @__ebpfos_asm_view_custom' not in body
        else:
            assert not re.search(r'^define[^\n]*@custom\(', once, re.M)
            assert 'call i64 @__ebpfos_asm_view_custom(' in once
        repeated = tmp_path/(name+'-repeated.bc')
        subprocess.run([compiler, '--native-entry', '.ref.text', packaged, name, repeated], check=True)
        twice = subprocess.check_output(['llvm-dis-18', repeated, '-o', '-'], text=True)
        functions = lambda ir:re.findall(r'^define[^\n]*@([^\(]+)\(', ir, re.M)
        assert functions(once) == functions(twice)


def prepare_register_call_source(folder, compiler, codegen):
    """Use the shared MC lifter and source producer, not a C ABI surrogate."""
    from tools.componentizer.whole_kernel.compile_source import compile_source
    source, assembly = folder/'register.c', folder/'register.S'
    source.write_text('''
unsigned long section_register_caller(unsigned char *to,const unsigned char *from,unsigned long n) {
 asm volatile("call section_register_copy" : "+c"(n) : "D"(to),"S"(from)
              : "rax","r8","r9","memory","cc");
 return n;
}
''')
    assembly.write_text('''
.text
.globl section_register_copy
.type section_register_copy,@function
section_register_copy:
 mov %rdi,%r8
 mov %rsi,%r9
 test %rcx,%rcx
 je 2f
1: movb (%r9),%al
 movb %al,(%r8)
 inc %r8
 inc %r9
 dec %rcx
 jne 1b
2: ret
.size section_register_copy,.-section_register_copy
.section .note.GNU-stack,"",@progbits
''')
    flags = ['clang-18', '-O1', '-g', '-fno-pic', '-fno-asynchronous-unwind-tables',
             '-ffunction-sections']
    before, native = folder/'before.bc', folder/'native.o'
    subprocess.run([*flags, '-emit-llvm', '-c', source, '-o', before], check=True)
    subprocess.run([*flags, '-c', source, '-o', folder/'caller.o'], check=True)
    subprocess.run(['llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj',
                    assembly, '-o', folder/'assembly.o'], check=True)
    subprocess.run(['ld.lld-18', '-r', folder/'caller.o', folder/'assembly.o', '-o', native], check=True)
    lifted = folder/'lifted.bc'
    catalog, features = folder/'catalog.json', folder/'features.tsv'
    catalog.write_text(json.dumps(dict(functions=[dict(function='section_register_copy',
        size=1, source_candidates=[dict(object=str(native), nonrelocated_bytes_match=True)])])))
    features.write_text('7 0\n')
    subprocess.run(['opt-18', '-load-pass-plugin='+str(build('plan/asm_file_batch.cpp',
                    plugin=True, defines=('EBPFOS_ASM_BATCH_PLUGIN',))),
                    '-passes=ebpfos-asm-file-batch,verify', before, '-o', lifted],
                   check=True, env=dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(catalog),
                    EBPFOS_ASM_FILES_FEATURES=str(features), EBPFOS_ASM_FILES_IMAGE='none',
                    EBPFOS_ASM_FILES_REPORT=str(folder/'lifting.json')))
    lifted_ir = subprocess.check_output(['llvm-dis-18', lifted, '-o', '-'], text=True)
    # This is a C-callable view with its proved constant result projected
    # away. The original file-assembly entry stays native at export/link.
    assert 'define void @section_register_copy(ptr' in lifted_ir
    subprocess.run(['pahole', '-J', native], check=True)
    compiled, prepared = folder/'compiled', folder/'prepared-registers'
    rows = compile_source([lifted], compiler, native, compiled, jobs=1)
    assert all(row['stage'] == 'compiled' for row in rows)
    providers = folder/'providers.json'
    providers.write_text(json.dumps({row['function']:str(compiled/row['id']/'lowered.bc')
                                    for row in rows}))
    native_symbols = folder/'native-symbols.txt'
    native_symbols.write_text('\n'.join(row['function'] for row in rows)+'\n')
    prepare(compiled, native, prepared, build('../aot/census_unit.cpp'), codegen, jobs=1,
            providers=providers, native_symbols=native_symbols)
    return native, prepared


def test_compiler_frame_records_match_llvm_reader(tmp_path):
    source = tmp_path/'frames.c'
    source.write_text('''
__attribute__((noinline)) long helper(long x) {
    volatile char local[96]; local[3] = x; return local[3];
}
long entry(long x) {
    volatile char local[32]; local[5] = x; return helper(local[5]);
}
''')
    obj = tmp_path/'frames.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                    '-c', source, '-o', obj], check=True)
    records = json.loads(subprocess.check_output(
        ['llvm-readelf-18', '--elf-output-style=JSON', '--stack-sizes', obj]))[0]['StackSizes']
    expected = {name: row['Entry']['Size'] for row in records for name in row['Entry']['Functions']}
    assert frames(obj) == expected
    # Decode a complete wide ULEB value and leave an unattributed record
    # unassigned. Truncated records still fail at the actual byte read.
    from tools.aot.elf import ELF, RELA
    image=ELF.empty();image.header[2]=247
    text=image.add_section('.text',b'\0'*8,flags=6,align=8)
    image.add_global('frame',text,size=8);image.symbols[-1][1]=0x12
    stack=image.add_section('.stack_sizes',b'\0'*8+b'\x80'*5+b'\x20'+b'\0'*8+b'\x01')
    image.add_section('.rela.stack_sizes',RELA.pack(0,(1<<32)|2,0),kind=4,
                      link=image.symtab,info=stack,align=8,entsize=RELA.size)
    wide=tmp_path/'wide-frame.o';image.write(wide)
    assert frames(wide)=={'frame':1<<40}
    image.sections[stack].data=b'\0'*8+b'\x80'
    image.write(wide)
    with pytest.raises(IndexError):
        frames(wide)


def test_native_retention_does_not_import_unrelated_boot_storage(tmp_path):
    source = tmp_path/'retention.c'
    source.write_text('''
extern long native_boot_stack[];
__attribute__((used, weak)) void *boot_template = native_boot_stack;
__attribute__((section(".init.text"))) long boot(long x) { return x+1; }
''')
    before, after = tmp_path/'before.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', before], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), before, 'boot', after], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert '@boot_template' not in text and '@native_boot_stack' not in text
    for name, path in [('before', before), ('after', after)]:
        subprocess.run(['llvm-extract-18', '--func=boot', path, '-o',
                        tmp_path/(name+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'before.root.bc', tmp_path/'after.root.bc'], check=True)


def test_cursor_codec_is_restored_at_native_symbols_and_calls(tmp_path):
    source = tmp_path/'cursor.ll'
    source.write_text('''
target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
define i64 @writer(ptr %p, i32 %n) #0 !dbg !7 !ebpfos.source.value-abi !10 {
  store i8 42, ptr %p
  ret i64 8
}
define ptr @caller(ptr %p, i32 %n) !dbg !8 {
  %offset = call i64 @writer(ptr %p, i32 %n), !dbg !11
  %decoded = getelementptr i8, ptr %p, i64 %offset
  ret ptr %decoded
}
define i64 @length(ptr %p, i32 %n) {
  %offset = call i64 @writer(ptr %p, i32 %n)
  ret i64 %offset
}
attributes #0 = { "ebpfos.cursor.result"="0" }
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!9}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "cursor.c", directory: "/")
!2 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!3 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !2, size: 64)
!4 = !DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)
!5 = !DISubroutineType(types: !6)
!6 = !{!3, !3, !4}
!7 = distinct !DISubprogram(name: "writer", scope: !1, file: !1, line: 1, type: !5, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!8 = distinct !DISubprogram(name: "caller", scope: !1, file: !1, line: 2, type: !5, scopeLine: 2, spFlags: DISPFlagDefinition, unit: !0)
!9 = !{i32 2, !"Debug Info Version", i32 3}
!10 = !{!5}
!11 = !DILocation(line: 2, column: 1, scope: !8)
''')
    packaged = tmp_path/'packaged.bc'
    subprocess.run([build('../aot/census_unit.cpp'), source, 'caller', packaged], check=True)
    text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    assert 'define ptr @writer(' in text and 'call ptr @writer(' in text
    assert 'ebpfos.cursor.result' not in text and '%decoded =' not in text
    subprocess.run(['clang-18', '-Wno-override-module', '-x', 'ir', '-c', packaged,
                    '-o', tmp_path/'packaged.o'], check=True)
    (tmp_path/'main.c').write_text('''
extern char *writer(char *, int), *caller(char *, int);
extern unsigned long length(char *, int);
int main(void) {
  char data[16] = {0};
  if (writer(data, 1) != data+8 || caller(data, 2) != data+8 || data[0] != 42) return 1;
  if (length(data, 3) != 8) return 3;
  for (int i=1; i<16; ++i) if (data[i]) return 2;
  return 0;
}
''')
    subprocess.run(['clang-18', tmp_path/'main.c', tmp_path/'packaged.o', '-o',
                    tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
    declaration = source.read_text().replace('''define i64 @writer(ptr %p, i32 %n) #0 !dbg !7 !ebpfos.source.value-abi !10 {
  store i8 42, ptr %p
  ret i64 8
}''', '''declare !dbg !7 !ebpfos.source.value-abi !10 i64 @writer(ptr, i32) #0''').replace(
        '!7 = distinct !DISubprogram', '!7 = !DISubprogram').replace(
        'line: 1, type: !5, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)',
        'line: 1, type: !5, scopeLine: 1, spFlags: 0)')
    (tmp_path/'declaration.ll').write_text(declaration)
    subprocess.run([build('../aot/census_unit.cpp'), tmp_path/'declaration.ll',
                    'caller', tmp_path/'declaration.bc'], check=True)
    subprocess.run(['clang-18', '-Wno-override-module', '-x', 'ir', '-c',
                    tmp_path/'declaration.bc', '-o', tmp_path/'declaration.o'], check=True)
    (tmp_path/'native.c').write_text('char *writer(char *p, int n) { *p=42; return p+8; }')
    subprocess.run(['clang-18', tmp_path/'main.c', tmp_path/'native.c', tmp_path/'declaration.o',
                    '-o', tmp_path/'check-declaration'], check=True)
    subprocess.run([tmp_path/'check-declaration'], check=True)
    source.write_text(source.read_text()+'\n@escaped = global ptr @writer\n')
    result = subprocess.run([build('../aot/census_unit.cpp'), source, 'caller', packaged],
                            capture_output=True, text=True)
    assert result.returncode==0,result.stderr
    subprocess.run(['clang-18','-Wno-override-module','-x','ir','-c',packaged,'-o',tmp_path/'escaped.o'],check=True)
    (tmp_path/'escaped-main.c').write_text('extern char *caller(char *,int);int main(void){char data[16]={0};return caller(data,2)!=data+8 || data[0]!=42;}')
    subprocess.run(['clang-18',tmp_path/'escaped-main.c',tmp_path/'escaped.o','-o',tmp_path/'escaped-check'],check=True)
    subprocess.run([tmp_path/'escaped-check'],check=True)


def prepare_retained_source_provider(tmp_path, refresh_symbols=False, *, private=False, noinstr=False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    source = tmp_path/'source.c'
    source.write_text('extern long helper(long); long root(long x) { return helper(x)+7; }\n')
    helper = tmp_path/'helper.c'
    helper.write_text(('__attribute__((section(".noinstr.text.helper"))) ' if noinstr else '')+
                      'long helper(long x) { return x*13; }\n')
    native = tmp_path/'native.o'
    for c_source, obj in ((source, tmp_path/'root.native.o'), (helper, tmp_path/'helper.native.o')):
        subprocess.run(['clang-18', '-O2', '-g', '-ffunction-sections', '-c',
                        c_source, '-o', obj], check=True)
    subprocess.run(['ld.lld-18', '-r', tmp_path/'root.native.o', tmp_path/'helper.native.o',
                    '-o', native], check=True)
    census = tmp_path/'census'
    unit = census/'7'
    unit.mkdir(parents=True)
    for c_source, output in ((source, unit/'lowered.bc'), (helper, tmp_path/'helper.bc')):
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                        '-c', c_source, '-o', output], check=True)
        if private:
            text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
            text = re.sub(r'\b(call|declare|define)([^\n]*?)(i64 @helper\()',
                          r'\1\2fastcc \3', text)
            ir = output.with_suffix('.ll');ir.write_text(text)
            subprocess.run(['llvm-as-18', ir, '-o', output], check=True)
    (census/'compilation.json').write_text(json.dumps([
        dict(id='7', function='root', stage='compiled')]))
    compiler = build('../aot/census_unit.cpp')
    previous = tmp_path/'previous'
    prepare(census, native, previous, compiler, toolchain.path('bpf-codegen'), jobs=1)
    subprocess.run([compiler, tmp_path/'helper.bc', 'helper', tmp_path/'helper-load.bc'],
                   check=True)
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'helper':str(tmp_path/'helper-load.bc')}))
    native_functions = tmp_path/'native-functions.txt'
    native_functions.write_text('helper\n' if private or noinstr else '')
    output = tmp_path/'closed'
    prepare(census, native, output, compiler, toolchain.path('bpf-codegen'), jobs=1,
            reuse_prepared=previous, providers=providers, native_symbols=native_functions,
            refresh_symbols=refresh_symbols)
    return native, previous, output


@pytest.mark.parametrize('refresh_symbols', [False, True])
def test_retained_package_closes_new_source_providers(tmp_path, refresh_symbols):
    native, previous, output = prepare_retained_source_provider(tmp_path, refresh_symbols)
    from tools.aot.elf import ELF
    names = lambda path: {name for _, name, _, _, _ in ELF(path, machine=247).functions()}
    assert 'helper' not in names(previous/'7/program.o')
    assert 'helper' in names(output/'7/program.o')
    assert not (output/'7/load.bc').is_symlink()
    assert not (output/'7/program.o').is_symlink()
    boundary = tmp_path/'native-functions.txt'
    boundary.write_text('root\nhelper\n')
    native_calls = tmp_path/'native-calls'
    prepare(tmp_path/'census', native, native_calls, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), jobs=1, providers=tmp_path/'providers.json', native_symbols=boundary)
    assert 'helper' not in names(native_calls/'7/program.o')
    # Old independently packaged providers used the same local ordinal for
    # different native callback addresses. Compose their original tags before
    # LLVM can merge the externs merely because their names happen to match.
    compiler = build('../aot/census_unit.cpp')
    # A provider's private byte literal keeps its actual initializer when
    # an earlier caller offered only an opaque Native declaration. Exercise
    # an unresolved witness in the same link and keep a changed literal and
    # an unrelated source-permitted literal private as well.
    folder = tmp_path/'native-literal'; folder.mkdir()
    caller = folder/'caller.ll'
    caller.write_text('''target triple = "bpf"
@literal = external constant [1 x i8], section ".ksyms"
@changed = external constant [1 x i8], section ".ksyms"
@witness = internal unnamed_addr constant [1 x i8] zeroinitializer
declare i64 @literal_helper()
define i64 @literal_root() {
  %value = call i64 @literal_helper()
  ret i64 %value
}
''')
    provider = folder/'provider.ll'
    provider.write_text('''target triple = "bpf"
@literal = internal unnamed_addr constant [1 x i8] zeroinitializer
@changed = internal unnamed_addr constant [1 x i8] c"A"
@witness = external constant [1 x i8], section ".ksyms"
@private_literal = internal unnamed_addr constant [2 x i8] c"x\\00"
define i64 @literal_helper() {
  call void asm sideeffect ".pushsection .discard.literal,\\22a\\22\\0A.quad ${0:c}, ${1:c}, ${2:c}, ${3:c}\\0A.popsection", "i,i,i,i"(ptr @literal, ptr @witness, ptr @private_literal, ptr @changed)
  ret i64 7
}
''')
    providers = folder/'providers.json'
    providers.write_text(json.dumps({'literal_helper':str(provider)}))
    boundary = folder/'native.txt'; boundary.write_text('')
    original = folder/'original.ll'
    original.write_text('''target triple = "bpf"
@literal = internal unnamed_addr constant [1 x i8] zeroinitializer
@changed = internal unnamed_addr constant [1 x i8] zeroinitializer
''')
    linked = folder/'linked.bc'
    subprocess.run([compiler, '--imports', providers, boundary,
                    '--source-objects', original, boundary, caller, 'literal_root', linked], check=True)
    text = subprocess.check_output(['llvm-dis-18', linked, '-o', '-'], text=True)
    # Original private byte literals retain their initializer under the
    # shared constant-pool import policy; an opaque declaration supplies no
    # allocation to bind. The provider's unresolved witness stays Native.
    assert re.search(r'@literal\.\d+ = internal unnamed_addr constant \[1 x i8\] zeroinitializer', text)
    declaration = next(line for line in text.splitlines() if line.startswith('@witness ='))
    assert 'external constant' in declaration and 'section ".ksyms"' in declaration
    assert '@witness.' not in text
    assert '@private_literal = internal unnamed_addr constant' in text
    assert re.search(r'@changed\.\d+ = internal unnamed_addr constant \[1 x i8\] c"A"', text)
    assert re.search(r'ptr @literal\.\d+, ptr @witness, ptr @private_literal', text)
    subprocess.run(['opt-18', '-passes=verify', linked, '-disable-output'], check=True)
    # Native LTO can remove objects used only as ignored C-call arguments.
    # The original source body, not readnone or object size, decides whether
    # its address is unobservable. Other native bindings remain untouched.
    folder=tmp_path/'unused-native-operands';folder.mkdir()
    (folder/'native.c').write_text(chr(10).join([
        'void ignore(int *p, const char *label, void *key) { *p=7; }',
        'long observe(void *key) { return key != (void *)0; }',
        'void unknown(void *key);','']))
    original=folder/'original';original.mkdir()
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',folder/'native.c',
                    '-o',original/'source.bc'],check=True)
    (folder/'candidate.c').write_text(chr(10).join([
        'static int dead,live;',
        'extern void ignore(int *,const char *,void *);',
        'extern long observe(void *); extern void unknown(void *);',
        'long root(int *p) { ignore(p,"site",&dead); unknown(&live); return observe(&live); }','']))
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',
                    folder/'candidate.c','-o',folder/'candidate.bc'],check=True)
    providers=folder/'providers.json';providers.write_text(json.dumps(dict(
        source_root=str(folder),units={name:['original',''] for name in ['ignore','observe','unknown']})))
    boundary=folder/'native.txt';boundary.write_text(chr(10).join(['ignore','observe','unknown','']))
    result=folder/'closed.bc'
    subprocess.run([compiler,'--imports',providers,boundary,folder/'candidate.bc','root',result],check=True)
    text=subprocess.check_output(['llvm-dis-18',result,'-o','-'],text=True)
    ignore=next(line for line in text.splitlines() if 'call void @ignore(' in line)
    assert len(re.findall(r'\bptr\b[^,()]*\bnull\b', ignore))==2 and 'nonnull' not in ignore
    assert not any(line.startswith('@dead =') or line.startswith('@.str =') for line in text.splitlines())
    assert any(line.startswith('@live = external') for line in text.splitlines())
    for name in ['observe','unknown']:
        assert any('call ' in line and '@'+name+'(' in line and '@live' in line for line in text.splitlines())
    subprocess.run(['opt-18','-passes=verify',result,'-disable-output'],check=True)

    for function, callback, body in (
            ('address_root', 'first_callback', 'sink(first_callback)+address_helper(x)'),
            ('address_helper', 'second_callback', 'sink(second_callback)+x')):
        c_source = tmp_path/(function+'.c')
        c_source.write_text('extern long sink(void (*)(void)); extern long address_helper(long); '
                            f'extern void {callback}(void); long {function}(long x) {{ return {body}; }}')
        lowered, packaged = tmp_path/(function+'.bc'), tmp_path/(function+'-load.bc')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                        '-c', c_source, '-o', lowered], check=True)
        subprocess.run([compiler, lowered, function, packaged], check=True)
        text = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
        legacy = re.sub(r'__ebpfos_native_address_[0-9A-F]+', '__ebpfos_native_address', text)
        ir = packaged.with_suffix('.ll');ir.write_text(legacy)
        subprocess.run(['llvm-as-18', ir, '-o', packaged], check=True)
    providers = tmp_path/'address-providers.json'
    providers.write_text(json.dumps({'address_helper':str(tmp_path/'address_helper-load.bc')}))
    boundary = tmp_path/'address-native.txt';boundary.write_text('sink\n')
    composed = tmp_path/'addresses.bc'
    subprocess.run([compiler, '--imports', providers, boundary,
                    tmp_path/'address_root-load.bc', 'address_root', composed], check=True)
    text = subprocess.check_output(['llvm-dis-18', composed, '-o', '-'], text=True)
    for callback in ('first_callback', 'second_callback'):
        name = '__ebpfos_native_address_'+callback.encode().hex().upper()
        assert re.search('@'+name+r' = external', text)
        assert f'name: "{name}", linkageName: "{name}"' in text
        assert f'ksym:name:{callback}' in text
    subprocess.run(['llc-18', '-filetype=obj', composed, '-o', tmp_path/'addresses.o'], check=True)
    _, before, closed = prepare_retained_source_provider(tmp_path/'private', refresh_symbols, private=True)
    assert 'helper' not in names(before/'7/program.o')
    assert 'helper' in names(closed/'7/program.o')
    native, before, closed = prepare_retained_source_provider(tmp_path/'noinstr', refresh_symbols, noinstr=True)
    assert 'helper' not in names(before/'7/program.o')
    assert 'helper' in names(closed/'7/program.o')
    assert 'helper' not in (closed/'native-symbols.txt').read_text().splitlines()
    # A supplied callable namespace remains authoritative when the packager
    # builds its own provider map. Every root still compiles independently.
    folder = tmp_path/'noinstr'
    unit = folder/'census/8'
    unit.mkdir()
    (unit/'lowered.bc').write_bytes((folder/'helper.bc').read_bytes())
    (folder/'census/compilation.json').write_text(json.dumps([
        dict(id='7', function='root', stage='compiled'),
        dict(id='8', function='helper', stage='compiled')]))
    boundary = folder/'native-functions.txt'
    boundary.write_text('root\n')
    automatic = folder/'automatic'
    prepare(folder/'census', native, automatic, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), jobs=1, native_symbols=boundary)
    assert 'helper' in names(automatic/'7/program.o')
    assert {row['target'] for row in json.loads((automatic/'entries.json').read_text())} == {'root', 'helper'}
    assert (automatic/'native-symbols.txt').read_text() == 'root\n'
    entries = json.loads((automatic/'entries.json').read_text())
    assert {row['target']: row['text_target'] for row in entries} == {'root': True, 'helper': False}
    helper_row, = [line.split('\t') for line in (automatic/'image.tsv').read_text().splitlines()
                   if line.split('\t')[2] == 'helper']
    assert helper_row[-2:] == ['0', 'table']
    # Compare direct Source providers with the previous two-pass packaging.
    # The latter first writes every provider, even when nobody imports it.
    reference = folder/'reference'
    reference.mkdir()
    canonical = {}
    for index, name, section in [('7', 'root', '.text.root'),
                                  ('8', 'helper', '.noinstr.text.helper')]:
        provider = reference/(name+'.bc')
        subprocess.run([compiler, '--native-entry', section,
                        folder/'census'/index/'lowered.bc', name, provider], check=True)
        canonical[name] = str(provider)
    table = reference/'providers.json';table.write_text(json.dumps(canonical))
    prepare(folder/'census', native, reference/'prepared', compiler,
            toolchain.path('bpf-codegen'), jobs=1, native_symbols=boundary, providers=table)
    for index in ['7', '8']:
        for name in ['load.bc', 'program.o']:
            actual,expected=automatic/index/name,reference/'prepared'/index/name
            if actual.read_bytes()!=expected.read_bytes():
                if name.endswith('.bc'):
                    import difflib
                    left=subprocess.check_output(['llvm-dis-18',actual,'-o','-'],text=True)
                    right=subprocess.check_output(['llvm-dis-18',expected,'-o','-'],text=True)
                    # Context-local bitcode numbering is not source/code
                    # identity. Compare every IR record; llvm-dis's first
                    # comment merely repeats the two different input paths.
                    left=left.splitlines()[1:];right=right.splitlines()[1:]
                    if left==right:
                        continue
                    detail=chr(10).join(difflib.unified_diff(left,right))
                else:
                    detail=subprocess.check_output(['llvm-readelf-18','-a',actual],text=True)
                    detail+=subprocess.check_output(['llvm-readelf-18','-a',expected],text=True)
                pytest.fail(str(actual)+' differs from '+str(expected)+chr(10)+detail)

    assert (automatic/'preparation.csv').read_bytes() == (reference/'prepared/preparation.csv').read_bytes()
    # The automatic provider list remains the canonical public output.
    assert json.loads((automatic/'providers.json').read_text()) == {
        'root': str(automatic/'7/load.bc'), 'helper': str(automatic/'8/load.bc')}




def test_in_place_source_import_refresh_keeps_complete_provider_modules(tmp_path, monkeypatch):
    native, previous, output = prepare_retained_source_provider(tmp_path)
    # The live provider names the canonical module being refreshed. A reader
    # must see either complete version, never a truncated writer output.
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'helper':str(output/'7/load.bc')}))
    for _ in range(2):
        prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
                toolchain.path('bpf-codegen'), reuse_prepared=output,
                providers=providers, native_symbols=tmp_path/'native-functions.txt')
        text = subprocess.check_output(['llvm-dis-18', output/'7/load.bc', '-o', '-'], text=True)
        assert any(line.startswith('define ') and '@helper(' in line
                   for line in text.splitlines())
        assert not (output/'7/load.tmp.bc').exists()
    # The same reusable directory also supports a no-change refresh. The
    # first one records what each package was made from, as make needs.
    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert (output/'7/inputs.json').is_file()
    original = (output/'7/program.o').read_bytes()
    from tools.aot import census as census_module
    packager = census_module.run
    def unexpected_package(*args, **kwargs):
        raise AssertionError('a completed preparation must not rerun its compiler')
    monkeypatch.setattr('tools.aot.census.run', unexpected_package)
    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert (output/'7/program.o').read_bytes() == original
    # A newer unit packages again, like a make target with a newer input.
    later = (output/'7/inputs.json').stat().st_mtime+60
    os.utime(tmp_path/'census/7/lowered.bc', (later, later))
    packaged = []
    def counted_package(*args, **kwargs):
        packaged.append(args)
        return packager(*args, **kwargs)
    monkeypatch.setattr('tools.aot.census.run', counted_package)
    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert packaged
    # With an unchanged Source, a newer Native image must rebind the package.
    stamp = (output/'7/inputs.json').stat().st_mtime
    os.utime(tmp_path/'census/7/lowered.bc', (stamp-1, stamp-1))
    packaged.clear()
    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert not packaged
    os.utime(native, (stamp+1, stamp+1))
    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert packaged
    # When the base carries its own ELF, that image is the type input. A
    # detached native.btf beside it is a separate product that can lag the
    # image, so its timestamp alone must not rebind anything (KOPS 2026-11-15:
    # one kernel revision's IDs 71176/71220/71268 named kop_* in the image and
    # irq_* in the detached BTF).
    image = tmp_path/'native.vmlinux'
    image.write_bytes(native.read_bytes())
    settled = (output/'7/inputs.json').stat().st_mtime
    os.utime(image, (settled+1, settled+1))
    packaged.clear()
    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert packaged
    settled = (output/'7/inputs.json').stat().st_mtime
    os.utime(image, (settled-2, settled-2))
    (tmp_path/'native.btf').write_bytes(b'stale numbering')
    os.utime(tmp_path/'native.btf', (settled-1, settled-1))
    packaged.clear()
    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert not packaged
    settled = (output/'7/inputs.json').stat().st_mtime
    os.utime(image, (settled+1, settled+1))


    prepare(tmp_path/'census', native, output, build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'), reuse_prepared=output)
    assert packaged
    # A private provider's current Source is newer than its lowered body.
    # Packaging discovers the real import, releases its memory reservation,
    # lets the existing make producer refresh it, then emits the new body.
    from contextlib import contextmanager
    helper = tmp_path/'census/8'
    helper.mkdir()
    (helper/'lowered.bc').write_bytes((tmp_path/'helper.bc').read_bytes())
    (tmp_path/'fresh-helper.c').write_text('long helper(long x) { return x*17; }\n')
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',
                    tmp_path/'fresh-helper.c','-o',helper/'source.bc'],check=True)
    (tmp_path/'census/stages.mk').write_text('# fixture producer\n')
    providers.write_text(json.dumps({'source_root':str(tmp_path/'census'),
                                    'units':{'helper':['8','.text.helper']}}))
    make_calls=[]
    active=[]
    real_run=subprocess.run
    @contextmanager
    def memory_slot(*args):
        active.append(True)
        try:
            yield
        finally:
            active.pop()
    def producer(command,*args,**kwargs):
        if command[0]=='make':
            assert not active
            assert str(helper/'lowered.bc') in command
            make_calls.append(command)
            (helper/'lowered.bc').write_bytes((helper/'source.bc').read_bytes())
            return subprocess.CompletedProcess(command,0)
        return real_run(command,*args,**kwargs)
    monkeypatch.setattr(census_module,'unit_memory_slot',memory_slot)
    monkeypatch.setattr(subprocess,'run',producer)
    prepare(tmp_path/'census',native,output,build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'),reuse_prepared=output,providers=providers,
            native_symbols=tmp_path/'native-functions.txt',jobs=1)
    assert len(make_calls)==1
    text=subprocess.check_output(['llvm-dis-18',output/'7/load.bc','-o','-'],text=True)
    assert re.search(r'mul[^\n]*17',text) or re.search(r'shl[^\n]*4',text)
    assert json.loads((output/'7/provider-units-0.json').read_text())==['8']
    assert (output/'7/package-providers-1.json').is_file()
    # The same dependency protocol lets make produce a provider which has
    # never had a lowered artifact, rather than reporting a packaging bug.
    fresh_source=(helper/'source.bc').read_bytes()
    helper=tmp_path/'census/9'
    helper.mkdir()
    (helper/'source.bc').write_bytes(fresh_source)
    providers.write_text(json.dumps({'source_root':str(tmp_path/'census'),
                                    'units':{'helper':['9','.text.helper']}}))
    make_calls.clear()
    prepare(tmp_path/'census',native,output,build('../aot/census_unit.cpp'),
            toolchain.path('bpf-codegen'),reuse_prepared=output,providers=providers,
            native_symbols=tmp_path/'native-functions.txt',jobs=1)
    assert len(make_calls)==1
    assert json.loads((output/'7/provider-units-0.json').read_text())==['9']
    assert (output/'7/program.o').is_file()

    # A retained census rebinds Native metadata without updating its provider
    # corpus, even when the provider's Source changed since lowering.
    retained = (helper/'lowered.bc').read_bytes(), (helper/'lowered.bc').stat().st_mtime_ns
    (tmp_path/'fresh-helper.c').write_text('long helper(long x) { return x*19; }\n')
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',
                    tmp_path/'fresh-helper.c','-o',helper/'source.bc'],check=True)
    compiler = build('../aot/census_unit.cpp')
    def retained_run(command, *args, **kwargs):
        assert command[0] != 'make', 'retained packaging invoked the Source producer'
        return real_run(command, *args, **kwargs)
    with monkeypatch.context() as retained_patch:
        retained_patch.setattr(subprocess, 'run', retained_run)
        prepare(tmp_path/'census',native,output,compiler,
                toolchain.path('bpf-codegen'),reuse_prepared=output,providers=providers,
                native_symbols=tmp_path/'native-functions.txt',jobs=1,build_providers=False)
    assert retained == ((helper/'lowered.bc').read_bytes(), (helper/'lowered.bc').stat().st_mtime_ns)
    text=subprocess.check_output(['llvm-dis-18',output/'7/load.bc','-o','-'],text=True)
    assert re.search(r'mul[^\n]*17',text) or re.search(r'shl[^\n]*4',text)

    # While one make owns the writer, concurrent import discoveries form
    # one following batch. A failed writer must also wake every waiter.
    from concurrent.futures import ThreadPoolExecutor
    import threading
    for fails in (False, True):
        lowering = census_module.ProviderLowering(tmp_path/'census', 4)
        entered, release = threading.Event(), threading.Event()
        batches, writing = [], []
        def blocked_make(command, **kwargs):
            assert not writing
            writing.append(True)
            try:
                batches.append({Path(arg).parent.name for arg in command
                                if str(arg).endswith('/lowered.bc')})
                if len(batches) == 1:
                    entered.set()
                    assert release.wait(10)
                    if fails:
                        raise subprocess.CalledProcessError(2, command)
                return subprocess.CompletedProcess(command, 0)
            finally:
                writing.pop()
        monkeypatch.setattr(subprocess, 'run', blocked_make)
        with ThreadPoolExecutor(max_workers=4) as pool:
            first = pool.submit(lowering.require, ['a'])
            assert entered.wait(10)
            rest = [pool.submit(lowering.require, [unit]) for unit in ('b', 'c', 'b')]
            try:
                with lowering.condition:
                    assert lowering.condition.wait_for(
                        lambda: {'b', 'c'} <= lowering.pending, timeout=10)
            finally:
                release.set()
            if fails:
                with pytest.raises(subprocess.CalledProcessError):
                    first.result(timeout=10)
                for future in rest:
                    with pytest.raises(RuntimeError, match='provider lowering failed') as error:
                        future.result(timeout=10)
                    assert isinstance(error.value.__cause__, subprocess.CalledProcessError)
                assert not lowering.ready
                assert batches == [{'a'}]
            else:
                for future in (first, *rest):
                    future.result(timeout=10)
                assert lowering.ready == {'a', 'b', 'c'}
                assert batches == [{'a'}, {'b', 'c'}]


@pytest.mark.parametrize('input_state', ['missing', 'source-empty', 'backend-refused'])
def test_absent_results_differ_from_completed_empty_inputs(tmp_path, input_state):
    source = tmp_path/'native.c'
    source.write_text('int boot(void) { return 17; }\n')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    compiled, output = tmp_path/'compiled', tmp_path/'prepared'
    compiled.mkdir()
    if input_state in ('source-empty', 'backend-refused'):
        rows = []
        if input_state == 'backend-refused':
            rows = [dict(id='7', function='boot', stage='codegen')]
            logs = compiled/'7/logs'
            logs.mkdir(parents=True)
            (logs/'codegen.gz').write_bytes(gzip.compress(
                b'{"rc":8,"argv":["bpf-codegen"]}\nbody emission failed'))
        (compiled/'compilation.json').write_text(json.dumps(rows))
    elif input_state == 'legacy-empty':
        (compiled/'rows').mkdir()
    if input_state == 'missing':
        with pytest.raises(FileNotFoundError):
            prepare(compiled, native, output, tmp_path/'unused', tmp_path/'unused')
        assert not (output/'entries.json').exists()
        assert not (output/'export/files.json').exists()
    else:
        prepare(compiled, native, output, tmp_path/'unused', tmp_path/'unused')
        assert json.loads((output/'entries.json').read_text()) == []
        assert (output/'image.tsv').read_text() == ''
        assert list(csv.DictReader((output/'preparation.csv').open())) == []
        assert (output/'preparation.csv').read_text().splitlines()[0] == 'id,function,native_sections,status,error'
        assert (output/'export/files.json').is_file()


@pytest.mark.parametrize('fieldnames', [pytest.param(['id', 'status'], id='fieldnames1')])
def test_empty_result_retires_previous_table_chunks(tmp_path, fieldnames):
    from tools.aot.link import read_tiers, write_tiers
    path = tmp_path/'results.csv'
    rows = [dict(id='first', status='x'*600000), dict(id='second', status='y'*600000)]
    write_tiers(path, rows, fieldnames=fieldnames)
    assert list(tmp_path.glob('results-*.csv'))
    write_tiers(path, [], fieldnames=fieldnames)
    # Earlier chunks keep only the header: no rows, and nothing is deleted.
    assert all(chunk.read_text() == 'id,status\n' for chunk in tmp_path.glob('results-*.csv'))
    assert read_tiers(path) == []
    if fieldnames:
        assert path.read_text() == 'id,status\n'


def test_verify_only_census_reruns_only_the_batches_that_lost_their_guest(tmp_path, monkeypatch):
    """A transport failure costs its own batch, not the whole census."""
    from types import SimpleNamespace
    from tools.aot import census_export
    accepted = tmp_path/'accepted'; accepted.mkdir()
    (accepted/'diagnostics.json').write_text(json.dumps([
        dict(object=f'object-{i}.o', function=f'f{i}', program=f'p{i}',
             status='rejected' if i == 2 else 'verified') for i in range(5)]))
    selected, selection = census_export.accepted_selection(accepted, 2)
    assert [row['object'] for row in selected] == ['object-0.o', 'object-3.o']
    assert selection == dict(accepted_entries=4, sample_interval=2, sample_offset=0,
                             selected_entries=2, order='object,function,program')
    partial=tmp_path/'partial';partial.mkdir()
    original=[dict(object=f'object-{i}.o',function=f'f{i}',program=f'p{i}',status=status)
              for i,status in enumerate(('verified','incomplete','rejected','load_infrastructure'))]
    (partial/'diagnostics.json').write_text(json.dumps(original))
    retry,scope=census_export.census_selection(partial,{'incomplete','load_infrastructure'})
    assert [row['object']for row in retry]==['object-1.o','object-3.o']
    assert scope['eligible_entries']==scope['selected_entries']==2
    assert json.loads((partial/'diagnostics.json').read_text())==original
    objects = []
    rows = []
    for unit in range(4):
        path = tmp_path/f'object-{unit}.o'; path.write_bytes(b'object %d' % unit)
        objects.append(path)
        rows.append(f'{path.name}\tentry_{unit}\tfunction_{unit}\tauto\t-')
    plan = tmp_path/'image.tsv'; plan.write_text('\n'.join(rows)+'\n')
    files = tmp_path/'files.json'
    files.write_text(json.dumps({path.name: str(path) for path in objects} | {'image.tsv': str(plan)}))
    guest = tmp_path/'native.bzImage'; guest.write_bytes(b'engine')
    for name in ('driver', 'native', 'objtool', 'config', 'source_config'):
        (tmp_path/name).write_bytes(b'input')
    submitted, attempts, log_levels = [], {}, []
    def export_batch(command, **kwargs):
        batch = Path(command[command.index('--files')+1]).parent
        submitted.append(batch.name)
        if '--verifier-log-level' in command:
            assert '--syscall-loader' in command
        log_levels.append(command[command.index('--verifier-log-level')+1]
                          if '--verifier-log-level' in command else None)
        attempts[batch.name] = attempts.get(batch.name, 0)+1
        destination = Path(command[command.index('--output')+1])
        destination.mkdir(parents=True, exist_ok=True)
        rows = [line.split('\t') for line in (batch/'image.tsv').read_text().splitlines()]
        died = batch.name == 'batch-001' and attempts[batch.name] == 1
        # A lost transport leaves fewer rows than the plan: the guest died
        # before its load wrote a verdict (2026-11-13, batches 008-013). A
        # nonzero return code alone is not a loss; a stopped load still
        # carries its row and its reason.
        (destination/'verifications.json').write_text(json.dumps([
            dict(object=row[0], program=row[1], function=row[2], status='verified',
                 first_error_class='verified', bodies=1, native_sequence=False,
                 first_diagnostic='', diagnostic='')
            for row in (rows[:-1] if died else rows)]))
        return subprocess.CompletedProcess(command, 1 if died else 0)
    class ExportProcess:
        def __init__(self, command, **kwargs):
            self.returncode = export_batch(command, **kwargs).returncode
        def wait(self, **kwargs):
            return self.returncode
        def terminate(self):
            pass
    with monkeypatch.context() as patch:
        patch.setattr(census_export, 'ELF', lambda _, **options: SimpleNamespace(functions=lambda: []))
        patch.setattr(census_export.subprocess, 'Popen', ExportProcess)
        patch.setattr(census_export, 'guest_capacity', lambda *_a, **_k: 2)
        options = dict(files=files, output=tmp_path/'batches', run=tmp_path/'logs',
                       constant_pools=None, batch_size=1, collect_only=False, resume=False,
                       memory_mib=2048, timeout_seconds=1200, jobs=2, verify_only=True, verifier_log_level=15,
                       native=tmp_path/'native', driver=tmp_path/'driver', objtool=tmp_path/'objtool',
                       config=tmp_path/'config', source_config=tmp_path/'source_config',
                       kernel_image=guest)
        census_export.run(SimpleNamespace(**options))
        assert sorted(submitted) == ['batch-000', 'batch-001', 'batch-002', 'batch-003']
        assert log_levels == ['15']*4

        # Stop at the first durable batch checkpoint, before the final join.
        # Its actual rows survive without publishing a completed receipt.
        interrupted = dict(options, output=tmp_path/'interrupted', run=tmp_path/'interrupted-logs')
        write = census_export.write_if_changed
        def stop_after_checkpoint(path, text):
            write(path, text)
            if path == interrupted['output']/'progress.json':
                assert not (path.parent/'receipt.json').exists()
                assert len(list(csv.DictReader((path.parent/'entries.csv').open()))) == 1
                raise KeyboardInterrupt
        with monkeypatch.context() as stopped:
            stopped.setattr(census_export, 'write_if_changed', stop_after_checkpoint)
            with pytest.raises(KeyboardInterrupt):
                census_export.run(SimpleNamespace(**interrupted))
        progress = json.loads((interrupted['output']/'progress.json').read_text())
        assert not progress['complete'] and progress['rows'] == 1
        assert progress['planned_batches'] == 4

        # An interrupted collector must stop queued batches before waiting
        # for its current guest: that wait lets a worker pick the next batch.
        from threading import Event
        for workers in (1, 2):
            second_started, release_second, late_started = Event(), Event(), Event()
            late_ready = Event()
            cancelled = dict(options, output=tmp_path/f'cancelled-{workers}',
                             run=tmp_path/f'cancelled-{workers}-logs')
            class CancellingProcess(ExportProcess):
                def __init__(self, command, **kwargs):
                    super().__init__(command, **kwargs)
                    self.label = Path(command[command.index('--output')+1]).parent.name
                    if self.label == 'batch-001':
                        second_started.set()
                    elif self.label == 'batch-002':
                        late_started.set()
                def wait(self, timeout=None):
                    if self.label == 'batch-001':
                        if timeout is None:
                            assert release_second.wait(5), 'collector did not stop its guest'
                        else:
                            # The collector is waiting outside its child lock.
                            # Let the worker finish and expose a late launch.
                            late_started.wait(2)
                    return self.returncode
                def terminate(self):
                    release_second.set()
            def cancel_after_checkpoint(path, text):
                write(path, text)
                if workers == 2 and path == cancelled['output']/'batch-002/files.json':
                    # This future is running already: cancelling queued work
                    # cannot stop it from reaching subprocess creation.
                    late_ready.set()
                    assert release_second.wait(5), 'collector did not release preparation'
                if path == cancelled['output']/'progress.json':
                    assert second_started.wait(5), 'second batch never started'
                    if workers == 2:
                        assert late_ready.wait(5), 'third batch never began preparation'
                    raise KeyboardInterrupt
            with monkeypatch.context() as stopping:
                stopping.setattr(census_export, 'guest_capacity', lambda *_a, **_k: workers)
                stopping.setattr(census_export.subprocess, 'Popen', CancellingProcess)
                stopping.setattr(census_export, 'write_if_changed', cancel_after_checkpoint)
                with pytest.raises(KeyboardInterrupt):
                    census_export.run(SimpleNamespace(**cancelled))
            assert release_second.is_set()
            assert not late_started.is_set(), 'queued batch started after collector interruption'

        lost = json.loads((options['output']/'transport-failures.json').read_text())
        assert [row['batch'] for row in lost] == ['batch-001']
        submitted.clear()
        # Only the batch whose guest died runs again; the other three are
        # read from their retained verdicts, uncompiled and unreloaded.
        retained = {path: path.stat().st_mtime_ns for path in
                    (options['output']/'batch-000').rglob('*') if path.is_file()}
        census_export.run(SimpleNamespace(**options))
        assert submitted == ['batch-001']
        assert retained == {path: path.stat().st_mtime_ns for path in
                            (options['output']/'batch-000').rglob('*') if path.is_file()}
        assert len(json.loads((options['output']/'accepted.json').read_text())) == 4
        submitted.clear()
        # A verifier edit changes the batch identity, so every batch reruns.
        guest.write_bytes(b'edited engine')
        census_export.run(SimpleNamespace(**options))
        assert sorted(submitted) == ['batch-000', 'batch-001', 'batch-002', 'batch-003']

        # Native-instruction cohorts use this same batching/checkpoint path,
        # including already accepted baseline members. They do not have a
        # separate single-guest exporter whose timeout loses the entire set.
        import runpy
        control = runpy.run_path('verifier/tools/componentizer/effects/controls.py')
        report = tmp_path/'instruction-records'; report.mkdir()
        with (report/'records.csv').open('w') as stream:
            writer = csv.DictWriter(stream, ['function', 'machine_mnemonics'])
            writer.writeheader()
            writer.writerows(dict(function=f'function_{i}', machine_mnemonics='ud2') for i in range(5))
        (tmp_path/'pools.json').write_text('{}')
        (tmp_path/'inputs').mkdir()
        (tmp_path/'inputs/native.bzImage').write_bytes(b'focused engine')
        (tmp_path/'kernel.config').write_bytes(b'config')
        output = tmp_path/'focused'
        commands = []
        def focused_census(command, **kwargs):
            commands.append(command)
            assert command[:3] == [sys.executable, '-m', 'tools.aot.census_export']
            assert command[command.index('--batch-size')+1] == '1'
            assert command[command.index('--load-cpu-seconds')+1] == '7'
            assert command[command.index('--timeout-seconds')+1] == '1200'
            assert command[command.index('--jobs')+1] == '0'
            with monkeypatch.context() as cli:
                cli.setattr(sys, 'argv', command[2:])
                census_export.main()
            return subprocess.CompletedProcess(command, 0)
        import sys
        patch.setattr(subprocess, 'run', focused_census)
        arguments = dict(tree=tmp_path, output=output, report=report,
                         baseline=options['output'], opcode='TRAP', prepared=tmp_path,
                         memory_mib=2048, load_jobs=2, native_family='ud2',
                         baseline_cohort=True, batch_size=1, load_cpu_seconds=7)
        submitted.clear()
        control['assembly_group'](**arguments)
        assert len(commands) == 1
        assert sorted(submitted) == ['batch-000', 'batch-001', 'batch-002', 'batch-003']
        cohort = json.loads((output/'cohort.json').read_text())
        assert cohort['selected_definitions'] == cohort['prepared_entries'] == 4
        assert cohort['load_cpu_seconds'] == 7
        rows = list(csv.DictReader((output/'comparison.csv').open()))
        assert len(rows) == 4 and all(row['before'] == row['after'] == 'verified' for row in rows)
        saved = (output/'verification/entries.csv').read_bytes()
        submitted.clear()
        control['assembly_group'](**arguments, collect_only=True)
        assert len(commands) == 1 and submitted == []
        assert (output/'verification/entries.csv').read_bytes() == saved

        # Retained pre-batching controls still collect their one saved batch
        # without starting a guest or importing an unrelated baseline row.
        legacy = tmp_path/'legacy'
        legacy_rows = legacy/'verification/batch-000/objects/verifications.json'
        legacy_rows.parent.mkdir(parents=True)
        legacy_rows.write_text(json.dumps([dict(
            object=objects[0].name, program='entry_0', function='function_0',
            status='verified', first_error_class='verified', bodies=1,
            native_sequence=False, first_diagnostic='', diagnostic='')]))
        control['assembly_group'](**dict(arguments, output=legacy), collect_only=True)
        assert len(commands) == 1 and submitted == []
        assert len(list(csv.DictReader((legacy/'comparison.csv').open()))) == 1

        # A historical refusal class spans instruction families. A source
        # definition absent from the current manifest stays explicit rather
        # than silently shrinking the baseline cohort or acquiring a verdict.
        baseline_rows=list(csv.DictReader((options['output']/'entries.csv').open()))
        with (options['output']/'entries.csv').open('w') as stream:
            writer=csv.DictWriter(stream,list(baseline_rows[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(baseline_rows)
            writer.writerow(dict(baseline_rows[0],function='retired_function'))
        class_output=tmp_path/'class-focused'
        control['assembly_group'](**dict(arguments,output=class_output,native_family=None),
                                  error_class='verified')
        cohort=json.loads((class_output/'cohort.json').read_text())
        assert cohort['selected_definitions']==5 and cohort['prepared_entries']==4
        assert cohort['unmapped_definitions']==1 and cohort['selection_error_class']=='verified'
        missing=list(csv.DictReader((class_output/'unmapped-definitions.csv').open()))
        assert len(missing)==1 and missing[0]['function']=='retired_function'
        comparison=list(csv.DictReader((class_output/'comparison.csv').open()))
        assert len(comparison)==5 and comparison[-1]['after']=='unmapped'

        retained=options['output']/'batch-retired';retained.mkdir()
        (retained/'image.tsv').write_text(objects[0].name+'\tentry_0\tretired_function\tauto\t-\n')
        (retained/'files.json').write_text(json.dumps({objects[0].name:str(objects[0]),
                                                      'image.tsv':str(retained/'image.tsv')}))
        labels=json.loads((options['output']/'batches.json').read_text())
        (options['output']/'batches.json').write_text(json.dumps(labels+['batch-retired']))
        supplement=tmp_path/'retained-supplement'
        control['assembly_group'](**dict(arguments,output=supplement,native_family=None),
                                  error_class='verified',retained_missing=True)
        cohort=json.loads((supplement/'cohort.json').read_text())
        assert cohort['selected_definitions']==cohort['prepared_entries']==1
        assert cohort['unmapped_definitions']==0 and cohort['retained_missing']
        comparison=list(csv.DictReader((supplement/'comparison.csv').open()))
        assert len(comparison)==1 and comparison[0]['function']=='retired_function'

        joined=tmp_path/'joined-cohort';count=len(commands)
        control['assembly_group'](**dict(arguments,output=joined,native_family=None),
                                  error_class='verified',
                                  collect_censuses=(class_output/'verification',supplement/'verification'))
        assert len(commands)==count
        comparison=list(csv.DictReader((joined/'comparison.csv').open()))
        assert len(comparison)==5 and all(row['after']=='verified' for row in comparison)
        cohort=json.loads((joined/'cohort.json').read_text())
        assert cohort['current_manifest_unmapped_definitions']==1
        assert cohort['observed_definitions']==5 and cohort['unmapped_definitions']==0

    # A successful load can have no diagnostic text. Comparing changed rows
    # still completes, while nonempty diagnostic tails retain their limit.
    import io
    comparison = runpy.run_path('tools/eval/census_compare.py')
    for label, states, diagnostics in (
        ('old', ['rejected', 'verified', 'rejected'], ['old refusal', ' \n ', 'first\n'+'x'*200]),
        ('new', ['verified', 'rejected', 'rejected'], ['', 'new refusal', 'last\n'+'y'*200]),
    ):
        path = tmp_path/label/'batch-000/objects/verifications.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps([
            dict(object=f'object-{index}.o', function=f'function_{index}',
                 status=state, diagnostic=diagnostic)
            for index, (state, diagnostic) in enumerate(zip(states, diagnostics))]))
    output = io.StringIO()
    with monkeypatch.context() as captured:
        captured.setattr(sys, 'stdout', output)
        assert comparison['main'](['census_compare.py', str(tmp_path/'old'), str(tmp_path/'new')]) == 0
    text = output.getvalue()
    assert text.startswith('old verifies 1, new verifies 1\n')
    assert '     2  mechanism: status changed\n' in text
    assert '     1  mechanism: same status, diagnostic changed\n' in text
    assert '--- object-0.o  rejected -> verified\n    old: old refusal\n    new: \n' in text
    assert '--- object-1.o  verified -> rejected\n    old: \n    new: new refusal\n' in text
    assert '    old: '+'x'*160+'\n    new: '+'y'*160+'\n' in text

    # One mechanism can span several operation groups; the JSON total sums
    # them while the CSV and Markdown retain each original group.
    family = runpy.run_path('verifier/tools/componentizer/effects/family_mechanisms.py')
    refusal = 'math between percpu_ptr_ pointer and register with unbounded min value'
    records = []
    for name, opcode, operator, scalar in (
        ('fixture_add', '0f', '+', 'scalar()'),
        ('fixture_sub', '1f', '-', 'scalar()'),
        ('fixture_bound', '0f', '+', 'scalar(smin=0,smax=7)'),
    ):
        records.append(dict(function=name, first_diagnostic=refusal,
            diagnostic=f'R1=percpu_ptr_ R2={scalar}\n1: ({opcode}) r1 {operator}= r2\n'+refusal))
    path = tmp_path/'family/batch-000/objects/verifications.json'
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(records))
    output = io.StringIO()
    with monkeypatch.context() as captured:
        captured.setattr(sys, 'argv', ['family_mechanisms.py', '--census', str(tmp_path/'family'),
                                     '--output', str(tmp_path/'mechanisms')])
        captured.setattr(sys, 'stdout', output)
        family['main']()
    summary = json.loads(output.getvalue())
    assert summary == dict(definitions=3, mechanisms={'unknown word': 2, 'other scalar': 1})
    assert sum(summary['mechanisms'].values()) == summary['definitions']
    assert (tmp_path/'mechanisms.csv').read_text() == (
        'mechanism,operation,pointer_class,definitions,examples\n'
        'unknown word,add,percpu_ptr_,1,fixture_add\n'
        'unknown word,sub,percpu_ptr_,1,fixture_sub\n'
        'other scalar,add,percpu_ptr_,1,fixture_bound\n')
    text = (tmp_path/'mechanisms.md').read_text()
    assert 'Definitions: 3.' in text
    assert '| unknown word | add | percpu_ptr_ | 1 | fixture_add |' in text
    assert '| unknown word | sub | percpu_ptr_ | 1 | fixture_sub |' in text

def qualify_type_names(work):
    """Shift only BTF numbering; names and the packaged object stay equal."""
    work.mkdir()
    plugin = build('btf_type_pass.cpp', plugin=True)
    packager = build('../aot/census_unit.cpp')
    import ctypes
    btf = ctypes.CDLL('libbpf.so.1')
    btf.btf__parse.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    btf.btf__parse.restype = ctypes.c_void_p
    btf.btf__find_by_name_kind.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    btf.btf__free.argtypes = [ctypes.c_void_p]
    btf.btf__new_empty.restype = ctypes.c_void_p
    btf.btf__add_int.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    btf.btf__add_btf.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    btf.btf__raw_data.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    btf.btf__raw_data.restype = ctypes.c_void_p
    source = work/'source.c'
    source.write_text('enum choice { zero, one };\n'
                      'struct sample { union { int value; unsigned alias; }; struct sample *next; '
                      'const int *values; enum choice choices[2]; };\n'
                      'int probe(struct sample *p) { return p->value; }\n')
    ir = work/'source.ll'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-S', '-emit-llvm',
                    source, '-o', ir], check=True)
    named, numbers = [], []
    for label in ('old', 'new'):
        native_c, native = work/(label+'.c'), work/(label+'.o')
        native_c.write_text(source.read_text())
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c', native_c, '-o', native], check=True)
        data = btf.btf__parse(os.fsencode(native), None)
        if label == 'new':
            shifted = btf.btf__new_empty()
            assert btf.btf__add_int(shifted, b'unrelated', 4, 1) > 0
            assert btf.btf__add_btf(shifted, data) > 0
            btf.btf__free(data)
            data = shifted
            size = ctypes.c_uint32()
            raw = btf.btf__raw_data(data, ctypes.byref(size))
            native = work/'shifted.btf'
            native.write_bytes(ctypes.string_at(raw, size.value))
        number = btf.btf__find_by_name_kind(data, b'sample', 4)
        field = btf.btf__find_by_name_kind(data, b'int', 1)
        btf.btf__free(data)
        assert number > 0 and field > 0
        numbers.append(number)
        text = ir.read_text().replace('ptr noundef', 'ptr noundef "ebpfos.btf.pointee"="'+str(number)+'"', 1)
        # Exercise both ID operands of access metadata while preserving its offset.
        text = re.sub(r'(load i32[^\n]+)', r'\1, !ebpfos.btf.access !1000000, !ebpfos.btf.pointee !1000001', text, count=1)
        text += '!1000000 = !{i64 '+str(number)+', i64 7, i64 '+str(field)+'}\n'
        text += '!1000001 = !{i64 '+str(number)+', i64 -3}\n'
        original = work/(label+'.ll')
        original.write_text(text)
        symbolic = work/(label+'.bc')
        subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin),
                        '-passes=ebpfos-btf-type-names,verify', original, '-o', symbolic],
                       check=True, env={**os.environ, 'EBPFOS_TYPE_BTF': str(native)})
        named.append(symbolic.read_bytes())
        baseline, rebound = work/(label+'-baseline.bc'), work/(label+'-rebound.bc')
        subprocess.run([packager, original, 'probe', baseline], check=True)
        subprocess.run([packager, '--type-btf', native, '--refresh-imports', symbolic, 'probe', rebound], check=True)
        subprocess.run(['llvm-diff-18', baseline, rebound], check=True)
        for path in (baseline, rebound):
            subprocess.run(['llc-18', '-mtriple=bpf', '-filetype=obj', path,
                            '-o', path.with_suffix('.o')], check=True)
        assert baseline.with_suffix('.o').read_bytes() == rebound.with_suffix('.o').read_bytes()
    assert numbers[0] != numbers[1]
    assert named[0] == named[1]
    qualify_stage_make(work/'make')



def _stage_compiler_artifacts():
    """Locate the compiler tree the stage-edge checks actually read.

    Those checks use abi.so and native.vmlinux as Make prerequisites
    (make -W), so a host opt binary is not enough. Host CI does not
    provision this tree. A developer machine may have the well-known
    path, or set EBPFOS_COMPILER_TREE to the compiler directory.
    """
    candidates = []
    env = os.environ.get("EBPFOS_COMPILER_TREE")
    if env:
        candidates.append(Path(env))
    candidates.append(Path("/workspaces/store/trees/edit-loop-native/compiler"))
    for compiler in candidates:
        native = compiler.parent / "inputs" / "native.vmlinux"
        if compiler.is_dir() and native.is_file() and (compiler / "abi.so").is_file():
            return compiler, native
    return None, None


def qualify_stage_make(work):
    """Real make/opt edges stop at equal bytes, retain failures, and resume."""
    from tools.aot import lower_unit
    from tools.common import memory_jobs
    assert memory_jobs(24, available_mib=61*1024) == 10
    assert memory_jobs(2, available_mib=61*1024) == 2
    assert memory_jobs(1000, available_mib=20*1024) == 1
    assert memory_jobs(24, available_mib=16*1024) == 0
    assert memory_jobs(24, available_mib=12*1024) == 0
    work.mkdir()
    (work/'kernel.config').write_text('CONFIG_BPF=y\n')
    (work/'inputs').mkdir()
    layout = work/'inputs/percpu-layout.tsv'
    layout.write_text('counter\t0\n')
    # The stage edges name BASE_FACTS (2026-11-20); the fixture supplies the
    # facts a real tree's rules write, so those edges have prerequisites.
    (work/'inputs/native.btf').write_bytes(b'fixture BTF\n')
    (work/'inputs/native-sections.tsv').write_text('body\t.text\n')
    source = work/'src/0_16.bc'
    source.parent.mkdir()
    original = work/'source.ll'
    original.write_text('target triple = "bpf"\n'
                        'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'
                        'define i64 @body(i64 %x) { %y = add i64 %x, 0\n ret i64 %y }\n')
    subprocess.run(['llvm-as-18', original, '-o', source], check=True)
    # Memory-budget make includes $(T)/units/stages.mk. make_rules only
    # writes those paths into the makefile and the stage recipes; it does
    # not read the compiler tree. Use the real tree when present, otherwise
    # the same placeholder paths as main, and gate only the edge make
    # invocations on the artifacts being present.
    compiler, native = _stage_compiler_artifacts()
    have_compiler_tree = compiler is not None
    if not have_compiler_tree:
        compiler = Path("/workspaces/store/trees/edit-loop-native/compiler")
        native = compiler.parent / "inputs" / "native.vmlinux"
    lower_unit.make_rules(work, compiler, native, planned=[
        ('assembly', [], 'verify'), ('kernel-globals', [], 'verify'),
        ('late', ['abi'], 'ebpfos-abi-debug'),
        ('type-names', [], 'verify')])
    # A caller's -j24 and even a forged UNIT_JOBS cannot defeat the stage's
    # memory decision. Count actual simultaneously running make children.
    import sys
    budget_python = work/'budget-python'
    scans = work/'memory-scans'
    budget_python.write_text('#!'+sys.executable+'\nimport os, sys\n'
        'if sys.argv[1:3] == ["-m", "tools.common"]:\n'
        ' with open('+repr(str(scans))+', "a") as stream: stream.write("scan\\n")\n'
        ' print(2)\n'
        'else: os.execv(sys.executable, [sys.executable, *sys.argv[1:]])\n')
    budget_python.chmod(0o755)
    ledger = work/'parallel-ledger'
    worker = work/'budget-worker.py'
    worker.write_text('import fcntl, sys, time\n'
        'for value in (1, -1):\n'
        ' with open(sys.argv[1], "a") as stream:\n'
        '  fcntl.flock(stream, fcntl.LOCK_EX)\n'
        '  stream.write(str(value)+"\\n")\n'
        ' if value == 1: time.sleep(0.1)\n')
    probe = work/'budget.mk'
    probe.write_text('ifeq ($(_UNIT_MEMORY_LEVEL),$(MAKELEVEL))\n'
        'probe: '+ ' '.join('budget-'+str(n) for n in range(8))+'\n'
        'budget-%:\n\t@'+sys.executable+' '+str(worker)+' '+str(ledger)+'\nendif\n')
    subprocess.run(['make', '--no-print-directory', '-f', Path(__file__).resolve().parents[2]/'tools/aot/units.mk', '-f', probe,
        '-o',work/'src/index.json',
        '-j24', 'T='+str(work), 'PYTHON='+str(budget_python), 'JOBS=1000', 'UNIT_JOBS=1000',
        'probe'], check=True, stdout=subprocess.DEVNULL)
    active = peak = 0
    events = ledger.read_text().splitlines()
    for value in events:
        active += int(value);peak = max(peak, active)
    assert len(events) == 16 and active == 0 and peak == 2
    # The dispatch level samples memory once; the recursive level reuses the
    # bound it was handed rather than rescanning every recorded unit peak.
    assert scans.read_text().splitlines() == ['scan']
    # A 32 GiB VM with 27 GiB available uses all 16 CPUs for ordinary
    # units, even with a whole-chain outlier among the recorded histories.
    from tools.common import memory_workers, unit_memory_slot, profiled_run
    pool = work/'recorded-pool'; pool.mkdir()
    for number in range(17):
        unit = pool/str(number); unit.mkdir()
        value = (40*1024 if number == 16 else 256)*1024
        (unit/'memory.json').write_text(json.dumps(dict(peak_rss_kib=value, stages={'old':value})))
    cpus = min(16, os.cpu_count() or 1)
    assert memory_workers(16, root=pool, available_mib=27*1024, job_budget_mib=20*1024) == cpus
    model = json.loads((pool/'memory-plan.json').read_text())
    assert model['median_peak_rss_kib'] == 256*1024 and model['recorded_units'] == 17
    assert memory_workers(1000, root=pool, available_mib=1024*1024,
                          job_budget_mib=1024*1024) == min(1000,os.cpu_count() or 1)
    budget_python.write_text('#!'+sys.executable+'\nimport os, sys\n'
        'if sys.argv[1:3] == ["-m", "tools.common"]:\n'
        ' from tools.common import memory_workers\n'
        ' print(memory_workers(16, root='+repr(str(pool))+', available_mib=27*1024, job_budget_mib=20*1024))\n'
        'else: os.execv(sys.executable, [sys.executable, *sys.argv[1:]])\n')
    ledger.write_text('')
    probe.write_text('ifeq ($(_UNIT_MEMORY_LEVEL),$(MAKELEVEL))\nprobe: '+
        ' '.join('budget-'+str(n) for n in range(16))+'\n'
        'budget-%:\n\t@'+sys.executable+' '+str(worker)+' '+str(ledger)+'\nendif\n')
    subprocess.run(['make','--no-print-directory','-f',Path(__file__).resolve().parents[2]/'tools/aot/units.mk',
        '-f',probe,'-o',work/'src/index.json','-j24','T='+str(work),'PYTHON='+str(budget_python),'JOBS=1000','probe'],
        check=True,stdout=subprocess.DEVNULL)
    active = peak = 0
    for value in ledger.read_text().splitlines():
        active += int(value);peak = max(peak, active)
    assert active == 0 and peak == cpus
    # Actual subprocesses obey heterogeneous previous costs, rather than a
    # single worst-case cost. New units receive the measured median.
    from concurrent.futures import ThreadPoolExecutor
    import threading
    weighted = work/'weighted'; weighted.mkdir()
    (weighted/'memory-plan.json').write_text(json.dumps(dict(budget_mib=512, median_peak_rss_kib=64*1024)))
    weights = {}
    for number in range(10):
        unit = weighted/str(number);unit.mkdir()
        value = 320 if number < 2 else 64
        (unit/'memory.json').write_text(json.dumps(dict(peak_rss_kib=value*1024, stages={'probe':value*1024})))
        weights[number] = value+64
    lock = threading.Lock(); used = running = peak_used = peak_running = 0
    light_wave = threading.Barrier(4)
    def measured(number):
        nonlocal used, running, peak_used, peak_running
        with unit_memory_slot(weighted/str(number), 'probe'):
            with lock:
                used += weights[number];running += 1
                peak_used = max(peak_used,used);peak_running = max(peak_running,running)
                assert used <= 512
            try:
                if number >= 6:
                    light_wave.wait(timeout=5)
                profiled_run([sys.executable,'-c', 'import time; x=bytearray(32*1024*1024); time.sleep(.15)'], check=True)
            finally:
                with lock:
                    used -= weights[number];running -= 1
    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(measured, range(6)))
        list(workers.map(measured, range(6,10)))
    assert peak_used == 512 and peak_running == 4 and used == running == 0, (peak_used,peak_running,used,running)
    assert json.loads((weighted/'0/memory.json').read_text())['stages']['probe'] >= 32*1024
    with unit_memory_slot(weighted/'new', 'short'):
        claims = json.loads((weighted/'memory-active.json').read_text())
        assert next(iter(claims.values()))['mib'] == 128
        profiled_run([sys.executable,'-c','x=bytearray(64*1024*1024)'], check=True)
    assert json.loads((weighted/'new/memory.json').read_text())['peak_rss_kib'] >= 64*1024
    assert json.loads((weighted/'memory-active.json').read_text()) == {}
    # Long-running outliers publish a usable peak before the job can be
    # killed. An abandoned reservation never blocks a following build.
    def long_unit():
        with unit_memory_slot(weighted/'sampled', 'long'):
            profiled_run([sys.executable,'-c','import time; x=bytearray(48*1024*1024); time.sleep(1.2)'], check=True)
    with ThreadPoolExecutor(max_workers=1) as workers:
        future = workers.submit(long_unit)
        deadline = time.monotonic()+5
        while not (weighted/'sampled/memory.json').is_file() and time.monotonic()<deadline:
            time.sleep(.02)
        assert not future.done() and json.loads((weighted/'sampled/memory.json').read_text())['peak_rss_kib'] >= 48*1024
        future.result()
    (weighted/'memory-active.json').write_text(json.dumps(dict(stale=dict(pid=os.getpid(),start='old-process',mib=99999))))
    with unit_memory_slot(weighted/'after-stale', 'unused'):
        assert len(json.loads((weighted/'memory-active.json').read_text())) == 1
    assert json.loads((weighted/'memory-active.json').read_text()) == {}
    # Memory-budget checks above are host-portable. The make/opt edges below
    # need the installed compiler tree and native image; skip them when
    # those artifacts are absent so the host suite stays green.
    if not have_compiler_tree:
        return False
    make = ['make', '--no-print-directory', '-f', work/'units/stages.mk',
            'T='+str(work), 'C='+str(compiler), 'NATIVE='+str(native),
            'CONFIG='+str(work/'kernel.config'), 'LAYOUT='+str(layout),
            'PYTHON='+__import__('sys').executable]
    unit = work/'units/0_16'
    target = unit/'result.json'
    def build(*options):
        subprocess.run([*make, *map(str, options), target], check=True, stdout=subprocess.DEVNULL)
    def stamps():
        return {name: (unit/(name+'.stamp')).stat().st_mtime_ns
                for name in ('assembly', 'kernel-globals', 'late', 'type-names', 'codegen')}
    build()
    before = stamps()
    product = (unit/'program.o').read_bytes(), (unit/'program.o').stat().st_mtime_ns
    build()
    assert stamps() == before
    # A detached diagnostic BTF is not the kernel's actual type graph, but the
    # stages that read EBPFOS_TYPE_BTF name it in BASE_FACTS (2026-11-20), so
    # rewriting its bytes refreshes them; the emitted program and its time
    # survive because the outputs are equal.
    (work/'inputs/native.btf').write_bytes(b'new numbering')
    build()
    assert all(stamps()[name] != value for name, value in before.items())
    before = stamps()
    # A forced build with the same bytes reuses the equal outputs and keeps
    # every stamp's time, which is the contract the fact edges must not break.
    build('-W', native)
    assert stamps() == before
    # The CPU layout is a BASE_FACT, and every stage whose recipe names a
    # Native fact refreshes when it changes; assembly names
    # EBPFASM_FILES_FEATURES, EBPFOS_NATIVE_* and EBPFOS_TYPE_BTF, so it is
    # one of them (no stage here reads only the source).
    layout.write_text('counter\t384\n')
    build()
    after_layout = stamps()
    assert all(after_layout[name] != value for name, value in before.items())
    before = after_layout
    # `abi.so` is a tool of the `late` stage, so forcing it remakes `late`
    # and everything after it; the stages before it keep their times.
    build('-W', compiler/'abi.so')
    after = stamps()
    assert after['late'] != before['late']
    assert (after['assembly'], after['kernel-globals']) == (before['assembly'], before['kernel-globals'])
    assert after['codegen'] != before['codegen']
    assert product == ((unit/'program.o').read_bytes(), (unit/'program.o').stat().st_mtime_ns)
    build()
    assert stamps() == after
    # A changed late output runs only the tail, without replaying the source pass.
    recipe = work/'units/late.recipe.json'
    definition = json.loads(recipe.read_text())
    definition['passes'] = 'instcombine'
    lower_unit.write_if_changed(recipe, json.dumps(definition)+'\n')
    build()
    changed = stamps()
    assert changed['assembly'] == after['assembly']
    assert all(changed[name] != after[name] for name in ('late', 'type-names', 'codegen'))
    # A pass refusal remains an ordinary per-unit outcome, and can recover.
    definition['passes'] = 'no-such-pass'
    lower_unit.write_if_changed(recipe, json.dumps(definition)+'\n')
    build()
    assert json.loads(target.read_text())['stage'] == 'late'
    failed = stamps()
    # A unit failing on its first run has no stale bitcode to fall through.
    (work/'src/0_17.bc').hardlink_to(source)
    fresh = work/'units/0_17'
    subprocess.run([*make, fresh/'result.json'], check=True, stdout=subprocess.DEVNULL)
    assert json.loads((fresh/'result.json').read_text())['stage'] == 'late'
    assert not (fresh/'late.bc').exists() and not (fresh/'program.o').exists()
    build()
    assert stamps() == failed
    definition['passes'] = 'instcombine'
    lower_unit.write_if_changed(recipe, json.dumps(definition)+'\n')
    build()
    assert json.loads(target.read_text())['stage'] == 'compiled'
    assert stamps()['assembly'] == changed['assembly']

    # Other Native facts still make kernel.config a prerequisite of all stages.
    before_config = stamps()
    (work/'kernel.config').write_text('CONFIG_BPF=y\nCONFIG_SMP=y\n')
    build()
    assert all(stamps()[name] != value for name, value in before_config.items())
    return True


def test_stage_make_edges_run_when_the_compiler_tree_is_present(tmp_path):
    """Make/opt edge checks need a compiler tree and native.vmlinux.

    Host CI does not provision those artifacts. Set EBPFOS_COMPILER_TREE
    to the compiler directory (abi.so plus ../inputs/native.vmlinux), or
    use /workspaces/store/trees/edit-loop-native/compiler.
    """
    if _stage_compiler_artifacts()[0] is None:
        pytest.skip(
            "stage-edge checks need a compiler directory with abi.so and "
            "inputs/native.vmlinux (set EBPFOS_COMPILER_TREE)"
        )
    assert qualify_stage_make(tmp_path / "make") is True

def qualify_percpu_layout(work):
    """One real source unit lowers identically with two Native CPU layouts."""
    import ctypes
    work.mkdir()
    library = ctypes.CDLL('libbpf.so.1')
    pointer, integer, text = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p
    signatures = {
        'btf__new_empty': (pointer, []),
        'btf__add_int': (integer, [pointer, text, integer, integer]),
        'btf__add_array': (integer, [pointer, integer, integer, integer]),
        'btf__add_ptr': (integer, [pointer, integer]),
        'btf__add_struct': (integer, [pointer, text, integer]),
        'btf__add_field': (integer, [pointer, text, integer, integer, integer]),
        'btf__add_var': (integer, [pointer, text, integer, integer]),
        'btf__add_datasec': (integer, [pointer, text, integer]),
        'btf__add_datasec_var_info': (integer, [pointer, integer, integer, integer]),
        'btf__add_func_proto': (integer, [pointer, integer]),
        'btf__add_func_param': (integer, [pointer, text, integer]),
        'btf__add_func': (integer, [pointer, text, integer, integer]),
        'btf__raw_data': (pointer, [pointer, ctypes.POINTER(ctypes.c_uint32)]),
        'btf__free': (None, [pointer]),
    }
    for name, (result, arguments) in signatures.items():
        function = getattr(library, name)
        function.restype, function.argtypes = result, arguments
    images = []
    for label, offset in (('before', 0), ('after', 384)):
        data = library.btf__new_empty()
        word = library.btf__add_int(data, b'unsigned long', 8, 0)
        index = library.btf__add_int(data, b'int', 4, 1)
        array = library.btf__add_array(data, index, word, 4)
        void_pointer = library.btf__add_ptr(data, 0)
        record = library.btf__add_struct(data, b'object', 8)
        assert library.btf__add_field(data, b'value', word, 0, 0) == 0
        object_pointer = library.btf__add_ptr(data, record)
        assert library.btf__add_var(data, b'counter', 1, array) > 0
        assert library.btf__add_var(data, b'pointer_slot', 1, object_pointer) > 0
        area = library.btf__add_struct(data, b'__percpu_layout', offset+40)
        assert library.btf__add_field(data, b'pointer_slot', object_pointer, offset*8, 0) == 0
        assert library.btf__add_field(data, b'counter', array, (offset+8)*8, 0) == 0
        root = library.btf__add_var(data, b'__percpu_area', 1, area)
        assert library.btf__add_datasec(data, b'.data..percpu', offset+40) > 0
        assert library.btf__add_datasec_var_info(data, root, 0, offset+40) == 0
        prototype = library.btf__add_func_proto(data, word)
        assert library.btf__add_func_param(data, b'area', void_pointer) == 0
        assert library.btf__add_func(data, b'bpf_ebpfos_kop_percpu_area_read64', 1, prototype) > 0
        prototype = library.btf__add_func_proto(data, word)
        assert library.btf__add_func_param(data, b'area', void_pointer) == 0
        assert library.btf__add_func_param(data, b'desired', word) == 0
        assert library.btf__add_func_param(data, b'expected', word) == 0
        assert library.btf__add_func(data, b'bpf_ebpfos_kop_percpu_area_cmpxchg64', 1, prototype) > 0
        size = ctypes.c_uint32()
        raw = library.btf__raw_data(data, ctypes.byref(size))
        image = work/(label+'.btf')
        image.write_bytes(ctypes.string_at(raw, size.value))
        library.btf__free(data)
        images.append((label, offset, image))
    source, original = work/'source.c', work/'source.ll'
    source.write_text('unsigned long counter[4] __attribute__((section(".data..percpu")));\n'
                      'unsigned long probe(void) { unsigned long value;\n'
                      'asm volatile("movq %%gs:%1, %0" : "=r"(value) : "m"(counter[1]));\n'
                      'return value; }\n'
                      'struct object { unsigned long value; };\n'
                      'struct object *pointer_slot __attribute__((section(".data..percpu")));\n'
                      'void publish(struct object *value) { unsigned long old = 0;\n'
                      'asm volatile("cmpxchgq %2, %%gs:%1" : "+a"(old), "+m"(pointer_slot)\n'
                      '             : "r"((unsigned long)value) : "memory"); }\n')
    subprocess.run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', source, '-o', original], check=True)
    bindings = build('idioms/koperation_bindings.cpp', plugin=True)
    assembly = build('plan/x86_ir_pass.cpp', plugin=True)
    types = build('btf_type_pass.cpp', plugin=True)
    packager = build('../aot/census_unit.cpp')
    from tools import toolchain
    codegen = toolchain.path('bpf-codegen')
    lowered = []
    for label, offset, image in images:
        symbolic = work/(label+'.bc')
        subprocess.run(['opt-18', '-load-pass-plugin='+str(bindings),
                        '-load-pass-plugin='+str(assembly), '-load-pass-plugin='+str(types),
                        '-passes=ebpfos-koperation-bindings,p-x86-lower,'
                        'ebpfos-btf-native-object-arguments,ebpfos-btf-type-names,verify',
                        original, '-o', symbolic], check=True,
                       env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)})
        lowered.append(symbolic.read_bytes())
        text = subprocess.check_output(['llvm-dis-18', symbolic, '-o', '-'], text=True)
        publisher = next(line for line in text.splitlines() if line.startswith('define ') and '@publish(' in line)
        assert 'ebpfos.typed.object' in publisher
        assert 'ebpfos.koperation.percpu-cmpxchg' in text
        transient = work/(label+'-transient.o')
        subprocess.run([codegen, '--type-btf='+str(image), symbolic, '-o', transient], check=True)
        bound = work/(label+'-bound.bc')
        subprocess.run([packager, '--type-btf', image, symbolic, 'probe', bound], check=True)
        resolved = subprocess.check_output(['llvm-dis-18', bound, '-o', '-'], text=True)
        payloads = re.findall(r'"ebpfos.koperation.payload"="([0-9]+)"', resolved)
        assert payloads and {int(value) & 0xffffff for value in payloads} == {offset, offset+16}
        packaged = work/(label+'-bound.o')
        subprocess.run([codegen, bound, '-o', packaged], check=True)
        from tools.aot.elf import ELF
        # Read the emitted descriptor instructions, including the transient
        # source-unit route, so an IR-only binding cannot satisfy this control.
        for obj in (transient, packaged):
            emitted = []
            for section in ELF(obj, machine=247).sections:
                if not section.header[2] & 4:
                    continue
                code = section.data
                for at in range(0, len(code)-15, 8):
                    if (code[at] == 0xb7 and code[at+1] & 0xf0 == 0x30 and
                            code[at+8:at+12] == b'\x85\x40\0\0'):
                        word = int.from_bytes(code[at:at+8], 'little')
                        emitted.append(((word >> 8) & 15) | ((word >> 16) << 4))
            assert emitted and {value & 0xffffff for value in emitted} == {offset, offset+16}
        # Binding is idempotent, including a retained census input.
        rebound = work/(label+'-rebound.o')
        subprocess.run([codegen, '--type-btf='+str(image), bound, '-o', rebound], check=True)
        assert packaged.read_bytes() == rebound.read_bytes()
    assert lowered[0] == lowered[1]


def test_a_batch_that_wrote_every_planned_row_is_complete_despite_its_return_code(tmp_path, monkeypatch):
    """A stopped load is a verdict; a lost row is infrastructure."""
    from types import SimpleNamespace
    from tools.aot import census_export
    objects, rows = [], []
    for unit in range(4):
        path = tmp_path/f'object-{unit}.o'; path.write_bytes(b'object %d' % unit)
        objects.append(path)
        rows.append(f'{path.name}\tentry_{unit}\tfunction_{unit}\tauto\t-')
    plan = tmp_path/'image.tsv'; plan.write_text('\n'.join(rows)+'\n')
    files = tmp_path/'files.json'
    files.write_text(json.dumps({path.name: str(path) for path in objects} | {'image.tsv': str(plan)}))
    for name in ('driver', 'native', 'objtool', 'config', 'source_config'):
        (tmp_path/name).write_bytes(b'input')
    verdicts = {'complete': [], 'lost': []}
    def export_batch(command, **kwargs):
        batch = Path(command[command.index('--files')+1]).parent
        destination = Path(command[command.index('--output')+1])
        destination.mkdir(parents=True, exist_ok=True)
        planned = [line.split('\t') for line in (batch/'image.tsv').read_text().splitlines()]
        written = planned if batch.name == 'batch-000' else planned[:1]
        (destination/'verifications.json').write_text(json.dumps([
            dict(object=row[0], program=row[1], function=row[2],
                 # The guest's own rc-1 case: one load stopped at the CPU
                 # budget still carries its row and its reason.
                 status='budget_exceeded' if (batch.name, index) == ('batch-000', 0) else 'verified',
                 first_error_class='verified', bodies=1, native_sequence=False,
                 first_diagnostic=('load CPU budget exceeded: 60 seconds'
                                   if (batch.name, index) == ('batch-000', 0) else ''),
                 diagnostic='')
            for index, row in enumerate(written)]))
        return 1
    class ExportProcess:
        def __init__(self, command, **kwargs):
            self.returncode = export_batch(command, **kwargs)
        def wait(self, **kwargs):
            return self.returncode
        def terminate(self):
            pass
    with monkeypatch.context() as patch:
        patch.setattr(census_export, 'ELF', lambda _, **options: SimpleNamespace(functions=lambda: []))
        patch.setattr(census_export.subprocess, 'Popen', ExportProcess)
        # An inferred zero capacity no longer blocks collection. The fake
        # exporter still supplies its real partial-result rows below.
        patch.setattr(census_export, 'guest_capacity', lambda *_a, **_k: 0)
        options = dict(files=files, output=tmp_path/'batches', run=tmp_path/'logs',
                       constant_pools=None, batch_size=2, collect_only=False, resume=False,
                       memory_mib=2048, timeout_seconds=1200, jobs=2, verify_only=True,
                       native=tmp_path/'native', driver=tmp_path/'driver', objtool=tmp_path/'objtool',
                       config=tmp_path/'config', source_config=tmp_path/'source_config',
                       kernel_image=tmp_path/'native.bzImage')
        (tmp_path/'native.bzImage').write_bytes(b'engine')
        # batch-001 wrote one of its two planned rows: that is the only
        # failure, although every batch returned 1.
        census_export.run(SimpleNamespace(**options))
        lost = json.loads((options['output']/'transport-failures.json').read_text())
        assert [(row['batch'], row['planned'], row['rows']) for row in lost] == [('batch-001', 2, 1)]
        assert [row['function'] for row in json.loads((options['output']/'accepted.json').read_text())] == ['function_1', 'function_2']
        # The complete batch keeps its stopped load's verdict, and the partial
        # batch's missing row is an infrastructure failure rather than a
        # silent zero.
        entries = list(csv.DictReader((options['output']/'entries.csv').open()))
        assert [row['function'] for row in entries] == ['function_0', 'function_1', 'function_2']
        assert {row['batch'] for row in entries if row['status'] == 'budget_exceeded'} == {'batch-000'}


def test_a_batch_control_reads_the_evidence_a_nonzero_batch_left(tmp_path, monkeypatch):
    """A control that reproduces the loss it measures still reports rows.

    tools/aot/export.py moves a failed batch's capture to
    `failed-load-<stamp>` beside the run folder, so `guest/run` does not
    exist. batch-008's control hit exactly that (2026-11-18) and died on a
    missing loads.csv instead of reporting the 1,876 lost verdicts it set out
    to explain.
    """
    from types import SimpleNamespace
    from tools.aot import batch_control
    batch = tmp_path/'census/batch-008'
    batch.mkdir(parents=True)
    (batch/'command.json').write_text(json.dumps(
        ['image_export', '--memory-mib', '6144', '--run', 'x', '--output', 'y', '--files', 'files.json']))
    (batch/'image.tsv').write_text('a.o\tp1\tf1\tauto\t-\nb.o\tp2\tf2\tauto\t-\n')
    (batch/'files.json').write_text('{}')
    output = tmp_path/'control'
    def landed(command, **kwargs):
        run = Path(command[command.index('--run')+1])
        capture = run/'failed-load-1'/'run'
        (capture/'objects').mkdir(parents=True)
        with gzip.open(capture/'objects/loads.csv.gz', 'wt', newline='') as stream:
            stream.write('function,tier\nf1,verified\n')
        (capture/'kernel.log.gz').write_bytes(gzip.compress(b'no OOM here\n'))
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(batch_control.subprocess, 'run', landed)
    code = batch_control.run(SimpleNamespace(
        census=tmp_path/'census', batch='008', output=output, plan=None, objects=None,
        baseline=None, load_cpu_seconds=60, memory_mib=6144, load_jobs=2, reuse_run=None))
    summary = json.loads((output/'completeness.json').read_text())
    assert (summary['load_rows'], summary['missing'], summary['loader_rc']) == (1, 1, 1)
    assert code == 1  # the missing row is reported, not swallowed
    # A report of retained rows adds no second result-equality refusal.
    reused=SimpleNamespace(census=tmp_path/'census',batch='008',output=tmp_path/'reused',
        plan=None,objects=['outside'],baseline=None,load_cpu_seconds=60,memory_mib=6144,
        load_jobs=2,reuse_run=output/'guest/failed-load-1')
    assert batch_control.run(reused)==0
    observed=json.loads((reused.output/'completeness.json').read_text())
    assert observed['planned']==0 and observed['load_rows']==1 and observed['loader_rc'] is None
    from tools.aot import replay_batch
    (batch/'../entries.csv').write_text('object,batch,first_diagnostic\na.o,batch-008,other\n')
    empty=tmp_path/'empty-replay'
    assert replay_batch.run(SimpleNamespace(census=tmp_path/'census',output=empty,
        diagnostic='absent',batches=None,objects=None))==0
    assert json.loads((empty/'replay.json').read_text())==[]


def test_an_unchanged_write_leaves_no_temporary_behind(tmp_path):
    """write_if_changed must not leak its temporary when the bytes match.

    The temporary is created with delete=False so the rename can see it, and
    the equal-bytes path keeps the old file -- which left one temp per call
    behind. Measured 2026-11-19: 9,861,751 of them under one tree's units/,
    from 52 call sites, most of them per-unit recipe edges.
    """
    from tools.aot.outputs import write_if_changed
    target = tmp_path/'x.json'
    write_if_changed(target, 'same\n')
    assert [p.name for p in tmp_path.iterdir()] == ['x.json']
    for _ in range(3):
        write_if_changed(target, 'same\n')
    assert [p.name for p in tmp_path.iterdir()] == ['x.json']
    assert write_if_changed(target, 'changed\n') is None
    assert [p.name for p in tmp_path.iterdir()] == ['x.json']
    assert target.read_text() == 'changed\n'


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Run the existing real make/memory controls without rebuilding unrelated compiler tools.')
    parser.add_argument('--memory-controls', type=Path, required=True)
    options = parser.parse_args()
    if not qualify_stage_make(options.memory_controls):
        raise SystemExit(
            "stage-edge checks did not run: set EBPFOS_COMPILER_TREE to a "
            "compiler directory that has abi.so and ../inputs/native.vmlinux"
        )


def test_diagnostics_reader_accepts_plain_and_gzipped_records(tmp_path):
    """A census kept gzipped stays readable, and a missing record is loud."""
    from tools.common import census_diagnostics
    rows = [dict(object='object-0.o', function='f0', program='p0', status='verified')]
    (tmp_path/'diagnostics.json').write_text(json.dumps(rows))
    assert census_diagnostics(tmp_path) == rows
    with gzip.open(tmp_path/'diagnostics.json.gz', 'wt') as stream:
        json.dump(rows, stream)
    (tmp_path/'diagnostics.json').unlink()
    assert census_diagnostics(tmp_path) == rows
    (tmp_path/'diagnostics.json.gz').unlink()
    with __import__('pytest').raises(FileNotFoundError):
        census_diagnostics(tmp_path)
    # The same rule serves another retained name, the extraction index.
    from tools.common import retained_json
    json.dump(rows, open(tmp_path/'index.json', 'w'))
    assert retained_json(tmp_path, 'index.json') == rows
    with gzip.open(tmp_path/'index.json.gz', 'wt') as stream:
        json.dump(rows, stream)
    (tmp_path/'index.json').unlink()
    assert retained_json(tmp_path, 'index.json') == rows
