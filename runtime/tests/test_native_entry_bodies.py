"""Actual ELF body aliases preserve C calls and include all provider entries."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class EntryBodies(unittest.TestCase):
    def test_body_targets_keep_all_arguments_and_refuse_a_slot_alias(self):
        for no_landing_pad in [False,True]:
            with self.subTest(no_landing_pad=no_landing_pad):
                self.body_targets(no_landing_pad)

    def body_targets(self,no_landing_pad):
        names=['RT_NATIVE_ENTRY_BODIES','RT_NATIVE_ENTRY_RESERVER',
               'RT_NATIVE_IMAGE_VERSIONS','RT_NATIVE_PAHOLE']
        if any(not os.environ.get(name)for name in names):self.skipTest('set native body tools')
        tool,reserve,versions,pahole=[Path(os.environ[name])for name in names]
        with tempfile.TemporaryDirectory()as directory:
            r=Path(directory)
            def run(*command):return subprocess.run(list(map(str,command)),check=True,capture_output=True)
            (r/'source.c').write_text('volatile long shared=7;'
                '__attribute__(('+('noinline,nocf_check,patchable_function_entry(5)'if no_landing_pad else'noinline,patchable_function_entry(5)')+')) long entry(long x,long y,long z,long w,long a,long b,long c)'
                '{return shared+x+2*y+3*z+4*w+5*a+6*b+7*c;}')
            (r/'roots').write_text('entry\n')
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-c',
                r/'source.c','-o',r/'source.bc')
            run(reserve,r/'source.bc',r/'roots',r/'reserved.bc')
            run(versions,r/'reserved.bc',r/'roots',r/'versions.bc',r/'manifest',r/'versions.json')
            run('clang-18','-O2','-g','-c',r/'versions.bc','-o',r/'versions.o')
            # A retained historical image can contain real reserved sites.
            # Build that explicit input for the consumer; production source
            # preparation no longer manufactures any padding or table.
            _, first, second = (r/'manifest').read_text().split()
            prototypes = ''.join('long '+name+'(long,long,long,long,long,long,long);' for name in ['entry',first,second])
            (r/'existing-sites.c').write_text(prototypes+
                'static const void *const sites[]={entry,'+first+','+second+'};'
                'static const unsigned char offsets[]={'+','.join(['0' if no_landing_pad else '4']*3)+'};'
                'const void *const *const ebpfos_native_entry_functions=sites;'
                'const unsigned char *const ebpfos_native_entry_offsets=offsets;'
                'const unsigned ebpfos_native_entry_function_count=3;')
            run('clang-18','-fno-pic','-fno-pie','-c',r/'existing-sites.c','-o',r/'existing-sites.o')
            run('ld.lld-18','-r',r/'versions.o',r/'existing-sites.o','-o',r/'aggregate.o')
            (r/'main.c').write_text('int main(void){return 0;}')
            run('clang-18','-g','-no-pie',r/'aggregate.o',r/'main.c','-o',r/'image')
            run(pahole,'-J','--btf_features=var,global_var',r/'image')
            command=[tool,r/'aggregate.o',r/'image',r/'manifest',r/'bodies.btf',
                     r/'aliases',r/'expanded',r/'prepare.json']
            run(*command)
            if no_landing_pad:
                before=(r/'bodies.btf').read_bytes()
                # The legacy optional report is not needed to decode real
                # reserved machine bytes, even without an indirect landing pad.
                run(*command,'--entry-properties',r/'missing-properties.json')
                self.assertEqual((r/'bodies.btf').read_bytes(),before)
            report=json.loads((r/'prepare.json').read_text())
            self.assertEqual(report['entry_bindings'],3)
            self.assertEqual(report['body_aliases'],2)
            self.assertTrue(report['indirect_binding_type_ids_distinct'])
            self.assertEqual(report['skipped_prefix_sizes'],[5]if no_landing_pad else[9])
            self.assertEqual(report['direct_only_provider_prototypes'],1 if no_landing_pad else 0)
            rows=[line.split()for line in(r/'aliases').read_text().splitlines()]
            command=['llvm-objcopy-18']
            for name,section,offset,provider in rows:
                command+=['--add-symbol',name+'='+section+':'+offset+',global,function']
            run(*command,r/'aggregate.o',r/'aliased.o')
            run(tool,'--check-object',r/'aggregate.o',r/'aliased.o',r/'object.json')
            self.assertTrue(json.loads((r/'object.json').read_text())['valid'])
            arguments='long,long,long,long,long,long,long'
            (r/'driver.c').write_text(''.join('long '+row[0]+'('+arguments+');'for row in rows)+
                'extern volatile long shared;int main(void){shared=13;return '+
                '||'.join(row[0]+'(1,2,3,4,5,6,7)!=153'for row in rows)+';}')
            run('clang-18','-O2','-no-pie',r/'aliased.o',r/'driver.c','-o',r/'final')
            run(r/'final')
            run('llvm-objcopy-18','--add-section','.BTF='+str(r/'bodies.btf'),r/'final')
            run(tool,'--check',r/'final',r/'aliases',r/'expanded',r/'final.json')
            self.assertEqual(json.loads((r/'final.json').read_text())['entry_bindings'],3)
            self.assertTrue(json.loads((r/'final.json').read_text())['indirect_binding_type_ids_distinct'])
            # A callable alias into the patch slot would jump back through the
            # provider's own entry. Its type alone cannot justify that target.
            bad=['llvm-objcopy-18']
            for name,section,offset,provider in rows:
                bad+=['--add-symbol',name+'='+section+':'+str(int(offset)-5)+',global,function']
            run(*bad,r/'aggregate.o',r/'bad.o')
            run('clang-18','-O2','-no-pie',r/'bad.o',r/'main.c','-o',r/'bad')
            run('llvm-objcopy-18','--add-section','.BTF='+str(r/'bodies.btf'),r/'bad')
            refused=subprocess.run(list(map(str,[tool,'--check',r/'bad',r/'aliases',
                r/'expanded',r/'bad.json'])),capture_output=True)
            self.assertNotEqual(refused.returncode,0)
            self.assertIn('body alias differs',refused.stderr.decode())
            self.assertFalse((r/'bad.json').exists())
