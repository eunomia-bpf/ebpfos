"""Host-only controls for joining independently audited guest arms."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import evidence
import kernel_comparison as comparison
import run


class KernelComparison(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.stock = Path(self.temporary.name)/'stock'
        self.l1 = Path(self.temporary.name)/'l1'
        for folder in (self.stock, self.l1):
            folder.mkdir()
            identity = dict(kernel_build=None if folder == self.stock else '/l1',
                compiler={'loader':'same','types.so':'same'}, lowering_stages=['same'],
                measurement_protocol={'verifier_log_level':2},
                input={'linked-ir.bc':'source','source_btf':'source-types','p-source-table.tsv':'source-table',
                       'image.bzImage':folder.name+'-image','vmlinux.btf':folder.name+'-btf'})
            self.write(folder,'identity.json.gz',identity)
            self.write(folder,'whole-run-audit.json.gz',{'host_fixture':True})
        # A named body can admit despite a failing enclosing load. Do not
        # substitute rc or dependency closure for its own-body admission.
        self.records = [dict(function='a', compiled=True, admitted=True,
                             closure_complete=False, own_body_verdict='admitted',rc=-1),
                        dict(function='b', compiled=True, admitted=False,
                             closure_complete=False, own_body_verdict='not_checked'),
                        dict(function='c', compiled=False, admitted=False,
                             closure_complete=False, own_body_verdict='not_compiled')]
        self.table(self.stock,self.records)
        changed = [dict(row) for row in self.records]
        changed[1].update(admitted=True, closure_complete=True,own_body_verdict='admitted')
        self.table(self.l1,changed)

    def write(self, folder, name, value):
        run.packed(folder/name,json.dumps(value).encode())

    def table(self, folder, records):
        run.packed(folder/'per-function.jsonl.gz',
            ''.join(json.dumps(row)+'\n' for row in records).encode())
        self.write(folder,'summary.json.gz',dict(diagnostic=False,
            **{metric:sum(row[metric] for row in records) for metric in comparison.METRICS}))

    def test_named_gains_and_unmeasured_statuses_survive_join(self):
        result, joined = comparison.compare(self.stock,self.l1)
        self.assertEqual(result['stock_counts'],dict(compiled=2,admitted=1,closure_complete=0))
        self.assertEqual(result['l1_counts'],dict(compiled=2,admitted=2,closure_complete=1))
        self.assertEqual(result['changes']['admitted'],dict(net=1,gained=['b'],lost=[]))
        self.assertEqual(joined[0]['stock']['own_body_verdict'],'admitted')
        self.assertEqual(joined[1]['stock']['own_body_verdict'],'not_checked')
        self.assertEqual(joined[2]['l1']['own_body_verdict'],'not_compiled')

    def test_compiler_change_cannot_be_reported_as_kernel_delta(self):
        identity=comparison.read(self.l1,'identity.json.gz')
        identity['compiler']['types.so']='changed'
        self.write(self.l1,'identity.json.gz',identity)
        with self.assertRaisesRegex(ValueError,'freeze compiler'):
            comparison.compare(self.stock,self.l1)

    def test_missing_function_cannot_be_hidden_by_matching_counts(self):
        self.table(self.l1,[dict(row,function='replacement') if row['function']=='c' else row
                            for row in self.records])
        with self.assertRaisesRegex(ValueError,'coverage'):
            comparison.compare(self.stock,self.l1)

    def test_inconsistent_summary_is_rejected(self):
        summary=comparison.read(self.l1,'summary.json.gz');summary['admitted']=0
        self.write(self.l1,'summary.json.gz',summary)
        with self.assertRaisesRegex(ValueError,'disagrees'):
            comparison.compare(self.stock,self.l1)

    def test_configuration_comparison_ignores_order_and_unset_spelling(self):
        a=self.stock/'config';b=self.l1/'config'
        a.write_text('CONFIG_BPF=y\n# CONFIG_X is not set\nCONFIG_PAHOLE_VERSION=131\n')
        b.write_text('CONFIG_PAHOLE_VERSION=125\nCONFIG_BPF=y\n')
        self.assertEqual(comparison.configuration_delta(a,b),
            {'CONFIG_PAHOLE_VERSION':dict(stock='131',l1='125')})

    def test_publication_preserves_cause_rows_and_extracts_both_arms(self):
        status=('# Whole-image batch\n\nLast completed run.\n\n'
                'First full run on this IR/BTF/guest image; no comparable prior delta.\n\n'
                '| Normalized cause | Functions |\n|---|---:|\n'
                '| dependency not compiled | 1 |\n| codegen: unimplemented opcode | 1 |\n')
        run.packed(self.l1/'STATUS.md.gz',status.encode())
        result=comparison.publish(self.stock,self.l1,SimpleNamespace(packed=run.packed,HERE=self.l1))
        text=(self.l1/'STATUS.md').read_text()
        self.assertIn('**2/1/0 → 2/2/1**',text)
        self.assertIn('| dependency not compiled | 1 |',text)
        self.assertIn('| codegen: unimplemented opcode | 1 |',text)
        self.assertNotIn('no comparable prior delta',text)
        summary=dict(comparison.read(self.l1,'summary.json.gz'),denominator=3,measured=3)
        analysis,csv=evidence.render('host-fixture',{'summary.json.gz':summary,
            'identity.json.gz':comparison.read(self.l1,'identity.json.gz'),
            'kernel-comparison.json.gz':result})
        self.assertIn('not an isolated typed-store-rule gain',analysis)
        self.assertIn('stock kernel comparison,admitted,1',csv)
        self.assertIn('l1 kernel comparison,admitted,2',csv)
        self.assertIn('L1 gained admitted,b,1',csv)
        self.assertLess(len(csv.encode()),1_000_000)

    def test_paired_publication_replaces_context_delta_without_growing_page(self):
        status=('# Whole-image batch\n\nLast completed run.\n\n'
                'Compiler/image-context delta versus `previous`: host fixture.\n\n'
                '| Normalized cause | Functions |\n|---|---:|\n'
                '| dependency not compiled | 1 |\n')
        run.packed(self.l1/'STATUS.md.gz',status.encode())
        comparison.publish(self.stock,self.l1,SimpleNamespace(packed=run.packed,HERE=self.l1))
        text=(self.l1/'STATUS.md').read_text()
        self.assertNotIn('Compiler/image-context delta versus ',text)
        self.assertIn('Stock/L1 comparison',text)
        self.assertEqual(len(text.splitlines()),len(status.splitlines()))


if __name__ == '__main__':unittest.main()
