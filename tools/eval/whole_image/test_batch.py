#!/usr/bin/env python3
"""Observed batch hazards: closure propagation, diagnostic attribution, extraction."""
import argparse
import base64
import csv
import gzip
import json
from pathlib import Path
import subprocess
import io
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from report import complete_functions, recover_auxiliary, refresh_failure_diagnostics, cause, owner
from run import verifier_failure, classify, global_root_verified, apply_verdict, decode_results
import run
import report
from subprograms import verdicts, collect_evidence, configure_names, source_name
from retention import RawDirectory, bundle_raw
from report import compiler_cause, dependency_rank, compiled_binding_rank, previous_reports, comparison_inputs, enrich_compiler_failures, gradient_delta, previous_gradients



class Results(unittest.TestCase):










    def test_resumed_logs_merge_new_members_and_preserve_changed_attempts(self):
        from zipfile import ZipFile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'compile'; path.mkdir()
            first, changed, extra = (gzip.compress(value) for value in [b'old attempt', b'rebuilt attempt', b'new pass'])
            (path/'changed.gz').write_bytes(first); (path/'retained.gz').write_bytes(first)
            bundle_raw(path)
            (path/'changed.gz').write_bytes(changed); (path/'new.gz').write_bytes(extra)
            bundle_raw(path)
            with RawDirectory(path) as raw:
                self.assertEqual(raw.read('changed.gz'), changed)
                self.assertEqual(raw.read('retained.gz'), first)
                self.assertEqual(raw.read('new.gz'), extra)
            older, = Path(tmp).glob('compile-previous-*.zip')
            with ZipFile(older) as raw:
                self.assertEqual(raw.read('changed.gz'), first)
            self.assertTrue(path.exists())  # raw files stay beside the archives
        self._history_metadata_order_contract()

    def _history_metadata_order_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            history = root/'wk-history'; history.mkdir()
            identity = dict(input={'linked-ir.bc':'source', 'vmlinux.btf':'types',
                                   'image.bzImage':'kernel'})
            context = comparison_inputs(identity)
            names = ['wk-202601'+str(i).zfill(2)+'T000000Z' for i in range(1, 10)]
            summaries = [dict(raw=str(root/name), diagnostic=False) for name in names]
            summaries[2]['comparison_inputs'] = context
            summaries[5]['diagnostic'] = True
            summaries[6]['benchmark'] = True
            rows = [dict(function='f', compiled=True, admitted=True, closure_complete=False)]
            def packed(value, encoding='utf-16'):
                return gzip.compress(json.dumps(value).encode(encoding), mtime=0)
            def archive(path, members):
                with tarfile.open(path, 'w:gz') as target:
                    for name, payload in members:
                        member = tarfile.TarInfo(name); member.size = len(payload)
                        target.addfile(member, io.BytesIO(payload))
            for index, name in enumerate(names):
                source_identity = identity if index != 4 else dict(input=dict(context, **{'image.bzImage':'other'}))
                members = [('identity.json.gz', packed(source_identity)),
                           ('summary.json.gz', packed(summaries[index])),
                           ('per-function.jsonl.gz', gzip.compress((json.dumps(rows[0])+'\n').encode(), mtime=0))]
                if index == 0:
                    members[0], members[1] = members[1], members[0]
                elif index == 2:
                    # A summary carrying its own context needs no identity decode.
                    members[0] = ('identity.json.gz', b'unneeded malformed gzip')
                elif index == 3:
                    members = [member for member in members if member[0] != 'identity.json.gz']
                elif index == 7:
                    members = [members[0]]  # Abandoned setup, no summary.
                archive(history/(name+'.tar.gz'), members)
            before = names[-1]
            selected = previous_reports(root, before, context)
            self.assertEqual([Path(r['raw']).name for r in selected], names[:3])
            self.assertTrue(all(r['comparison_inputs'] == context for r in selected))
            self.assertEqual([Path(r['raw']).name for r in previous_reports(root, before)], names[:5])
            # Current saved summary still supersedes the archive of that run.
            live = root/names[0]; live.mkdir()
            (live/'summary.json.gz').write_bytes(packed(dict(summaries[0], source='live'), 'utf-8'))
            (live/'identity.json.gz').write_bytes(packed(identity, 'utf-8'))
            self.assertEqual(previous_reports(root, before, context)[0]['source'], 'live')
            (live/'identity.json.gz').write_bytes(packed(dict(input=dict(context, **{'image.bzImage':'other'})), 'utf-8'))
            self.assertEqual([Path(r['raw']).name for r in previous_reports(root, before, context)], names[1:3])
            # The same streaming lookup also supports externally bundled history.
            outer = root/'nested'; outer.mkdir()
            archive(outer/'wk-history.tar.gz', [('wk-history/'+names[1]+'.tar.gz',
                (history/(names[1]+'.tar.gz')).read_bytes())])
            self.assertEqual(previous_reports(outer, before, context)[0]['comparison_inputs'], context)
            self.assertEqual(previous_gradients(outer/names[1], {'f'}),
                             dict(compiled={'f'}, admitted={'f'}, closure_complete=set()))
            # The two derived contexts can be independently absent. Recover
            # the missing field without replacing the summary's own field.
            typed = dict(input=dict(context, source_btf='source-types'))
            canonical = report.canonical_source_inputs(typed)
            for storage in ('archive', 'live'):
                for has_source, has_image in ((True, False), (False, True), (False, False), (True, True)):
                    case = root/(storage+str(has_source)+str(has_image)); case.mkdir()
                    data = dict(raw=str(case/names[0]), diagnostic=False)
                    explicit = dict(context, **{'image.bzImage':'summary-image'})
                    if has_source:
                        data['canonical_source_inputs'] = canonical
                    if has_image:
                        data['comparison_inputs'] = explicit
                    required_identity = dict(input=canonical) if has_image else typed
                    identity_bytes = (b'unused invalid identity' if has_source and has_image
                                      else packed(required_identity, 'utf-8'))
                    if storage == 'archive':
                        (case/'wk-history').mkdir()
                        archive(case/'wk-history'/(names[0]+'.tar.gz'), [
                            ('summary.json.gz', packed(data, 'utf-8')),
                            ('identity.json.gz', identity_bytes)])
                    else:
                        (case/names[0]).mkdir()
                        (case/names[0]/'summary.json.gz').write_bytes(packed(data, 'utf-8'))
                        (case/names[0]/'identity.json.gz').write_bytes(identity_bytes)
                    selected = report.previous_source_report(case, before, canonical)
                    self.assertEqual(selected['canonical_source_inputs'], canonical)
                    self.assertEqual(selected['comparison_inputs'], explicit if has_image else context)
            unknown = root/'unknown'; (unknown/names[0]).mkdir(parents=True)
            (unknown/names[0]/'summary.json.gz').write_bytes(packed(dict(
                raw=str(unknown/names[0]), diagnostic=False, canonical_source_inputs=canonical), 'utf-8'))
            self.assertIsNone(report.previous_source_report(unknown, before, canonical))
            # A nonmatching newer source needs no image metadata. Its unused
            # identity must not prevent selecting an older matching report.
            for storage in ('archive', 'live'):
                for source_kind in ('different', 'absent', 'unknown'):
                    case = root/(storage+'-skip-'+source_kind); case.mkdir()
                    older = dict(raw=str(case/names[0]), diagnostic=False,
                                 canonical_source_inputs=canonical, comparison_inputs=context)
                    newer = dict(raw=str(case/names[1]), diagnostic=False)
                    other = dict(canonical, source_btf='other-source-types')
                    if source_kind != 'absent':
                        newer['canonical_source_inputs'] = other if source_kind == 'different' else None
                    identity_bytes = (packed(dict(input=other), 'utf-8') if source_kind == 'absent'
                                      else b'unused invalid identity')
                    for name, data, identity_bytes in [(names[0], older, b'unused invalid identity'),
                                                       (names[1], newer, identity_bytes)]:
                        if storage == 'archive':
                            (case/'wk-history').mkdir(exist_ok=True)
                            archive(case/'wk-history'/(name+'.tar.gz'), [
                                ('summary.json.gz', packed(data, 'utf-8')),
                                ('identity.json.gz', identity_bytes)])
                        else:
                            (case/name).mkdir()
                            (case/name/'summary.json.gz').write_bytes(packed(data, 'utf-8'))
                            (case/name/'identity.json.gz').write_bytes(identity_bytes)
                    self.assertEqual(report.previous_source_report(case, before, canonical), older)

    def test_host_resource_stop_is_retained_and_retried_instead_of_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for index, status in [(1, 124), (2, -9)]:
                logs = folder/'link'/str(index); logs.mkdir(parents=True)
                data = gzip.compress((json.dumps(dict(rc=status))+'\ncompiler still working\n').encode())
                (logs/'compiled-dependencies.gz').write_bytes(data)
                row = dict(id=index, verification='pending')
                self.assertFalse(run.recover_preparation(folder, row))
                self.assertEqual(row['verification'], 'pending')
                self.assertFalse(logs.exists())
                retained = list((folder/'preparation-retries').glob('*/'+str(index)+'/compiled-dependencies.gz'))
                self.assertEqual(len(retained), 1)
                self.assertEqual(retained[0].read_bytes(), data)
























































