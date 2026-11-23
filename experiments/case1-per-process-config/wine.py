"""Installed Wine registry application and a separate low-address observation."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import time


def guest(label):
    output=Path('/tmp/wine-results');output.mkdir(exist_ok=True)
    libc=ctypes.CDLL(None,use_errno=True)
    libc.mmap.restype=ctypes.c_void_p
    ctypes.set_errno(0)
    address=libc.mmap(None,4096,3,0x100022,-1,0)
    error=ctypes.get_errno()
    address=0 if address is None else address
    if address != ctypes.c_void_p(-1).value:
        libc.munmap(ctypes.c_void_p(address),4096)
    home=Path('/tmp/wine-user-'+label);home.mkdir(exist_ok=True)
    environment=dict(PATH='/usr/bin:/usr/sbin:/bin:/sbin',LC_ALL='C',HOME=str(home),
        WINEDEBUG='-all',WINEPREFIX=str(home/'prefix'))
    operations=[['reg.exe','import','Z:\\tmp\\case1.reg'],
                ['reg.exe','query','HKCU\\Software\\eBPFOSCase1']]
    results=[];started=time.monotonic_ns()
    for index,arguments in enumerate(operations):
        before=time.monotonic_ns()
        process=subprocess.run(['/usr/lib/wine/wine64',*arguments],env=environment,
            cwd='/tmp',capture_output=True)
        (output/(label+'-'+str(index)+'.stdout')).write_bytes(process.stdout)
        (output/(label+'-'+str(index)+'.stderr')).write_bytes(process.stderr)
        results.append(dict(arguments=arguments,returncode=process.returncode,
            wall_ns=time.monotonic_ns()-before))
    server=subprocess.run(['/usr/lib/wine/wineserver64','-w'],env=environment,cwd='/tmp',capture_output=True)
    query=process.stdout.decode(errors='replace')
    matched=sum(('value'+str(index).zfill(4)) in query and
        ('case1-registry-data-'+str(index).zfill(4)) in query for index in range(1024))
    result=dict(label=label,uid=libc.getuid(),mmap_address=address,mmap_errno=error,
        low_mapping=address==0,operations=results,wall_ns=time.monotonic_ns()-started,
        registry_values=1024,matched_values=matched,
        server_wait_returncode=server.returncode,
        scope='Wine64 registry import/query; low-address probe is separate from the application')
    (output/(label+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return int(matched!=1024 or any(row['returncode'] for row in results))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    args=parser.parse_args()
    raise SystemExit(guest(args.label))
