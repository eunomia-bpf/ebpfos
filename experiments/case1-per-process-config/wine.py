"""Real Windows 7-Zip workload and the peer's low mapping observation."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import struct
import subprocess
import tarfile
import time
import urllib.request

OUTPUT=Path('/output/wine')
PAYLOAD=b'case1-wine-7zip-16.04\n'*4096


def prepare(config):
    """Extract the publisher's unchanged Windows executable into workload data."""
    program=Path(config['program'])
    source=Path(config['application_input']);source.mkdir(parents=True,exist_ok=True)
    if not program.exists():
        for key in ('windows_archive','extraction_tool_archive'):
            url=config[key];target=source/url.rsplit('/',1)[1]
            if not target.exists():
                with urllib.request.urlopen(url) as remote,target.open('wb') as out:
                    import shutil
                    shutil.copyfileobj(remote,out)
        tools=source/'tools';tools.mkdir(exist_ok=True)
        with tarfile.open(source/config['extraction_tool_archive'].rsplit('/',1)[1]) as archive:
            archive.extract('7zz',tools)
        subprocess.run([str(tools/'7zz'),'x','-y','-o'+str(program.parents[1]),
            str(source/config['windows_archive'].rsplit('/',1)[1]),'x64/7za.exe'],check=True)
    data=program.read_bytes();pe=struct.unpack_from('<I',data,60)[0]
    return dict(program=str(program),bytes=len(data),machine=struct.unpack_from('<H',data,pe+4)[0],
        image_base=struct.unpack_from('<Q',data,pe+48)[0],
        characteristics=struct.unpack_from('<H',data,pe+22)[0],
        relocations=struct.unpack_from('<II',data,pe+176))


def save(name,value):
    (OUTPUT/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(value),flush=True)


def guest(label,address):
    if os.getuid()==0:
        os.setgroups([]);os.setgid(65534);os.setuid(65534)
    OUTPUT.mkdir(exist_ok=True)
    if label=='peer':
        (OUTPUT/'peer.ready').touch()
        while not (OUTPUT/'peer.go').exists():time.sleep(.01)
        started=time.monotonic_ns()
        libc=ctypes.CDLL(None,use_errno=True)
        libc.mmap.restype=ctypes.c_void_p
        libc.mmap.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_long]
        libc.munmap.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
        ctypes.set_errno(0)
        value=libc.mmap(address,4096,3,0x100022,-1,0)
        mapped=value!=ctypes.c_void_p(-1).value
        error=0 if mapped else ctypes.get_errno()
        if mapped:libc.munmap(value,4096)
        save('peer',dict(uid=os.getuid(),requested_address=address,mapped=int(mapped),
            address=value,errno=error,started_ns=started,finished_ns=time.monotonic_ns()))
        return 0
    home=Path('/tmp/wine-user-selected');home.mkdir(exist_ok=True)
    environment=dict(PATH='/usr/bin:/usr/sbin:/bin:/sbin',LC_ALL='C',HOME=str(home),
        WINEDEBUG='-all',WINEPREFIX=str(home/'prefix'),WINEDLLOVERRIDES='mscoree,mshtml=')
    if label=='seed':
        process=subprocess.run(['/usr/lib/wine/wine64','wineboot.exe','--init'],
            env=environment,capture_output=True)
        (OUTPUT/'seed.stdout').write_bytes(process.stdout)
        (OUTPUT/'seed.stderr').write_bytes(process.stderr)
        server=subprocess.run(['/usr/lib/wine/wineserver64','-w'],env=environment,capture_output=True)
        save('seed',dict(returncode=process.returncode,server_wait_returncode=server.returncode))
        return process.returncode
    Path('/tmp/case1-input.txt').write_bytes(PAYLOAD)
    operations=[['a','-t7z','-mx=1','-mmt=4','-y',r'Z:\tmp\case1.7z',r'Z:\tmp\case1-input.txt'],
        ['t',r'Z:\tmp\case1.7z'],['x','-so',r'Z:\tmp\case1.7z']]
    rows=[];started=time.monotonic_ns()
    for index,args in enumerate(operations):
        before=time.monotonic_ns()
        process=subprocess.Popen(['/usr/lib/wine/wine64','/7za.exe',*args],
            env=environment,cwd='/tmp',stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if index==0:
            (OUTPUT/'peer.go').touch()
            while not (OUTPUT/'peer.json').exists():time.sleep(.01)
        stdout,stderr=process.communicate()
        (OUTPUT/('selected-'+str(index)+'.stdout')).write_bytes(stdout)
        (OUTPUT/('selected-'+str(index)+'.stderr')).write_bytes(stderr)
        checked=stdout==PAYLOAD if index==2 else b'Everything is Ok' in stdout
        rows.append(dict(arguments=args,program_pid=process.pid,returncode=process.returncode,output_check=int(checked),
            stdout_bytes=len(stdout),stderr_bytes=len(stderr),wall_ns=time.monotonic_ns()-before))
    server=subprocess.run(['/usr/lib/wine/wineserver64','-w'],env=environment,capture_output=True)
    okay=all(row['returncode']==0 and row['output_check'] for row in rows)
    save('selected',dict(uid=os.getuid(),pid=os.getpid(),ppid=os.getppid(),operations=rows,program_exit_status=rows[0]['returncode'],
        output_check=int(okay),input_bytes=len(PAYLOAD),server_wait_returncode=server.returncode,
        started_ns=started,finished_ns=time.monotonic_ns()))
    return 0 if okay else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label',choices=('seed','selected','peer'))
    parser.add_argument('--address',type=int,default=4194304)
    args=parser.parse_args()
    raise SystemExit(guest(args.label,args.address))
