"""Pack existing context objects and observe their unopened kernel-map inputs."""
import argparse
import ctypes as C
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from runtime.link.image import prepare
from tools.aot.elf import ELF
from tools.toolchain import HOME


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    tree=Path('/workspaces/store/trees/edit-loop-native')
    source=tree/'raw/io-end-origin-20261201/entries.json'
    entries=json.loads(source.read_text())
    if args.dry_run:
        print(json.dumps(dict(entries=len(entries),objects_present=sum(Path(e['object']).is_file() for e in entries),
            out=str(args.out),guest=False,compilation=False,bpf_load=False)))
        return
    args.out.mkdir(parents=True,exist_ok=True)
    prepare(entries,args.out,pack_objects=True,native_image=tree/'inputs/native.vmlinux')
    (args.out/'entries.json').write_text(json.dumps(entries,indent=2)+'\n')
    files=json.loads((args.out/'files.json').read_text())
    lines=[line.split('\t') for line in (args.out/'image.tsv').read_text().splitlines()]
    lib=C.CDLL(str(HOME/'llvm-bpf/bin/libcomponent.so'),use_errno=True)
    pointer=C.c_void_p
    lib.bpf_object__open_mem.argtypes=[pointer,C.c_size_t,pointer]
    lib.bpf_object__open_mem.restype=pointer
    lib.libbpf_get_error.argtypes=[pointer];lib.libbpf_get_error.restype=C.c_long
    lib.bpf_object__next_map.argtypes=[pointer,pointer];lib.bpf_object__next_map.restype=pointer
    lib.bpf_object__close.argtypes=[pointer]
    for name in ('name','pin_path'):
        f=getattr(lib,'bpf_map__'+name);f.argtypes=[pointer];f.restype=C.c_char_p
    for name in ('max_entries','value_size','key_size','map_flags'):
        f=getattr(lib,'bpf_map__'+name);f.argtypes=[pointer];f.restype=C.c_uint
    objects=[]
    for entry,row in zip(entries,lines):
        path=Path(files[row[0]]);raw=gzip.decompress(path.read_bytes())
        packed=ELF(raw,machine=None);original=ELF(Path(entry['object']),machine=None)
        executable=lambda e:{s.name:s.data for s in e.sections if s.header[2]&4}
        buffer=C.create_string_buffer(raw)
        obj=lib.bpf_object__open_mem(buffer,len(raw),None)
        error=lib.libbpf_get_error(obj)
        maps=[]
        if not error:
            try:
                current=None
                while current:=lib.bpf_object__next_map(obj,current):
                    name=lib.bpf_map__name(current).decode()
                    pin=lib.bpf_map__pin_path(current)
                    maps.append(dict(name=name,pin_path=pin.decode() if pin else None,
                        max_entries=lib.bpf_map__max_entries(current),value_size=lib.bpf_map__value_size(current),
                        key_size=lib.bpf_map__key_size(current),flags=lib.bpf_map__map_flags(current)))
            finally:
                lib.bpf_object__close(obj)
        objects.append(dict(target=entry['target'],runtime_file=row[0],open_error=error,maps=maps,
            executable_equal=executable(packed)==executable(original),bytes=len(raw),
            sha256=hashlib.sha256(raw).hexdigest()))
    report=dict(objects=objects,entries=len(entries),operations_rows=len((args.out/'operations.tsv').read_text().splitlines()),
        files=len(files),missing_files=[p for p in files.values() if not Path(p).is_file()],
        guest=False,compilation=False,bpf_load=False,
        scope='Metadata packing and normal libbpf open only; no maps created, programs loaded or application execution')
    (args.out/'package-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':
    main()
