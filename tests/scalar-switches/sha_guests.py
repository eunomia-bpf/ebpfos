#!/usr/bin/env python3
"""Scoped SHA execution diagnostic; expects the C++-prepared binaries/objects."""
import argparse, hashlib, importlib.util, json, re, tarfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--canonical', type=Path, required=True)
    p.add_argument('--l1', type=Path, required=True)
    a = p.parse_args(); w = a.work.resolve(); out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location('transport', ROOT/'experiments/proto/archive/native-abi/koperation-instructions/run.py')
    transport = importlib.util.module_from_spec(spec); spec.loader.exec_module(transport)
    def guest(name, image, files, launch):
        d = out/name; d.mkdir(exist_ok=False)
        (d/'launch.sh').write_text(launch+'\n')
        transport.linux_guest(d, image.resolve(), files, launch, append='loglevel=0', cpus=4)
        with tarfile.open(d/'guest-logs.tar.gz') as t:
            return {Path(m.name).name:t.extractfile(m).read().decode() for m in t.getmembers() if m.isfile()}
    files = {'control':w/'control', **{f'{n}.o':w/f'{n}.o' for n in ('static-1','static-2','global-1')}}
    launch = '/bin/busybox nproc > /cpus.log\n'
    for name in ('static-1','static-2','global-1'):
        launch += f'/control /{name}.o stats > /{name}.log 2>&1\necho EXIT=$? >> /{name}.log\n/bin/busybox cp /{name}.o.verifier.log /{name}-verifier.log\n'
    launch += 'true'
    admission = guest('stock-btf', a.canonical, files, launch)
    for name in ('static-1','static-2'):
        assert 'SHA_BTF root_linkage=0' in admission[name+'.log'], admission[name+'.log']
        assert 'SHA_LOAD rc=0 errno=0' in admission[name+'.log'], admission[name+'.log']
    assert 'SHA_BTF root_linkage=1' in admission['global-1.log']
    native = guest('native-execution', a.canonical, {f'native-{n}':w/f'native-{n}' for n in (1,2)},
        '/bin/busybox nproc > /cpus.log\n/native-1 > /one.log 2>&1\necho EXIT=$? >> /one.log\n/native-2 > /two.log 2>&1\necho EXIT=$? >> /two.log\ntrue')
    bpf = guest('bpf-execution', a.l1, {k:v for k,v in files.items() if k!='global-1.o'},
        '/bin/busybox nproc > /cpus.log\n/control /static-1.o > /one.log 2>&1\necho EXIT=$? >> /one.log\n/control /static-2.o > /two.log 2>&1\necho EXIT=$? >> /two.log\n/bin/busybox cp /static-1.o.verifier.log /one-verifier.log\n/bin/busybox cp /static-2.o.verifier.log /two-verifier.log\ntrue')
    rows=[]
    for blocks, name in ((1,'one'),(2,'two')):
        for logs in (native,bpf):
            assert 'EXIT=0' in logs[name+'.log'], logs[name+'.log']
        n=re.findall(r'SHA case=(\d+) output=([0-9a-f]{64})',native[name+'.log'])
        b=re.findall(r'SHA case=(\d+) output=([0-9a-f]{64})',bpf[name+'.log'])
        assert len(n)==128 and n==b, (blocks,len(n),len(b))
        rows += [dict(blocks=blocks,case=int(case),native=value,bpf=value,match=True) for case,value in n]
    for logs in (admission,native,bpf): assert logs['cpus.log'].strip()=='4'
    result=dict(cases=rows, matched=len(rows), stock_global=admission['global-1.log'],
        stock_verifier={n:admission[n+'-verifier.log'] for n in ('static-1','static-2','global-1')},
        images={str(image):hashlib.sha256(image.read_bytes()).hexdigest() for image in (a.canonical,a.l1)},
        objects={n:hashlib.sha256(v.read_bytes()).hexdigest() for n,v in files.items()})
    (out/'sha-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('cases','stock_verifier')},indent=2))
if __name__=='__main__': main()
