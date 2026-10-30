"""Exercise the outcome boundary with real LLVM and real subprocess failures."""
import json
import subprocess

import pytest

from runtime.link.pipeline import BackendFailure, PipelineBug, run


def test_backend_is_the_only_command_native_outcome(tmp_path):
    from tests.toolchain import build
    source = tmp_path/'source.c'
    source.write_text('long body(long x) { __asm__ volatile("invalid_bpf_opcode"); return x; }')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-emit-llvm', '-O1', '-c', source, '-o', ir], check=True)
    command = [build('whole_kernel/bpf_codegen.cpp'), '-mtriple=bpf', '-filetype=obj', ir, '-o', tmp_path/'body.o']
    with pytest.raises(BackendFailure) as caught:
        run(tmp_path, 'codegen', command, backend=True)
    assert caught.value.returncode > 0
    assert 'invalid' in (tmp_path/'codegen.log').read_text()
    assert not list(tmp_path.glob('*.pipeline-bug.json'))
    # The same nonzero subprocess result in preparation is a raised bug.
    with pytest.raises(PipelineBug) as caught:
        run(tmp_path, 'lower', command)
    assert isinstance(caught.value.__cause__, subprocess.CalledProcessError)
    assert json.loads((tmp_path/'lower.pipeline-bug.json').read_text())['outcome'] == 'pipeline_bug'


def test_missing_backend_is_a_pipeline_bug(tmp_path):
    with pytest.raises(PipelineBug) as caught:
        run(tmp_path, 'codegen', [tmp_path/'missing-llc'], backend=True)
    assert isinstance(caught.value.__cause__, FileNotFoundError)
    record = json.loads((tmp_path/'codegen.pipeline-bug.json').read_text())
    assert record['error'] == 'FileNotFoundError'


@pytest.mark.parametrize('failure', ['timeout', 'signal'])
def test_failed_emission_cannot_publish_partial_or_damage_previous_object(tmp_path, failure):
    from runtime.link.pipeline import emit
    previous = tmp_path/'previous.o'
    previous.write_bytes(b'previous successful emission')
    output = tmp_path/'new.o'
    output.hardlink_to(previous)
    backend = tmp_path/'backend'
    backend.write_text('#!/bin/sh\nprintf partial > "$7"\n' +
                       ('exit 124\n' if failure == 'timeout' else 'kill -TERM $$\n'))
    backend.chmod(0o755)
    with pytest.raises(PipelineBug):
        emit(tmp_path, tmp_path/'source.bc', output, codegen=backend)
    assert previous.read_bytes() == b'previous successful emission'
    assert not output.exists()
    assert (tmp_path/'codegen.pipeline-bug.json').is_file()


def test_backend_input_failure_is_a_pipeline_bug(tmp_path):
    with pytest.raises(PipelineBug) as caught:
        run(tmp_path, 'codegen', ['llc-18', '-mtriple=bpf', '-filetype=obj',
            tmp_path/'missing.bc', '-o', tmp_path/'body.o'], backend=True)
    assert isinstance(caught.value.__cause__, subprocess.CalledProcessError)
    assert caught.value.__cause__.returncode == 1
    assert 'No such file' in (tmp_path/'codegen.log').read_text()
