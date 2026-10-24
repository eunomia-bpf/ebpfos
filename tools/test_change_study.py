"""Real Git/Clang controls for stable-patch projection onto an image."""
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from tools.change_study import Study


class ReplayTest(unittest.TestCase):
    def fixture(self, root, value):
        history = root / 'history'; history.mkdir()
        def git(*args):
            return subprocess.check_output(['git', '-C', history, '-c', 'user.name=Study test',
                '-c', 'user.email=study@example.invalid', *args], stderr=subprocess.DEVNULL).decode().strip()
        git('init', '-q', '-b', 'main')
        text = lambda n: 'int value(void) { return '+str(n)+'; }\nconst char *origin(void) { return __FILE__; }\n'
        (history / 'unit.c').write_text(text(1));git('add','unit.c');git('commit','-qm','before')
        parent=git('rev-parse','HEAD')
        (history / 'unit.c').write_text(text(2));git('commit','-qam','after')
        commit=git('rev-parse','HEAD')
        source=root/'sdk/source';source.mkdir(parents=True);(root/'sdk/image').mkdir()
        (source/'unit.c').write_text(text(value))
        config=root/'config.json';config.write_text(json.dumps(dict(kernel_build=str(root/'sdk/image'),history=str(history))))
        study=Study(SimpleNamespace(config=config,work=root/'work',out=root/'out',report=root/'report',jobs=1))
        candidate=dict(commit=commit,parent=parent,members=[dict(path='unit.c',seeds=['value'],recipe='unused')],header_changes=[])
        return study,candidate,text

    def test_forward_changes_content_and_preserves_logical_filename(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);study,candidate,text=self.fixture(root,1);result=study.replay(candidate)
            self.assertEqual(result['mode'],'forward')
            self.assertEqual((study.source/'unit.c').read_text(),text(1))
            output=root/'new.ll'
            subprocess.run(['clang-18','-ivfsoverlay',result['new_overlay'],'-O1','-S','-emit-llvm',
                '-c',study.source/'unit.c','-o',output],capture_output=True,check=True)
            code=output.read_text();self.assertIn('ret i32 2',code)
            self.assertIn(str(study.source/'unit.c'),code)
            self.assertNotIn(str(result['new']/'unit.c'),code)

    def test_reverse_reconstructs_before_without_changing_the_image(self):
        with tempfile.TemporaryDirectory()as directory:
            study,candidate,text=self.fixture(Path(directory),2);result=study.replay(candidate)
            self.assertEqual(result['mode'],'reverse')
            self.assertEqual((result['old']/'unit.c').read_text(),text(1))
            self.assertEqual((result['new']/'unit.c').read_text(),text(2))
            self.assertEqual((study.source/'unit.c').read_text(),text(2))

    def test_unappliable_fix_never_becomes_an_unchanged_compilation(self):
        with tempfile.TemporaryDirectory()as directory:
            study,candidate,text=self.fixture(Path(directory),9)
            study.command=lambda *args,**kwargs: self.fail('unappliable fix must not invoke the compiler')
            row=study.frontend(candidate)
            self.assertEqual(row['applicability'],'refused')
            self.assertIn('does not apply',row['functions'][0]['source_error'])
            self.assertEqual((study.source/'unit.c').read_text(),text(9))


if __name__=='__main__':unittest.main()
