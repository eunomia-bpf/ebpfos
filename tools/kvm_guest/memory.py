"""QEMU memory and virtio-port result export without a guest result disk.

The shared launcher's fresh process also upgrades retained guest controllers.
Only their export script changes; all loader inputs and the kernel stay intact.
"""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time


def serial_export(archive, framing='RT_COMPONENT_RESULTS'):
    return (f'echo {framing}_BEGIN\n/bin/busybox base64 '+
            shlex.quote(str(archive))+f'\necho {framing}_END\n')


def ram_export(archive, framing='RT_COMPONENT_RESULTS'):
    path = shlex.quote(str(archive))
    attempt = ('if [ ! -r /proc/self/pagemap ]; then\n'
            ' /bin/busybox mkdir -p /proc\n'
            ' /bin/busybox mount -t proc proc /proc\nfi\n'
            f'rt_export_hash=$(/bin/busybox sha256sum {path})\n'
            f'/wk-export {path} "${{rt_export_hash%% *}}"\n')
    # Include preparation in the attempt: retained PID1 scripts can use -e,
    # and a kernel without pagemap may already have /proc mounted.
    fallback = '''rt_export_port=
for rt_export_candidate in /sys/class/virtio-ports/*; do
 case "$(/bin/busybox cat "$rt_export_candidate/name" 2>/dev/null)" in
  ebpfos-results) rt_export_port=/dev/${rt_export_candidate##*/} ;;
 esac
done
if [ -n "$rt_export_port" ]; then
'''+f' echo RT_VIRTIO_BEGIN $(/bin/busybox wc -c < {path})\n'+f' if /bin/busybox cat {path} > "$rt_export_port"; then\n'+'''  echo RT_VIRTIO_END
  read -r rt_export_reply < /dev/console
 else
'''+serial_export(archive, framing)+''' fi
else
'''+serial_export(archive, framing)+'''fi
'''
    return '{\n'+attempt+'} || {\n'+fallback+'}\n' if framing else attempt


def cpio_entry(name, data, mode=0o100755):
    encoded = name.encode()+b'\0'
    values = [0, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(encoded), 0]
    header = b'070701'+''.join(f'{v:08x}' for v in values).encode()
    prefix = header+encoded
    return prefix+b'\0'*(-len(prefix)%4)+data+b'\0'*(-len(data)%4)


def prepare(argv):
    if '-initrd' not in argv:
        return None
    initrd = Path(argv[argv.index('-initrd')+1]).resolve()
    # A reused launch directory must never expose the preceding export.
    (initrd.parent/'fast-export.json').unlink(missing_ok=True)
    init = initrd.parent/'fs/init'
    if init.is_file():
        script = init.read_text()
    else:
        result = subprocess.run(['cpio','-i','--to-stdout','init','./init'],
            input=gzip.decompress(initrd.read_bytes()), capture_output=True, check=True)
        script = result.stdout.decode()
    framing = None
    if '/wk-export ' not in script:
        if os.environ.get('KVM_EXPORT_TRANSPORT','ram')=='serial':return None
        pattern = r'echo (WK_RESULTS|RT_COMPONENT_RESULTS)_BEGIN\n([^\n]+)\necho \1_END'
        found = re.search(pattern, script)
        if not found:
            return None
        framing = found[1]
        command = found[2]
        if framing == 'WK_RESULTS' and command.endswith(' | /bin/busybox base64'):
            target = '/tmp/wk-fast-export.bin'
            replacement = ('/bin/busybox mkdir -p /tmp\n(set -o pipefail; '+command.rsplit(' | ',1)[0]+
                           ' > '+target+') || exit 1\n'+ram_export(target,
                           None if os.environ.get('KVM_EXPORT_TRANSPORT')=='compare' else framing))
        elif command.startswith('/bin/busybox base64 '):
            target = shlex.split(command)[2]
            replacement = ram_export(target,
                None if os.environ.get('KVM_EXPORT_TRANSPORT')=='compare' else framing)
        else:
            return None
        if os.environ.get('KVM_EXPORT_TRANSPORT')=='compare':
            serial=serial_export(target, framing)
            position=replacement.index('rt_export_hash=')
            replacement=replacement[:position]+serial+replacement[position:]
            framing=None
        script = script[:found.start()]+replacement+script[found.end():]
    helper = initrd.parent/'wk-export'
    subprocess.run(['cc','-O2','-static',str(Path(__file__).with_name('export.c')),
                    '-o',str(helper)], check=True, capture_output=True)
    appended = cpio_entry('init',script.encode())+cpio_entry('wk-export',helper.read_bytes())
    appended += cpio_entry('TRAILER!!!',b'',0)
    updated = initrd.parent/'fast-initramfs.gz'
    with updated.open('wb') as stream:
        stream.write(initrd.read_bytes());stream.write(gzip.compress(appended,mtime=0))
    command = list(argv);command[command.index('-initrd')+1] = str(updated)
    stream = initrd.parent/'virtio-export.bin'
    stream.unlink(missing_ok=True)
    command += ['-device', 'virtio-serial-pci,id=wk-export-bus',
                '-chardev', 'file,id=wk-export-stream,path='+str(stream).replace(',', ',,'),
                '-device', 'virtserialport,bus=wk-export-bus.0,chardev=wk-export-stream,name=ebpfos-results']
    return command, initrd, framing


