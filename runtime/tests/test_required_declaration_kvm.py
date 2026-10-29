"""Retained source requirements compose across separately compiled members."""
import pytest
from runtime.tests import test_required_call_kvm as controls

@pytest.mark.guest
def test_required_declaration(request,tmp_path,monkeypatch):
    monkeypatch.setenv('BPF_REQUIRED_EXTRACTED','1')
    controls.test_required_call(request,tmp_path)