def extraction(tool):
    with tempfile.TemporaryDirectory(prefix='wk-extract-') as tmp:
        tmp = Path(tmp)
        source = tmp/'source.c'
        source.write_text('''struct item { long value; }; long shared = 11;
__attribute__((noinline)) long leaf(struct item *p, long n) { return p->value + n + shared; }
extern long alias(struct item *, long) __attribute__((alias("leaf")));
long caller(struct item *p) { return alias(p, 7); }
long unrelated(long x) { return x * 2; }
long read_shared(void) { return shared; }
void write_shared(long n) { shared = n; }
''')
        subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',source,'-o',tmp/'source.bc'],check=True)
        subprocess.run([tool,'--input',tmp/'source.bc','--out',tmp/'units'],check=True,stdout=subprocess.DEVNULL)
        table = (tmp/'units/functions-0.tsv').read_text()
        assert 'caller\tleaf\t' in table, table
        for unit in (tmp/'units').glob('*.bc'):
            symbols = subprocess.check_output(['llvm-nm-18',unit],text=True)
            assert sum(' T ' in line for line in symbols.splitlines()) == 1, symbols
            assert unit.stat().st_size < 100000, unit.stat().st_size
        text = subprocess.check_output(['llvm-dis-18',tmp/'units/0.bc','-o','-'],text=True)
        assert 'i64 11' in text and 'noinline' in text
        assert '!DISubroutineType' in text and 'DW_TAG_pointer_type' in text
        # Standalone diagnostics retain original initialized data; actual
        # multi-function loads use the existing linker on one shared source.
        subprocess.run(['opt-18','-passes=verify',tmp/'units/0.bc','-disable-output'],check=True)
        extracted = []
        for start in (0, 2):
            for shard in (0, 1):
                data = subprocess.check_output([tool,'--input',tmp/'source.bc','--out',tmp/f'range-{start}-{shard}',
                    '--start',str(start),'--count','2','--shard',str(shard),'--shards','2'],text=True)
                extracted.extend(map(int,data.split()))
        # Also cover the final short range.
        for shard in (0,1):
            data = subprocess.check_output([tool,'--input',tmp/'source.bc','--out',tmp/f'range-4-{shard}',
                '--start','4','--count','2','--shard',str(shard),'--shards','2'],text=True)
            extracted.extend(map(int,data.split()))
        assert sorted(extracted) == [0,1,2,3,4], extracted
        # Production readers split the same inventory concurrently; selecting
        # a different shard must not alter a unit's metadata or bitcode bytes.
        from concurrent.futures import ThreadPoolExecutor
        for flags in ([], ['--native-pointer-results'], ['--direct-call-closure']):
            suffix = str(len(flags)) + ('closure' if '--direct-call-closure' in flags else '')
            serial = tmp/('serial-'+suffix)
            subprocess.run([tool, '--input', tmp/'source.bc', '--out', serial, *flags],
                           check=True, stdout=subprocess.PIPE)
            parallel = tmp/('parallel-'+suffix)
            def shard(index):
                subprocess.run([tool, '--input', tmp/'source.bc', '--out', parallel,
                    '--shard', str(index), '--shards', '4', *flags], check=True,
                    stdout=subprocess.PIPE)
            with ThreadPoolExecutor(max_workers=4) as readers:
                list(readers.map(shard, range(4)))
            assert {p.name:p.read_bytes() for p in serial.glob('*.bc')} == {
                p.name:p.read_bytes() for p in parallel.glob('*.bc')}
            tables = [row for path in parallel.glob('functions-*.tsv')
                      for row in csv.DictReader(path.open(), delimiter='\t')]
            assert sorted(tables, key=lambda row:int(row['id'])) == list(
                csv.DictReader((serial/'functions-0.tsv').open(), delimiter='\t'))
        for index, opcode in [(3,'load i64'),(4,'store i64')]:
            subprocess.run(['opt-18','-passes=default<O2>',tmp/'units'/f'{index}.bc','-o',tmp/f'optimized-{index}.bc'],check=True)
            text = subprocess.check_output(['llvm-dis-18',tmp/f'optimized-{index}.bc','-o','-'],text=True)
            assert opcode in text and '@shared' in text, text


