"""Forward checked source BTF preconditions without optimizer assumptions."""
import pytest
from runtime.tests import test_required_call_kvm as controls

@pytest.mark.guest
def test_required_explicit(request,tmp_path,monkeypatch):
    monkeypatch.setenv('BPF_REQUIRED_EXPLICIT','1')
    controls.test_required_call(request,tmp_path)
