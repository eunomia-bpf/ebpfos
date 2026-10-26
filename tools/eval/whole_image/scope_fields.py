"""Stage shared or smaller field tables with identical bound permissions."""
import gzip
import io

from verdict_protocol import btf_strings


class FieldTables:
    def __init__(self,run):
        self.run=run
        self.path=run/'field-authority.tsv.gz'
        self.base=gzip.decompress(self.path.read_bytes())if self.path.is_file()else b''

    def suffix(self,index):
        local=self.run/'link'/str(index)/'field-authority.tsv.gz'
        if not local.is_file():return b''
        extra=gzip.decompress(local.read_bytes())
        header,separator,body=extra.partition(b'\n')
        if header!=b'function\tbtf_id\toffset\tsize'or not separator:
            raise ValueError('invalid linked field-authority table')
        return ((b''if self.base.endswith(b'\n')else b'\n')+body)if self.base else extra

    def compact_common(self,obj,protocols):
        # The existing verdict protocol validates the entire common table.
        # Unknown/invalid input keeps the full table and its original errors.
        if not protocols.rows:return None
        names=btf_strings(obj)
        if names is None:return None
        matched={position:line for name in names for position,line in protocols.rows.get(name,())}
        # Retain one original row even if nothing binds. The C binder still
        # performs its func_info validation, as it did for the full table.
        first=next(line for line in io.BytesIO(self.base)
            if line.strip() and line!=b'function\tbtf_id\toffset\tsize\n')
        matched[0]=first
        return b'function\tbtf_id\toffset\tsize\n'+b''.join(matched[n]for n in sorted(matched))

    def compact(self,index,obj,protocols):
        common=self.compact_common(obj,protocols)
        return None if common is None else common+self.suffix(index)

    def stage(self,folder,indices,objects=None,protocols=None):
        files={}
        fallback=False
        for index in indices:
            compact=self.compact(index,objects[index].read_bytes(),protocols)if objects is not None else None
            if compact is not None:
                path=folder/(str(index)+'.fields.gz')
                path.write_bytes(gzip.compress(compact,compresslevel=1,mtime=0));files[path.name]=path
                continue
            fallback=True
            extra=self.suffix(index)
            if extra:
                path=folder/(str(index)+'.fields-extra.gz')
                path.write_bytes(gzip.compress(extra,compresslevel=1,mtime=0));files[path.name]=path
        if fallback and self.base:files['base.fields.gz']=self.path
        return files


PREPARE='if [ -f /base.fields.gz ]; then /bin/busybox gzip -dc /base.fields.gz > /base.fields || exit 1; fi\n'
ONE='''#!/bin/busybox sh
fields=""
if [ -f /base.fields ]; then fields=/base.fields; fi
if [ -f /$1.fields.gz ]; then
 fields=/output/$1.fields
 /bin/busybox gzip -dc /$1.fields.gz > "$fields" || exit 1
elif [ -f /$1.fields-extra.gz ]; then
 fields=/output/$1.fields
 if [ -f /base.fields ]; then /bin/busybox cat /base.fields > "$fields"; else : > "$fields"; fi
 /bin/busybox gzip -dc /$1.fields-extra.gz >> "$fields" || exit 1
fi
/loader /$1.o /output/$1 $fields > /output/$1.libbpf 2>&1
result=$?
if [ "${EBPFOS_PACK_RECORDS:-0}" = 1 ] && [ -f /output/$1.json ] && [ -f /output/$1.verifier ] && [ -f /output/$1.libbpf ]; then
 if (set -o pipefail; /bin/busybox tar -cf - -C /output $1.json $1.verifier $1.libbpf | /bin/busybox gzip -c > /output/$1.records.tmp); then
  /bin/busybox mv /output/$1.records.tmp /output/$1.records.tar.gz
  /bin/busybox rm -f /output/$1.json /output/$1.verifier /output/$1.libbpf
 else
  /bin/busybox rm -f /output/$1.records.tmp
 fi
fi
if [ "$fields" = "/output/$1.fields" ]; then /bin/busybox rm -f "$fields"; fi
exit "$result"
'''