def guest_controls(build, out):
    """Real admission/rejection controls; no program execution claim."""
    build = build.resolve(); out = out.resolve(); out.mkdir(parents=True, exist_ok=True)
    work = build/'controls'; work.mkdir(exist_ok=True)
    source = work/'controls.c'
    source.write_text('''struct wk_item { long value; };
__attribute__((noinline)) long wk_good(struct wk_item *p, long n) { return p ? p->value + n : 0; }
__attribute__((noinline)) long wk_bad(long address) { *(volatile long *)address = 1; return 0; }
extern long wk_missing_source(long);
__attribute__((noinline)) long wk_open(long n) { return wk_missing_source(n) + 1; }
__attribute__((noinline)) void wk_empty(void) { }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',source,'-o',work/'source.bc'],check=True)
    subprocess.run([build/'units','--input',work/'source.bc','--out',work/'units'],check=True,stdout=subprocess.DEVNULL)
    rows = {}
    for index, name in enumerate(['wk_good','wk_bad','wk_open','wk_empty']):
        folder = work/str(index); folder.mkdir(exist_ok=True)
        stage, text, obj = run.lower(build,work/'units'/f'{index}.bc',folder,out/'compile'/str(index))
        assert obj, (name,stage,text)
        run.packed(out/'objects'/f'{index}.o.gz',obj.read_bytes())
        run.packed(out/'units'/f'{index}.bc.gz',
                   run.final_lowered_unit(folder, run.stages(build, None, None)).read_bytes())
        rows[index] = dict(id=index,function=name,compiled=True,admitted=False,
                           verification='pending')
    inventory = list(csv.DictReader((work/'units/functions-0.tsv').open(),delimiter='\t'))
    indices = run.assemble_all(build,out,work/'source.bc',inventory,rows,4)
    assert sorted(indices) == [0,1,2,3], rows
    # Stock load succeeds for a static root using caller facts, with another
    # global subprogram admitted independently. Aggregate global counts cannot
    # establish independent admission of this named root.
    hidden = work/'hidden'; hidden.mkdir(exist_ok=True)
    (hidden/'source.c').write_text('''__attribute__((noinline)) long wk_control_global(long n) { return n + 1; }
__attribute__((noinline)) static long wk_hidden(long n) { return wk_control_global(n); }
long wk_hidden_anchor(long n) { return wk_hidden(n); }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',hidden/'source.c','-o',hidden/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',hidden/'source.bc','--entry','wk_hidden',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',hidden/'driver.bc'],check=True)
    subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',hidden/'driver.bc','-o',hidden/'test.o'],check=True)
    run.packed(out/'load-objects/4.o.gz',(hidden/'test.o').read_bytes())
    pair = work/'pair'; pair.mkdir(exist_ok=True)
    (pair/'source.c').write_text('''__attribute__((noinline)) long wk_failing_callee(long n) { *(volatile long *)n = n; return n; }
__attribute__((noinline)) long wk_passing_caller(long n) { return wk_failing_callee(n) + 1; }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',pair/'source.c','-o',pair/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',pair/'source.bc','--entry','wk_passing_caller',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',pair/'driver.bc'],check=True)
    stage, text, obj = run.lower(build,pair/'driver.bc',pair,out/'compile/5')
    assert obj, (stage,text)
    run.packed(out/'load-objects/5.o.gz',obj.read_bytes())
    # LTO gives distinct IR names to identical C static function names. Keep
    # duplicate debug names while constructing this observed naming hazard.
    text = subprocess.check_output(['llvm-dis-18',pair/'source.bc','-o','-'],text=True)
    text = text.replace('@wk_failing_callee','@"wk_duplicate.1"').replace('@wk_passing_caller','@wk_duplicate')
    text = text.replace('name: "wk_failing_callee"','name: "wk_duplicate"').replace('name: "wk_passing_caller"','name: "wk_duplicate"')
    duplicate=work/'duplicate';duplicate.mkdir(exist_ok=True)
    (duplicate/'source.ll').write_text(text)
    subprocess.run(['llvm-as-18',duplicate/'source.ll','-o',duplicate/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',duplicate/'source.bc','--entry','wk_duplicate',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',duplicate/'driver.bc'],check=True)
    stage,text,obj=run.lower(build,duplicate/'driver.bc',duplicate,out/'compile/6')
    assert obj,(stage,text)
    run.packed(out/'load-objects/6.o.gz',obj.read_bytes())
    # A libc-named body must remain a real subprogram. The old zero scalar
    # input let SelectionDAG fold memcmp(..., 0) to an empty two-insn entry.
    builtin=work/'builtin';builtin.mkdir(exist_ok=True)
    (builtin/'source.c').write_text('''__attribute__((noinline)) int memcmp(const unsigned char *a, const unsigned char *b, unsigned long n) {
    return n && a && b ? *a - *b : 0;
}
''')
    subprocess.run(['clang-18','-g','-O1','-fno-builtin','-emit-llvm','-c',builtin/'source.c','-o',builtin/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',builtin/'source.bc','--entry','memcmp',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',builtin/'driver.bc'],check=True)
    text=subprocess.check_output(['llvm-dis-18',builtin/'driver.bc','-o','-'],text=True)
    assert 'load volatile i64' in text and 'nobuiltin' in text, text
    subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',builtin/'driver.bc','-o',builtin/'test.o'],check=True)
    run.packed(out/'load-objects/7.o.gz',(builtin/'test.o').read_bytes())
    # Compiled native init sections are real bodies/data, not absent externs.
    # libbpf needs their ordinary BPF section placement to resolve calls/maps.
    sections=work/'sections';sections.mkdir(exist_ok=True)
    (sections/'source.c').write_text('''__attribute__((section(".init.data"))) long wk_init_state = 7;
__attribute__((noinline,section(".meminit.text"))) long wk_init_callee(long n) { return wk_init_state + n; }
__attribute__((noinline,cold,section(".init.text"))) long wk_init_root(long n) { return wk_init_callee(n) + 1; }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',sections/'source.c','-o',sections/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',sections/'source.bc','--entry','wk_init_root',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',sections/'driver.bc'],check=True)
    text=subprocess.check_output(['llvm-dis-18',sections/'driver.bc','-o','-'],text=True)
    assert 'section ".init.' not in text and 'section ".meminit.' not in text,text
    stage,text,obj=run.lower(build,sections/'driver.bc',sections,out/'compile/8')
    assert obj,(stage,text)
    run.packed(out/'load-objects/8.o.gz',obj.read_bytes())
    measured = run.guest(build,out,[0,1,2,3,4,5,6,7,8],999,4)
    assert measured[8]['rc'] == 0,measured[8]
    assert global_root_verified(measured[8]['verifier_log'],'wk_init_root'),measured[8]
    assert global_root_verified(measured[8]['verifier_log'],'wk_init_callee'),measured[8]
    assert measured[7]['load_instructions'] > 2, measured[7]
    assert global_root_verified(measured[7]['verifier_log'],'memcmp'), measured[7]
    collision=dict(id=7,function='wk_duplicate',compiled=True)
    apply_verdict(collision,{k:v for k,v in measured[6].items() if not k.endswith('_log')},measured[6]['verifier_log'],measured[6]['libbpf_log'])
    assert collision['admitted'] and collision['failed_subprogram']=='wk_duplicate.1',collision
    assert all(c['raw_function'].startswith('__wk_btf_') for c in collision['subprogram_verdicts']),collision
    run.packed(out/'duplicate-verdicts.json.gz',json.dumps(collision).encode())
    assert measured[0]['rc'] == 0 and measured[0]['global_functions'] > 1, measured[0]
    assert measured[1]['rc'] != 0 and ('invalid' in measured[1]['verifier_log'] or
                                     'cannot write' in measured[1]['verifier_log']), measured[1]
    assert measured[2]['rc'] != 0 and 'wk_missing_source' in measured[2]['libbpf_log'], measured[2]
    assert measured[3]['rc'] == 0 and measured[3]['global_functions'] > 1, measured[3]
    assert global_root_verified(measured[0]['verifier_log'],'wk_good'), measured[0]
    assert global_root_verified(measured[3]['verifier_log'],'wk_empty'), measured[3]
    assert measured[4]['rc'] == 0 and measured[4]['global_functions'] > 1, measured[4]
    verdict = dict(function='wk_hidden')
    apply_verdict(verdict, {k:v for k,v in measured[4].items() if not k.endswith('_log')},
        measured[4]['verifier_log'],measured[4]['libbpf_log'])
    assert not verdict['admitted'] and verdict['verification'] == 'not_global', verdict
    caller = dict(id=5,function='wk_passing_caller',compiled=True)
    apply_verdict(caller,{k:v for k,v in measured[5].items() if not k.endswith('_log')},
                  measured[5]['verifier_log'],measured[5]['libbpf_log'])
    assert measured[5]['rc'] != 0 and caller['admitted'], (caller,measured[5])
    assert caller['failed_subprogram'] == 'wk_failing_callee', caller
    callee = dict(id=6,function='wk_failing_callee',compiled=True,admitted=False)
    evidence = collect_evidence([caller,callee])
    assert not callee['admitted'] and callee['own_body_verdict'] == 'rejected', callee
    assert callee['verifier_class'] == 'pointer_provenance', callee
    graph = dict(wk_passing_caller=dict(callees='wk_failing_callee',indirect=0),
                 wk_failing_callee=dict(callees='',indirect=0))
    assert not complete_functions([caller,callee],graph)
    run.packed(out/'pair-verdicts.json.gz',json.dumps(dict(caller=caller,callee=callee,evidence=evidence)).encode())
    run.packed(out/'controls.json.gz',json.dumps(measured).encode())
    print('Canonical KVM controls: global admission, forbidden scalar-address write rejection, unresolved callee rejection, pure void retained, static root withheld, caller admitted despite failing real global callee, libc-named body retained with unknown scalar input, original init sections placed for libbpf; closure withheld.')
