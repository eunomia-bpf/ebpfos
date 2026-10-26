#!/usr/bin/env python3
"""Check D metadata, real helper IDs and propagation without code changes."""
import argparse,gzip,json,subprocess,tempfile
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True);p.add_argument('--btf',type=Path,required=True)
    a=p.parse_args();tool=a.tool.resolve();btf=a.btf.resolve()
    with tempfile.TemporaryDirectory(prefix='scope-source-context-',dir='/var/tmp/ebpfos-p')as directory:
        w=Path(directory);source=w/'source.c';bc=w/'source.bc'
        source.write_text('''
__attribute__((noinline)) void *selected(void *template) {
 return ((void *(*)(void *))154)(template);
}
void *forward(void *template) { return selected(template); }
unsigned long plain(unsigned long value) { return value+7; }
''')
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',str(source),'-o',str(bc)],check=True)
        packed=w/'source.bc.gz';packed.write_bytes(gzip.compress(bc.read_bytes()))
        manifest=w/'manifest.tsv';manifest.write_text(''.join(f'{i}\t{name}\t{packed}\n'for i,name in enumerate(['selected','forward','plain'])))
        output=w/'D';output.mkdir()
        q=subprocess.run([str(tool),str(btf),str(manifest),'D',str(output)],capture_output=True,text=True,check=True)
        rows=[json.loads(line)for line in q.stdout.splitlines()];by={r['function']:r for r in rows}
        assert by['selected']['D_candidate'] and by['forward']['D_candidate']
        assert not by['plain']['D_candidate']
        assert by['selected']['D_direct_operations']==1 and by['forward']['D_direct_operations']==0
        for row in rows:
            # The full fixture module has two D functions even when its
            # selected plain root needs no D assumption of its own.
            assert row['D_metadata_functions']==2
            subprocess.run(['llvm-diff-18',str(bc),row['output']],check=True)
        repeat=w/'repeat';repeat.mkdir();manifest.write_text(f'0\tselected\t{output/"0.bc"}\n')
        q=subprocess.run([str(tool),str(btf),str(manifest),'D',str(repeat)],capture_output=True,text=True,check=True)
        assert json.loads(q.stdout)['D_metadata_functions']==0 and not any(repeat.iterdir())
    print('D: real this_cpu_ptr helper; direct-call propagation; plain root excluded; metadata idempotent; all LLVM bodies unchanged')


if __name__=='__main__':main()
