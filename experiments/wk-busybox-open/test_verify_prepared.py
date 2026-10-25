import csv
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/eval/whole_image'))
from verify_prepared import fully_compiled, select


class PreparedBatch(unittest.TestCase):
    def test_uncompiled_external_and_open_indirect_dependencies_cannot_load(self):
        rows={1:dict(function='root',compiled=True),2:dict(function='callee',compiled=False)}
        graph=[dict(function='root',callees='callee',native_callees='',indirect='0'),
               dict(function='callee',callees='',native_callees='',indirect='0')]
        self.assertEqual(fully_compiled(rows,graph),set())
        rows[2]['compiled']=True
        self.assertEqual(fully_compiled(rows,graph),{1,2})
        graph[0]['indirect']='1'
        self.assertEqual(fully_compiled(rows,graph),{2})
        graph[0].update(indirect='0',callees='external')
        self.assertEqual(fully_compiled(rows,graph),{2})
        graph[0]['native_callees']='external'
        self.assertEqual(fully_compiled(rows,graph),{1,2})

    def test_only_ready_original_ebpf_roots_selected_in_stable_order(self):
        with tempfile.TemporaryDirectory() as directory:
            parent=Path(directory);(parent/'load-objects').mkdir()
            rows=[dict(id=9,function='later',compiled=True),
                  dict(id=2,function='first',compiled=True),
                  dict(id=1,function='provided',compiled=True,native_entry='native'),
                  dict(id=4,function='not_ready',compiled=True)]
            (parent/'per-function.jsonl.gz').write_bytes(gzip.compress(
                '\n'.join(json.dumps(r) for r in rows).encode()))
            with gzip.open(parent/'source-functions.tsv.gz','wt') as stream:
                writer=csv.DictWriter(stream,fieldnames=['function','callees','native_callees','indirect'],delimiter='\t')
                writer.writeheader();writer.writerows(dict(function=r['function'],callees='',native_callees='',indirect='0') for r in rows)
            for index in (9,2,1):(parent/'load-objects'/f'{index}.o.gz').write_bytes(b'fixture only')
            selected=select(parent,{r['function'] for r in rows},1)
            self.assertEqual(list(selected),[2])
            selected[2]['compiled']=False
            self.assertTrue(select(parent,{'first'},1)[2]['compiled'])


if __name__=='__main__':unittest.main()
