"""Native agreement and zero child exit must not hide a failed inner link."""
import gzip,json,tempfile,unittest
from pathlib import Path
from runtime.link.nested_sessions import stage_nested_sessions
from runtime.link.pipeline import check_plan

class NestedSessions(unittest.TestCase):
    def fixture(self,expected=False):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);root=Path(temporary.name)
        def packed(path,data):
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
        for arm in ['native','compiled']:
            packed(root/arm/'launch.rc.gz',b'0\n');packed(root/arm/'output.csv.gz',b'checks,errors\n1,0\n')
        command=dict(op='link',functions=['f'],require_all=True)
        if expected:command['expect_errno']=-125
        source=root/'commands';source.write_text(json.dumps(command)+'\n')
        reply=dict(op='link',errno=-125,active=[],bindings=[],functions=[dict(function='f',errno=-125,applied=False)],recovery_pending=False,recovery_errno=0)
        packed(root/'compiled/inner.jsonl.gz',json.dumps(reply).encode()+b'\n')
        plan=dict(nested_sessions=[dict(commands='commands',results='inner.jsonl',scope='global')],compare=[dict(native='output.csv',compiled='output.csv')])
        stage_nested_sessions(plan,{'commands':source},root)
        return root,source,plan
    def test_matching_native_output_does_not_hide_inner_failure(self):
        root,source,plan=self.fixture()
        with self.assertRaisesRegex(RuntimeError,'nested session 0: named transition failed'):check_plan(plan,root)
        self.assertFalse((root/'differential.json.gz').exists())
        self.assertFalse((root/'nested-0-transactions.json.gz').exists())
    def test_declared_refusal_remains_valid(self):
        root,source,plan=self.fixture(expected=True);check_plan(plan,root)
        self.assertTrue((root/'nested-0-transactions.json.gz').exists())
    def test_replay_uses_staged_requests(self):
        root,source,plan=self.fixture();source.write_text(json.dumps(dict(op='link',expect_errno=-125))+'\n')
        with self.assertRaisesRegex(RuntimeError,'named transition failed'):check_plan(plan,root)
        source.unlink()
        with self.assertRaisesRegex(RuntimeError,'named transition failed'):check_plan(plan,root)
    def test_missing_reply_is_failure(self):
        root,source,plan=self.fixture(expected=True);(root/'compiled/inner.jsonl.gz').write_bytes(gzip.compress(b''))
        with self.assertRaisesRegex(RuntimeError,'missing named command reply'):check_plan(plan,root)
    def test_missing_output_is_failure(self):
        root,source,plan=self.fixture(expected=True);(root/'compiled/inner.jsonl.gz').unlink()
        with self.assertRaises(FileNotFoundError):check_plan(plan,root)

if __name__=='__main__':unittest.main()
