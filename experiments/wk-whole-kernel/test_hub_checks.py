import unittest
from unittest.mock import patch
import hub_checks
from pathlib import Path
import tempfile
import json,gzip


class HubChecks(unittest.TestCase):
    def test_only_hubs_and_real_reachable_definitions_are_selected(self):
        root=next(iter(hub_checks.HUBS))
        graph={root:dict(callees='real_callee,missing_binding'),
               'real_callee':dict(callees=root),
               'unrelated':dict(callees='another_unrelated')}
        self.assertEqual(hub_checks.source_closure(graph),{root,'real_callee'})

    def test_all_pushed_revisions_survive_a_long_running_check(self):
        with patch.object(hub_checks,'git',return_value='third\nsecond\nsecond\nfirst\nolder'):
            self.assertEqual(hub_checks.pushed_events('first'),['second','third'])

    def test_rule_pushes_include_shared_headers_but_skip_report_only_pushes(self):
        paths='docs/report.md\ntools/componentizer/plan/asm_user_window.h\nexperiments/wk-whole-kernel/hubs.json\nexperiments/wk-whole-kernel/pipeline.py'
        with patch.object(hub_checks,'git',return_value=paths):
            self.assertEqual(hub_checks.rule_change('before','after'),[
                'tools/componentizer/plan/asm_user_window.h','experiments/wk-whole-kernel/pipeline.py'])

    def test_helper_that_never_starts_is_not_an_admitted_closure_body(self):
        checks=[dict(function='root',verdict='admitted')]
        self.assertEqual(hub_checks.missing_global_checks({'root','real_helper'},checks),['real_helper'])
        checks.append(dict(function='real_helper',verdict='admitted'))
        self.assertEqual(hub_checks.missing_global_checks({'root','real_helper'},checks),[])

    def test_guest_follow_waits_for_new_full_preparation_context(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);old=root/'results/wk-20261011T210138Z';new=root/'results/wk-20261011T235356Z'
            old.mkdir(parents=True);new.mkdir()
            (old/'identity.json.gz').touch();(old/'prepared-image.json.gz').touch();(new/'identity.json.gz').touch()
            with patch.object(hub_checks,'ROOT',root):
                self.assertEqual(hub_checks.latest_prepared_parent(old),old)
                (new/'prepared-image.json.gz').touch()
                self.assertEqual(hub_checks.latest_prepared_parent(old),new)

    def test_scoped_manifests_leave_full_completed_quota_intact(self):
        from cache import Cache
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);cache=Cache(root/'results/wk-cache',root/'results/wk-hubs-third')
            self.addCleanup(cache.close)
            manifests=cache.root/'manifests';manifests.mkdir(exist_ok=True)
            names=['wk-full-first','wk-full-second','wk-hubs-first','wk-hubs-second','wk-hubs-third']
            # Reproduce the original quota bug using the actual cache pruner.
            for n,name in enumerate(names):
                hub_checks.packed(manifests/(name+'.json.gz'),dict(complete=True,observed_unix=n,records=[],blobs=[],run=str(root/'results'/name)))
            cache.lease.close();cache.prune()
            self.assertFalse((manifests/'wk-full-first.json.gz').exists())
            self.assertFalse((manifests/'wk-full-second.json.gz').exists())
            for n,name in enumerate(names):
                hub=name.startswith('wk-hubs-')
                data=dict(complete=not hub,observed_unix=n,records=[],blobs=[],run=str(root/'results'/name))
                if hub:data['scoped_complete']=True
                hub_checks.packed(manifests/(name+'.json.gz'),data)
            with patch.object(hub_checks,'ROOT',root):hub_checks.retain_scope_manifests(root/'results/wk-hubs-third')
            cache.prune()
            self.assertTrue((manifests/'wk-full-first.json.gz').exists())
            self.assertTrue((manifests/'wk-full-second.json.gz').exists())
            self.assertFalse((manifests/'wk-hubs-first.json.gz').exists())
            self.assertTrue((manifests/'wk-hubs-second.json.gz').exists())