class QMP:
    def __init__(self,path):
        self.socket = socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.socket.settimeout(10)
        self.socket.connect(str(path));self.stream=self.socket.makefile('rwb')
        self._read();self.command('qmp_capabilities')

    def _read(self):
        line=self.stream.readline()
        if not line:raise RuntimeError('QMP disconnected')
        return json.loads(line)

    def command(self,name,arguments=None):
        request={'execute':name}
        if arguments is not None:request['arguments']=arguments
        self.stream.write(json.dumps(request).encode()+b'\n');self.stream.flush()
        while True:
            reply=self._read()
            if 'error'in reply:raise RuntimeError('QMP: '+str(reply['error']))
            if 'return'in reply:return reply['return']

    def close(self):
        self.stream.close();self.socket.close()


def fetch(qmp_path,folder,size,expected,extents):
    started=time.monotonic();qmp=QMP(qmp_path)
    try:
        qmp.command('stop');digest=hashlib.sha256();total=0
        temporary=folder/'archive.tmp';chunk=folder/'chunk.bin'
        with temporary.open('wb')as stream:
            for address,length in extents:
                message=qmp.command('human-monitor-command',{'command-line':
                    f'pmemsave {address} {length} {json.dumps(str(chunk))}'})
                if message:raise RuntimeError('QEMU memory export: '+str(message))
                data=chunk.read_bytes();chunk.unlink()
                if len(data)!=length:raise RuntimeError('short QEMU memory export')
                stream.write(data);digest.update(data);total+=length
        if total!=size or digest.hexdigest()!=expected:
            raise RuntimeError('QEMU memory export size/hash mismatch; raw retained')
        destination=folder/'archive.bin';temporary.replace(destination)
        return destination,time.monotonic()-started
    finally:
        try:qmp.command('cont')
        finally:qmp.close()


