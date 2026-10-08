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
from report import complete_functions, recover_auxiliary, refresh_failure_diagnostics, cause, owner
from run import verifier_failure, classify, global_root_verified, apply_verdict, decode_results
import run


class Results(unittest.TestCase):
    def test_poweroff_console_interleaving_is_transport_only(self):
        data = gzip.compress(b'actual recorded loader output')
        encoded = base64.b64encode(data).decode()
        text = 'WK_RESULTS_BEGIN\n'+encoded[:19]+'reboot: Power off not available: System halted instead'+encoded[19:]+'\nWK_RESULTS_END\nWK_COMPLETE\n'
        self.assertEqual(decode_results(text),data)

    def test_compiler_families_do_not_split_on_function_names(self):
        row = dict(compiled=False, compiler_stage='codegen',
            compiler_message="error: couldn't allocate output register for constraint '{@cce}' at line 2149787862")
        self.assertEqual(cause(row),'codegen: unsupported assembly register constraint {@cce}')
        self.assertEqual(owner(cause(row),['loop']),'P')
        row['compiler_message'] = 'error: in function verbose void (ptr, ptr, ...): variadic functions are not supported'
        self.assertEqual(cause(row),'codegen: unsupported variadic function ABI')
        self.assertEqual(owner("pointer_provenance: # invalid mem access '<symbol>'",[]),'V')
        self.assertEqual(owner("btf_prototype: arg## reference type('<symbol>') size cannot be determined",[]),'V')

    def test_auxiliary_callee_is_in_the_conjunction(self):
        graph = {'source':dict(id='0', function='source',callees='generated',indirect='0'),
                 'generated':dict(id='1',function='generated',callees='',indirect='0')}
        original = [dict(function='source',admitted=True)]
        self.assertEqual(complete_functions(original,graph),set())
        with tempfile.TemporaryDirectory(prefix='wk-aux-') as tmp:
            tmp = Path(tmp); (tmp/'rows').mkdir(); (tmp/'kvm').mkdir()
            with gzip.open(tmp/'rows/1.json.gz','wt') as stream:
                json.dump(dict(id=1,function='generated',compiled=True,admitted=False),stream)
            with tarfile.open(tmp/'kvm/0.tar.gz','w:gz') as archive:
                data = json.dumps(dict(rc=0,global_functions=2,stage='load')).encode()
                entry = tarfile.TarInfo('./1.json'); entry.size=len(data)
                archive.addfile(entry,io.BytesIO(data))
                data = b"Func#1 ('generated') is safe for any args that match its prototype\n"
                entry = tarfile.TarInfo('./1.verifier'); entry.size=len(data)
                archive.addfile(entry,io.BytesIO(data))
                data = b"libbpf: bad relo against undefined symbol 'callee'\nlibbpf: failed to load object\n"
                entry = tarfile.TarInfo('./0.libbpf'); entry.size=len(data)
                archive.addfile(entry,io.BytesIO(data))
            aux = recover_auxiliary(tmp,original,list(graph.values()))
            self.assertEqual(complete_functions(original+aux,graph)&{'source'},{'source'})
            failed = [dict(id=0,function='source',rc=-2,admitted=False,verifier_message='failed to load object')]
            refresh_failure_diagnostics(tmp,failed)
            self.assertEqual(failed[0]['verifier_class'],'unresolved_symbol')
            self.assertIn("undefined symbol 'callee'",failed[0]['verifier_message'])

    def test_cycles_external_edges_and_indirect(self):
        graph = {n: dict(callees=c, indirect=i) for n,c,i in [
            ('leaf','',0), ('a','b,leaf',0), ('b','a',0), ('missing','outside',0),
            ('unknown','leaf',1), ('upstream','unknown',0), ('caller','rejected',0), ('rejected','',0)]}
        rows = [dict(function=n, admitted=n!='rejected') for n in graph]
        self.assertEqual(complete_functions(rows, graph), {'leaf','a','b'})
        rows = [r for r in rows if r['function']!='leaf']
        self.assertEqual(complete_functions(rows, graph), set())

    def test_first_failure_precedes_statistics(self):
        raw = "Validating f() func#1...\n8: (79) r2 = *(u64 *)(r1 +0)\nR2 invalid mem access 'scalar'\nprocessed 10 insns (limit 1000000)\n"
        failure, instruction = verifier_failure(raw)
        self.assertEqual(instruction, 8)
        self.assertEqual(classify(failure), 'pointer_provenance')
        self.assertEqual(verifier_failure('R1 type=scalar expected=fp\n')[0], 'R1 type=scalar expected=fp')
        raw = "libbpf: elf: skipping unrecognized section\nlibbpf: bad relo against undefined symbol 'callee'\nlibbpf: failed to load object\n"
        failure, _ = verifier_failure(raw)
        self.assertIn("undefined symbol 'callee'", failure)
        self.assertEqual(classify(failure),'unresolved_symbol')
        self.assertEqual(classify("libbpf: failed to find BTF for extern 'trace_func': -2"),'unresolved_symbol')
        self.assertEqual(classify('unknown opcode 8d'),'unresolved_indirect_call')

    def test_named_global_root_is_required(self):
        raw = "Func#1 ('other') is safe for any args that match its prototype\n"
        row = dict(function='source')
        apply_verdict(row,dict(rc=0,global_functions=2),raw,'')
        self.assertFalse(row['admitted'])
        self.assertEqual(row['verification'],'not_global')
        raw = "Func#2 ('source') is safe for any args that match its prototype\n"
        apply_verdict(row,dict(rc=0,global_functions=2),raw,'')
        self.assertTrue(row['admitted'])

    def test_optional_btf_diagnostic_does_not_hide_terminal_failure(self):
        # Recorded rcu_segcblist_advance failure, WK run 20261007T223250Z,
        # kvm/2.tar.gz, 5955.verifier. Both earlier diagnostics were nonfatal.
        raw = """arg#0 reference type('UNKNOWN ') size cannot be determined: -22
0: (18) r1 = 0xffff888005ebc350
3: (85) call pc+2
arg#0 type tag is not supported in static functions
6: (71) r3 = *(u8 *)(r1 +112)
7: (79) r3 = *(u64 *)(r1 +8)
8: (79) r3 = *(u64 *)(r3 +0)
R3 invalid mem access 'scalar'
processed 6 insns (limit 1000000)
"""
        failure, pc = verifier_failure(raw)
        self.assertEqual(failure, "R3 invalid mem access 'scalar'")
        self.assertEqual(pc, 8)
        self.assertEqual(classify(failure), 'pointer_provenance')
        # Recorded get_work_pool failure, same run, recovered-7.tar.gz.
        raw = """arg#0 reference type('UNKNOWN ') size cannot be determined: -22
0: (18) r1 = 0xffff88800255c550
2: (85) call pc+1
Global function get_work_pool() return value not void or scalar. Only those are supported.
Caller passes invalid args into func#1 ('get_work_pool')
processed 2 insns (limit 1000000)
"""
        failure, pc = verifier_failure(raw)
        self.assertIn('return value not void or scalar', failure)
        self.assertEqual(pc, 2)
        self.assertEqual(classify(failure), 'return_abi')
        self.assertEqual(verifier_failure("arg#0 reference type('UNKNOWN ') size cannot be determined: -22\n")[1], None)

    def test_quoted_pointer_type_does_not_assign_symbol_owner(self):
        for category, message in [
            ('btf_prototype', "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"),
            ('pointer_provenance', "R1 invalid mem access 'mem_or_null'"),
            ('return_abi', 'Global function get_work_pool() return value not void or scalar. Only those are supported.'),
        ]:
            row = dict(compiled=True, verification='verifier_failure',
                       verifier_class=category, verifier_message=message)
            self.assertEqual(owner(cause(row), []), 'V')

    def test_prohibited_pointer_operation_is_the_terminal_failure(self):
        # Recorded is_free_buddy_page, WK 20261007T223250Z, 12445.verifier.
        raw = """arg#0 reference type('UNKNOWN ') size cannot be determined: -22
0: (18) r1 = 0xffff888000363550
2: (85) call pc+1
4: (b4) w0 = 1
5: (b7) r2 = 0
6: (bf) r3 = r1
7: (77) r3 >>= 6
R3 pointer arithmetic with >>= operator prohibited
processed 6 insns (limit 1000000)
"""
        failure, pc = verifier_failure(raw)
        self.assertEqual(failure, 'R3 pointer arithmetic with >>= operator prohibited')
        self.assertEqual(pc, 7)
        self.assertEqual(classify(failure), 'pointer_provenance')
        self.assertEqual(owner("unresolved_symbol: failed to find BTF for extern '<symbol>'", []), 'SC')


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
__attribute__((noinline)) long wk_bad(struct wk_item *p) { return p ? p[1].value : 0; }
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
        run.packed(out/'units'/f'{index}.bc.gz',(folder/'types.bc').read_bytes())
        rows[index] = dict(id=index,function=name,compiled=True,admitted=False)
    inventory = list(csv.DictReader((work/'units/functions-0.tsv').open(),delimiter='\t'))
    indices = run.assemble_all(build,out,work/'source.bc',inventory,rows,4)
    assert sorted(indices) == [0,1,2,3], rows
    # Stock load succeeds for a hidden root using caller facts, with another
    # global subprogram admitted independently. Aggregate global counts cannot
    # establish independent admission of this named root.
    hidden = work/'hidden'; hidden.mkdir(exist_ok=True)
    (hidden/'source.c').write_text('''__attribute__((noinline)) long wk_control_global(long n) { return n + 1; }
__attribute__((noinline,visibility("hidden"))) long wk_hidden(long n) { return wk_control_global(n); }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',hidden/'source.c','-o',hidden/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',hidden/'source.bc','--entry','wk_hidden',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',hidden/'driver.bc'],check=True)
    subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',hidden/'driver.bc','-o',hidden/'test.o'],check=True)
    run.packed(out/'load-objects/4.o.gz',(hidden/'test.o').read_bytes())
    measured = run.guest(build,out,[0,1,2,3,4],999,4)
    assert measured[0]['rc'] == 0 and measured[0]['global_functions'] > 1, measured[0]
    assert measured[1]['rc'] != 0 and 'invalid' in measured[1]['verifier_log'], measured[1]
    assert measured[2]['rc'] != 0 and 'wk_missing_source' in measured[2]['libbpf_log'], measured[2]
    assert measured[3]['rc'] == 0 and measured[3]['global_functions'] > 1, measured[3]
    assert global_root_verified(measured[0]['verifier_log'],'wk_good'), measured[0]
    assert global_root_verified(measured[3]['verifier_log'],'wk_empty'), measured[3]
    assert measured[4]['rc'] == 0 and measured[4]['global_functions'] > 1, measured[4]
    verdict = dict(function='wk_hidden')
    apply_verdict(verdict, {k:v for k,v in measured[4].items() if not k.endswith('_log')},
        measured[4]['verifier_log'],measured[4]['libbpf_log'])
    assert not verdict['admitted'] and verdict['verification'] == 'not_global', verdict
    run.packed(out/'controls.json.gz',json.dumps(measured).encode())
    print('Canonical KVM controls: global admission, pointee bounds rejection, unresolved callee rejection, pure void export retained through O2, static root withheld despite successful load and other globals.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--units',type=Path,required=True)
    parser.add_argument('--guest-build',type=Path); parser.add_argument('--out',type=Path)
    args = parser.parse_args(); extraction(args.units.resolve())
    if args.guest_build:
        if not args.out: parser.error('--out required with --guest-build')
        guest_controls(args.guest_build,args.out)
    unittest.main(argv=['test_batch.py'])
