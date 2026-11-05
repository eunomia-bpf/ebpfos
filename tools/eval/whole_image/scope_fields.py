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
id=$1
packed_records=${2:-${EBPFOS_PACK_RECORDS:-0}}
compact_retries() {
 for row in /output/$id.log-*.json /output/$id.level1-log-*.json; do
  [ -f "$row" ] || continue
  log="${row%.json}.verifier"
  [ -f "$log" ] || continue
  # The frozen loader closes this verifier file before creating its JSON.
  if /bin/busybox gzip -c "$log" > "$log.gz.tmp"; then
   /bin/busybox mv "$log.gz.tmp" "$log.gz"
   /bin/busybox rm -f "$log"
  else /bin/busybox rm -f "$log.gz.tmp"; fi
 done
}
if [ "$packed_records" = 1 ]; then
 (while [ ! -f /output/$id.loader-done ]; do compact_retries; /bin/busybox sleep 1; done) &
 watcher=$!
 (set -o pipefail; /loader /$id.o /output/$id $fields 2>&1 | /bin/busybox gzip -c > /output/$id.libbpf.gz)
 result=$?
 /bin/busybox touch /output/$id.loader-done
 wait "$watcher"
 compact_retries
 /bin/busybox rm -f /output/$id.loader-done
else
 /loader /$id.o /output/$id $fields > /output/$id.libbpf 2>&1
 result=$?
fi
if [ "$fields" = "/output/$1.fields" ]; then /bin/busybox rm -f "$fields"; fi
if [ "$packed_records" = 1 ] && [ -f /output/$id.json ] && [ -f /output/$id.verifier ]; then
 set --
 for file in /output/$id.*; do
  case "$file" in *.records.tmp|*.records.tar.gz) continue;; esac
  [ -f "$file" ] && set -- "$@" "${file##*/}"
 done
 if (set -o pipefail; /bin/busybox tar -cf - -C /output "$@" | /bin/busybox gzip -c > /output/$id.records.tmp); then
  /bin/busybox mv /output/$id.records.tmp /output/$id.records.tar.gz
  for file in "$@"; do /bin/busybox rm -f "/output/$file"; done
 else /bin/busybox rm -f /output/$id.records.tmp; fi
fi
exit "$result"
'''
