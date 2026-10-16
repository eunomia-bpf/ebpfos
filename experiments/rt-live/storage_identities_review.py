#!/usr/bin/env python3
"""Report unresolved source storage and real native metadata; never bind it."""
import argparse,csv,ctypes,gzip,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/componentizer'))
from test_elf_types import sections


def extract(run,image,libbpf,out):
    evidence=json.loads(gzip.decompress((run/'native-identities/dwarf.json.gz').read_bytes()))
    raw=image.read_bytes();header,areas=sections(raw)
    sh=[struct.unpack_from('<IIQQQQIIQQ',raw,header[6]+header[11]*i)for i in range(header[12])]
    strings=areas['.strtab'][1];names=areas['.shstrtab'][1];symtab=areas['.symtab'];symbols=[]
    def string(table,offset):return table[offset:table.index(0,offset)].decode()
    for start in range(0,len(symtab[1]),symtab[0][9]):
        name,info,other,section,address,size=struct.unpack_from('<IBBHQQ',symtab[1],start)
        if info&15!=1 or not section or section>=len(sh):continue
        symbols.append(dict(name=string(strings,name),address=address,bytes=size,
            section=string(names,sh[section][0]),binding=info>>4))
    lib=ctypes.CDLL(str(libbpf.resolve()))
    lib.btf__parse.argtypes=[ctypes.c_char_p,ctypes.c_void_p];lib.btf__parse.restype=ctypes.c_void_p
    lib.btf__find_by_name_kind.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_uint32];lib.btf__find_by_name_kind.restype=ctypes.c_int
    lib.btf__free.argtypes=[ctypes.c_void_p]
    btf=lib.btf__parse(str(image).encode(),None)
    if not btf or btf>=2**64-4095:raise ValueError('BTF parse failed')
    source={x['symbol']:x for x in evidence['source']};rows=[]
    for symbol,s in source.items():
        target=symbol.removeprefix('__ebpfos_captured_runtime_ptr_')
        capture=target!=symbol
        candidates=[]
        for n in evidence['native']:
            if n['name']!=(target if capture else s['name']):continue
            file=s['file'].removeprefix('kernel-src/')
            file_match=bool(n['file'])and(n['file']==file or n['file'].endswith('/'+file))
            exact_elf={x['address']for x in symbols if x['name']==target}
            addresses={x['address']for x in n['expression']if x['address']}
            # These are candidate observations, not an identity/typing rule.
            if not capture and not(file_match and n['line']==s['line'])and not(addresses&exact_elf):continue
            for address in addresses:
                for native in symbols:
                    if native['address']==address and (native['bytes']or native['name']==target):
                        row=dict(symbol=symbol,source_file=s['file'],source_line=s['line'],
                            source_physical=s['physical'],source_debug_type=s['logical'],source_debug_bits=s['logical_bits'],
                            native_symbol=native['name'],native_section=native['section'],native_bytes=native['bytes'],
                            native_address=hex(address),native_binding=native['binding'],native_debug_type=n['logical'],
                            native_debug_file=n['file'],native_debug_line=n['line'],file_suffix_matches=file_match,
                            native_expression=json.dumps(n['expression'],separators=(',',':')),
                            native_var_id=max(0,lib.btf__find_by_name_kind(btf,native['name'].encode(),14)),
                            source_name_var_id=max(0,lib.btf__find_by_name_kind(btf,target.encode(),14)),
                            automatic_binding=False,executed=False)
                        if row not in candidates:candidates.append(row)
        if not candidates:raise ValueError('no native allocation observation: '+symbol)
        rows.extend(candidates)
    lib.btf__free(btf)
    out.mkdir(exist_ok=True,parents=True)
    with(out/'native-identities.csv').open('w')as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    assert (out/'native-identities.csv').stat().st_size<=1000000
    print(json.dumps(dict(source_variables=len(source),native_allocation_observations=len(rows),
        automatic_bindings=0,executed=0)))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','image','libbpf','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();extract(a.run,a.image,a.libbpf,a.out)
if __name__=='__main__':main()
