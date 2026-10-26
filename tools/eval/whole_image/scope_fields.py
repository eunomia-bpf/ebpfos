"""Stage the common field table once, preserving each loader's exact bytes."""
import gzip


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

    def stage(self,folder,indices):
        files={}
        if self.base:files['base.fields.gz']=self.path
        for index in indices:
            extra=self.suffix(index)
            if extra:
                path=folder/(str(index)+'.fields-extra.gz')
                path.write_bytes(gzip.compress(extra,compresslevel=1,mtime=0));files[path.name]=path
        return files


PREPARE='if [ -f /base.fields.gz ]; then /bin/busybox gzip -dc /base.fields.gz > /base.fields || exit 1; fi\n'
ONE='''#!/bin/busybox sh
fields=""
if [ -f /base.fields ]; then fields=/base.fields; fi
if [ -f /$1.fields-extra.gz ]; then
 fields=/output/$1.fields
 if [ -f /base.fields ]; then /bin/busybox cat /base.fields > "$fields"; else : > "$fields"; fi
 /bin/busybox gzip -dc /$1.fields-extra.gz >> "$fields" || exit 1
fi
/loader /$1.o /output/$1 $fields > /output/$1.libbpf 2>&1
result=$?
if [ "$fields" = "/output/$1.fields" ]; then /bin/busybox rm -f "$fields"; fi
exit "$result"
'''
