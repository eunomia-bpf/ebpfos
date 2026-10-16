#!/usr/bin/env python3
"""Replay a real whole-component instruction refusal through the library audit."""
import argparse,gzip,hashlib,json,subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tool','btf','library','refusal','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    original=hashlib.sha256(a.library.read_bytes()).hexdigest()
    def run(name,extra,expected):
        command=[str(a.tool.resolve()),str(a.library.resolve()),str(a.btf.resolve()),*extra]
        q=subprocess.run(command,capture_output=True)
        (a.out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        assert q.returncode==expected,(name,q.stderr.decode())
        result=json.loads(q.stdout)
        assert not result['source_modified'] and not result['binding_failures']
        return result
    baseline=run('ordinary',[],0)
    refused=run('actual-refusal',['--entry-load-refusal',str(a.refusal.resolve())],5)
    assert baseline['functions']==refused['functions']
    assert baseline['descriptor_calls']==refused['descriptor_calls']
    assert not baseline['dependency_failures'] and refused['dependency_failures']
    assert all((x['reason'],x['status']) in {
        ('native_entry_instruction_context','KOperation_unavailable'),
        ('compiled_typed_call_contract','fixed_memory_typed_write_authority')}
        for x in refused['dependency_failures'])
    unrelated=a.out/'unrelated.log';unrelated.write_text('kfunc btf_id 4294967295 is not registered as a KOperation\n')
    assert run('unrelated-id',['--entry-load-refusal',str(unrelated.resolve())],0)==baseline
    assert hashlib.sha256(a.library.read_bytes()).hexdigest()==original
    print(json.dumps(dict(controls=3,refused_call_sites=len(refused['dependency_failures']),source_unchanged=True)),flush=True)

if __name__=='__main__':main()
