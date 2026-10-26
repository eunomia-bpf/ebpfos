#!/usr/bin/env python3
"""Check D reports, real helper IDs and propagation without rewriting inputs."""
import argparse,gzip,hashlib,json,subprocess,tempfile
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
__attribute__((noinline)) unsigned long cpu_named(unsigned long value) { return value+1; }
unsigned long name_only(unsigned long value) { return cpu_named(value); }
''')
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',str(source),'-o',str(bc)],check=True)
        packed=w/'source.bc.gz';packed.write_bytes(gzip.compress(bc.read_bytes()))
        manifest=w/'manifest.tsv';manifest.write_text(''.join(f'{i}\t{name}\t{packed}\n'for i,name in enumerate(['selected','forward','plain','cpu_named','name_only'])))
        before={p:hashlib.sha256(p.read_bytes()).hexdigest()for p in [bc,packed]}
        reports=[]
        for mode in ['D','D-record','D-record']:
            output=w/str(len(reports));output.mkdir()
            q=subprocess.run([str(tool),str(btf),str(manifest),mode,str(output)],capture_output=True,text=True,check=True)
            rows=[json.loads(line)for line in q.stdout.splitlines()];by={r['function']:r for r in rows}
            assert by['selected']['D_candidate'] and by['forward']['D_candidate']
            assert all(not by[name]['D_candidate']for name in ['plain','cpu_named','name_only'])
            assert by['name_only']['cpu_named_calls']==1
            assert by['selected']['D_direct_operations']==1 and by['forward']['D_direct_operations']==0
            assert by['selected']['D_context_sources']==by['forward']['D_context_sources']==['bpf_this_cpu_ptr']
            assert by['plain']['D_context_sources']==[]
            assert all(row['D_metadata_functions']==0 and 'output'not in row for row in rows)
            assert not any(output.iterdir())
            assert {p:hashlib.sha256(p.read_bytes()).hexdigest()for p in before}==before
            reports.append([{k:v for k,v in row.items()if k!='mode'}for row in rows])
        assert reports[0]==reports[1]==reports[2]
    print('D: real this_cpu_ptr helper; direct-call propagation; plain and CPU-name-only roots excluded; both report modes repeat without bitcode output or input changes')


if __name__=='__main__':main()
