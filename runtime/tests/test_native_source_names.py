"""Real Clang/archive controls for static definitions with the same C name."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from runtime.link.source_names import source_manifest


class NativeSourceNames(unittest.TestCase):
    def test_existing_typed_alias_can_retain_the_public_definition_name(self):
        tool=os.environ.get('RT_NATIVE_SOURCE_NAMES')
        reserve=os.environ.get('RT_NATIVE_ENTRY_RESERVER')
        if not tool or not reserve:self.skipTest('set native source tools')
        with tempfile.TemporaryDirectory()as directory:
            r=Path(directory)
            def run(*args):return subprocess.run(list(map(str,args)),capture_output=True,check=True)
            (r/'source.c').write_text('static int implementation(int x){return x+5;}'
                'extern typeof(implementation) published __attribute__((alias("implementation")));')
            run('clang-18','-O2','-g','-fcf-protection=branch','-emit-llvm','-c',r/'source.c','-o',r/'source.bc')
            (r/'names').write_text('published\n')
            run(reserve,r/'source.bc',r/'names',r/'reference.bc')
            run(tool,'--read',r/'reference.bc',r/'names',r/'identities.json')
            run(tool,'--restore',r/'source.bc',r/'identities.json',r/'restored.bc',r/'report.json')
            (r/'main.c').write_text('int published(int);int main(void){return published(7)!=12;}')
            run('clang-18',r/'restored.bc',r/'main.c','-o',r/'check');run(r/'check')

    def test_public_assembler_name_keeps_its_archive_owner(self):
        tool=os.environ.get('RT_NATIVE_SOURCE_NAMES')
        if not tool:self.skipTest('set RT_NATIVE_SOURCE_NAMES')
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);source=root/'source';build=root/'build'
            source.mkdir();build.mkdir();(build/'source').symlink_to(source)
            path=source/'owner.c'
            path.write_text('int implementation(int) __asm__("published");'
                'int implementation(int x){return x+11;}')
            command=['clang-18','-O2','-g','-emit-llvm','-c',str(path),'-o','owner.o']
            def run(*args,**kw):return subprocess.run(list(map(str,args)),check=True,capture_output=True,**kw)
            run(*command,cwd=build)
            (build/'.owner.o.cmd').write_text('savedcmd_owner.o := '+shlex.join(command)
                +'\nsource_owner.o := '+str(path)+'\n')
            run('llvm-ar-18','rcsTP',build/'vmlinux.a',build/'owner.o')
            (root/'names').write_text('published\n')
            run(tool,'--read',build/'owner.o',root/'names',root/'identities.json')
            identity,=json.loads((root/'identities.json').read_text())['functions']
            self.assertEqual(identity['source_function'],'implementation')
            row,=source_manifest(['published'],build,source,source_identities={'published':identity})
            self.assertNotIn('source_error',row)
            self.assertEqual(row['source_function'],'implementation')
            self.assertEqual(row['source_entry'],'published')

    def test_compilation_unit_disambiguates_static_names_and_preserves_calls(self):
        tool=os.environ.get('RT_NATIVE_SOURCE_NAMES')
        if not tool:self.skipTest('set RT_NATIVE_SOURCE_NAMES')
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);source=root/'source';build=root/'build'
            source.mkdir();build.mkdir();(build/'source').symlink_to(source)
            def run(*args,**kw):
                return subprocess.run(list(map(str,args)),capture_output=True,check=True,**kw)
            for name,offset in [('first',11),('second',-7)]:
                path=source/(name+'.c')
                path.write_text('static __attribute__((noinline)) int helper(int x){return x+'
                    +str(offset)+';}int(*const keep_'+name+')(int)=helper;'
                    'int '+name+'(int x){return helper(x);}')
                command=['clang-18','-O2','-g','-emit-llvm','-c',str(path),'-o',name+'.o']
                run(*command,cwd=build)
                (build/('.'+name+'.o.cmd')).write_text('savedcmd_'+name+'.o := '
                    +shlex.join(command)+'\nsource_'+name+'.o := '+str(path)+'\n')
            run('llvm-ar-18','rcsTP',build/'vmlinux.a',build/'first.o',build/'second.o')
            run('llvm-link-18',build/'first.o',build/'second.o','-o',root/'reference.bc')
            run('llvm-link-18',build/'second.o',build/'first.o','-o',root/'current.bc')
            symbols=run('llvm-nm-18','--format=posix','--defined-only',root/'reference.bc').stdout.decode()
            names=[line.split()[0]for line in symbols.splitlines()
                   if line.split()[0].startswith('helper')]
            self.assertEqual(len(names),2);(root/'names').write_text('\n'.join(names)+'\n')
            run(tool,'--read',root/'reference.bc',root/'names',root/'identities.json')
            identities=json.loads((root/'identities.json').read_text())
            rows=source_manifest(names,build,source,
                source_identities={r['function']:r for r in identities['functions']})
            self.assertTrue(all('source_error'not in row for row in rows))
            self.assertEqual({Path(row['source']).name for row in rows},{'first.c','second.c'})
            plain,=source_manifest(['helper'],build,source)
            self.assertEqual(plain['source_error'],'ambiguous configured C source recipes')
            run(tool,'--restore',root/'current.bc',root/'identities.json',root/'restored.bc',root/'report.json')
            report=json.loads((root/'report.json').read_text())
            self.assertEqual(report['matched'],2);self.assertTrue(report['renamed'])
            (root/'main.c').write_text('int first(int),second(int);int main(void){'
                'return first(5)!=16||second(5)!=-2;}')
            for arm in ['current','restored']:
                run('clang-18',root/(arm+'.bc'),root/'main.c','-o',root/arm);run(root/arm)
            # A requested name present in another TU cannot satisfy a missing
            # source identity. Refuse before writing any renamed module.
            identities['functions'][0]['unit']=str(source/'absent.c')
            (root/'bad-identities.json').write_text(json.dumps(identities))
            bad=subprocess.run([tool,'--restore',str(root/'current.bc'),
                str(root/'bad-identities.json'),str(root/'bad.bc'),str(root/'bad-report.json')],capture_output=True)
            self.assertNotEqual(bad.returncode,0);self.assertFalse((root/'bad.bc').exists())


if __name__=='__main__':unittest.main()