def supervise(prepared):
    argv,initrd,framing=prepared
    raw=Path(__file__).resolve().parents[2]/'results'/time.strftime('kvm-fast-export-%Y%m%d')
    folder=raw/(time.strftime('%H%M%S')+'-'+str(os.getpid()));folder.mkdir(parents=True)
    console=folder/'console.log';receipt=initrd.parent/'fast-export.json'
    started=time.monotonic();metadata={'channel':'qmp-physical-memory','legacy_host_framing':framing,
        'original_initrd':str(initrd),'raw':str(folder),'argv':list(map(str,argv))}
    with tempfile.TemporaryDirectory(prefix='qmp-',dir='/var/tmp')as tmp:
        qmp_path=Path(tmp)/'control';argv=[*argv,'-qmp',f'unix:{qmp_path},server=on,wait=off']
        metadata['argv']=list(map(str,argv))
        launcher=Path(__file__).with_name('__init__.py')
        child=subprocess.Popen([sys.executable,str(launcher),'--owned-exec-direct',str(os.getpid()),
            *map(str,argv)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.PIPE)
        selector=selectors.DefaultSelector();selector.register(child.stdout,selectors.EVENT_READ,'output')
        if stat.S_ISFIFO(os.fstat(0).st_mode):selector.register(0,selectors.EVENT_READ,'input')
        pending=b'';extents=[];destination=None;begin=None;size=0;expected='';serial_begin=None
        def emit(data):sys.stdout.buffer.write(data);sys.stdout.buffer.flush()
        try:
            with console.open('wb')as saved:
                while child.poll()is None or selector.get_map():
                    for key,_ in selector.select(.5):
                        data=os.read(key.fd,65536)
                        if not data:selector.unregister(key.fileobj);continue
                        if key.data=='input':child.stdin.write(data);child.stdin.flush();continue
                        saved.write(data);saved.flush();pending+=data
                        while b'\n'in pending:
                            line,pending=pending.split(b'\n',1);line=line.rstrip(b'\r')
                            if b'RT_RAM_BEGIN 'in line:
                                _,count,checksum=line[line.index(b'RT_RAM_BEGIN '):].split();size=int(count);expected=checksum.decode();extents=[];begin=time.monotonic()
                            elif line.startswith(b'RT_RAM_PAGE '):
                                _,address,length=line.split();extents.append((int(address),int(length)))
                            elif line==b'RT_RAM_END':
                                destination,read_seconds=fetch(qmp_path,folder,size,expected,extents)
                                metadata.update(bytes=size,sha256=expected,extents=len(extents),
                                    memory_read_seconds=read_seconds,export_seconds=time.monotonic()-begin,
                                    archive=str(destination),elapsed_seconds=time.monotonic()-started)
                                receipt.write_text(json.dumps(metadata));(folder/'receipt.json').write_text(json.dumps(metadata))
                                child.stdin.write(b'RT_RAM_OK\n');child.stdin.flush()
                            elif line.startswith(b'RT_VIRTIO_BEGIN '):
                                size=int(line.split()[1]);begin=time.monotonic()
                            elif line==b'RT_VIRTIO_END':
                                stream=initrd.parent/'virtio-export.bin'
                                # The guest's final write can still be queued.
                                # Keep it alive on the existing console ACK
                                # until the announced archive has arrived.
                                while stream.stat().st_size<size:time.sleep(.01)
                                destination=folder/'archive.bin'
                                shutil.copyfile(stream,destination)
                                metadata.update(channel='virtio-serial-file',bytes=size,
                                    export_seconds=time.monotonic()-begin,archive=str(destination),
                                    elapsed_seconds=time.monotonic()-started)
                                receipt.write_text(json.dumps(metadata));(folder/'receipt.json').write_text(json.dumps(metadata))
                                child.stdin.write(b'RT_RAM_OK\n');child.stdin.flush()
                            if line in (b'RT_COMPONENT_RESULTS_BEGIN',b'WK_RESULTS_BEGIN'):serial_begin=time.monotonic()
                            if line in (b'RT_COMPONENT_RESULTS_END',b'WK_RESULTS_END')and serial_begin is not None:
                                metadata['serial_export_seconds']=time.monotonic()-serial_begin
                            if framing and line in (b'RT_COMPONENT_COMPLETE',b'WK_COMPLETE')and destination:
                                emit(b'WK_HOST_EXPORT_COMPAT (archive framing on host; not UART data)\n'+framing.encode()+b'_BEGIN\n')
                                with destination.open('rb')as stream:
                                    while chunk:=stream.read(49152):emit(base64.b64encode(chunk)+b'\n')
                                emit(framing.encode()+b'_END\n')
                            emit(line+b'\n')
                            if (destination or 'serial_export_seconds' in metadata) and line in (b'RT_COMPONENT_COMPLETE',b'WK_COMPLETE'):
                                # Some configured kernels only halt on poweroff.
                                # Reclaim after the real completion marker, so
                                # the retained controller need not kill the
                                # exporter before its receipts/cleanup finish.
                                qmp=QMP(qmp_path)
                                try:qmp.command('quit')
                                finally:qmp.close()
                                metadata['stop_reason']='guest completion marker'
                    if child.poll()is not None:
                        for key in list(selector.get_map().values()):
                            if key.data=='input':selector.unregister(key.fileobj)
                if pending:emit(pending)
            metadata['returncode']=child.wait()
            if destination:
                receipt.write_text(json.dumps(metadata));(folder/'receipt.json').write_text(json.dumps(metadata))
            return child.returncode
        finally:
            selector.close()
            if child.poll()is None:child.kill();child.wait()
            if not destination:
                metadata.update(error='guest did not complete RAM export',returncode=child.returncode)
                (folder/'receipt.json').write_text(json.dumps(metadata))
            with console.open('rb')as source,gzip.open(folder/'console.log.gz','wb')as target:
                while chunk:=source.read(1<<20):target.write(chunk)
            console.unlink()
            # These are only the appended boot overlay and its host-built
            # helper. Original inputs and raw exports remain with the caller.
            (initrd.parent/'fast-initramfs.gz').unlink(missing_ok=True)
            (initrd.parent/'wk-export').unlink(missing_ok=True)
            (initrd.parent/'virtio-export.bin').unlink(missing_ok=True)
