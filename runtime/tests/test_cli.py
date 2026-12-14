"""Host checks of real bundle downloads and image-size catalog streaming."""
import gzip
import io
import json
import os
from pathlib import Path
import tarfile

import pytest

from runtime.cli import main
from runtime.link.components import iter_components


def archive(path, *, wrong_size=False, escape=False):
    payload = b'component bundle bytes'
    manifest = dict(paths=dict(library='libcomponent.so'), files={
        'libcomponent.so':dict(size=len(payload))})
    with tarfile.open(path, 'w:gz') as target:
        for name, data in [('manifest.json',json.dumps(manifest).encode()),
                           ('../escape' if escape else 'libcomponent.so', payload+b'!' if wrong_size else payload)]:
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            target.addfile(entry, io.BytesIO(data))


def test_fetch_downloads_local_release(tmp_path):
    source = tmp_path/'release.tar.gz'
    archive(source)
    destination = tmp_path/'bundle'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 0
    assert (destination/'libcomponent.so').read_bytes() == b'component bundle bytes'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 1
    assert (destination/'libcomponent.so').read_bytes() == b'component bundle bytes'


@pytest.mark.parametrize('kind',['wrong_size','escape'])
def test_fetch_preserves_destination_boundary(tmp_path,kind):
    source = tmp_path/'release.tar.gz'
    archive(source, **{kind:True})
    destination = tmp_path/'bundle'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 1
    assert not destination.exists()
    assert not (tmp_path/'escape').exists()


def test_catalog_streaming_keeps_whole_components(tmp_path, capsys, monkeypatch):
    # Include several chunks without a closing brace, then a quoted brace
    # and a nested object before the end of the first component.
    rows = [dict(id='one', members=['left','right'], entry_points=['left'],
                 source='x'*300000+'}"'+'y'*90000, detail=dict(line=1), tail='z'*90000),
            dict(id='two',members=['third'],entry_points=['third'],source='braces ] } and quote \"')]
    path = tmp_path/'catalog.json.gz'
    path.write_bytes(gzip.compress(json.dumps(dict(image='frozen',components=rows)).encode()))
    assert list(iter_components(path)) == rows
    # Stop before decoding the next row, even when the first crosses a read boundary.
    partial = tmp_path/'partial.json'
    partial.write_text('{"components":['+json.dumps(rows[0])+',')
    assert main(['list', '--catalog', str(partial), '--limit', '1']) == 0
    assert json.loads(capsys.readouterr().out) == rows[:1]
    assert main(['list', '--catalog', str(partial), '--limit', '1', '--summary']) == 0
    assert json.loads(capsys.readouterr().out) == [dict(id='one', entry_points=['left'])]
    partial.write_text('{"components":['+json.dumps(rows[0])[:-1])
    with pytest.raises(json.JSONDecodeError):
        next(iter_components(partial))
    assert main(['list', '--catalog', str(path), '--entry', 'right']) == 0
    assert json.loads(capsys.readouterr().out) == []  # private member
    for flags in (['--summary'], ['--limit', '1'], ['--catalog', str(path), '--limit', '0'],
                  ['--catalog', str(path), '--offset', '-1']):
        assert main(['list', *flags]) == 1
        assert not capsys.readouterr().out
    # A selected component is sufficient for another edit, even without a full catalog.
    previous = tmp_path/'previous'
    previous.mkdir()
    (previous/'component.json').write_text(json.dumps(rows[0]))
    assert main(['list', '--catalog', str(previous)]) == 0
    assert json.loads(capsys.readouterr().out) == rows[:1]
    (tmp_path/'manifest.json').write_text('{"paths": {}}')
    source = tmp_path/'edit.c'
    source.touch()
    args = ['--bundle', str(tmp_path), 'component', 'build']
    # Reading past the first row of partial would fail. Path errors should
    # surface before the build scans the catalog for a unique match.
    target = [*args, str(source)+':left', '--catalog', str(partial)]
    assert main([*target, '--out', str(previous)]) == 1
    assert 'Use --out with a new directory' in capsys.readouterr().err
    # A missing build input must leave the requested output available for a retry.
    out = tmp_path/'next'
    build = [*target, '--out', str(out)]
    assert main([*build, '--component', '']) == 1
    assert '--component' in capsys.readouterr().err
    assert not out.exists()
    assert main(build) == 1
    assert 'bundle has no btf asset' in capsys.readouterr().err
    assert not out.exists()
    btf = tmp_path/'target.btf'
    call = dict(name='component_build', arguments=dict(target=str(source)+':left',
                catalog=str(partial), btf=str(btf), out=str(out)))
    invalid = [dict(btf=[]), dict(btf=None), dict(btf=['one', 'two']), dict(target=42),
               dict(catalog=[]), dict(component=None), dict(out=['one', 'two']),
               dict(cflag='-g'), dict(cflag=['-g', None])]
    requests = [dict(jsonrpc='2.0', id=i, method='tools/call', params=dict(call, arguments=call['arguments'] | values))
                for i, values in enumerate([*invalid, {}])]
    *errors, reply = serve(tmp_path, *requests)
    for error, values in zip(errors, invalid, strict=True):
        assert error['error']['code'] == -32602
        assert next(iter(values)) in error['error']['message']
    failure = reply['result']['structuredContent']
    assert reply['result']['isError'] and failure['returncode'] == 1 and failure['result'] is None
    assert '--btf' in failure['log'] and str(btf) in failure['log']
    assert not out.exists()

    # No default BTF is needed when the caller supplies the target file.
    btf.touch()
    # Simulate denied reads even when the host suite runs as root.
    real_open = Path.open
    for denied in (source, btf):
        def read_input(path, *args, **kwargs):
            if path == denied:
                raise PermissionError(f'Permission denied: {path}')
            return real_open(path, *args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(Path, 'open', read_input)
            assert main([*build, '--btf', str(btf)]) == 1
        assert f'Permission denied: {denied}' in capsys.readouterr().err
        assert not out.exists()

    paths = {key: key for key in ('driver', 'packager', 'codegen')}
    (tmp_path/'manifest.json').write_text(json.dumps(dict(paths=paths)))
    for name in paths:
        assert main([*build, '--btf', str(btf)]) == 1
        assert 'missing bundle member: '+name in capsys.readouterr().err
        assert not out.exists()
        (tmp_path/name).touch(mode=0o755)
    assert main([*build, '--btf', str(btf), '--clang', str(tmp_path/'absent-clang')]) == 1
    assert 'absent-clang' in capsys.readouterr().err
    assert not out.exists()
    # A nested output is reserved only after selection. Stop at the compiler
    # and check that a retry cannot reuse the failed build's directory.
    nested = tmp_path/'edits'/'round 1'/'next.component'
    edit = [*args, str(source)+':left', '--catalog', str(previous), '--btf', str(btf),
            '--clang', 'false', '--opt', str(tmp_path/'driver'), '--out', str(nested)]
    assert main([*edit, '--component', 'missing']) == 1
    assert not (tmp_path/'edits').exists()
    assert main(edit) == 1
    assert json.loads((nested/'component.json').read_text()) == rows[0]
    assert main(edit) == 1
    assert 'Use --out with a new directory' in capsys.readouterr().err

    # With all paths available, selection still diagnoses a private member.
    tool = str(tmp_path/'driver')
    options = ['--btf', str(btf), '--clang', tool, '--opt', tool, '--out', str(out)]
    assert main([*args, str(source)+':right', '--catalog', str(previous), *options]) == 1
    assert 'private member of one' in capsys.readouterr().err
    assert not out.exists()
    assert json.loads((previous/'component.json').read_text()) == rows[0]

    saved = [*args, str(source)+':left', '--catalog', str(previous), *options]
    assert main([*saved, '--component', 'stale']) == 1
    message = capsys.readouterr().err
    assert 'stale' in message and str(previous) in message and '--component one' in message
    assert main([*args, str(source)+':absent', '--catalog', str(previous), *options]) == 1
    assert f'absent not found in {previous}' in capsys.readouterr().err
    assert main([*args, str(source)+':left', '--catalog', str(path), '--component', 'two', *options]) == 1
    assert 'left is outside the selected component two' in capsys.readouterr().err
    ambiguous = tmp_path/'ambiguous.json'
    ambiguous.write_text(json.dumps(dict(components=[dict(rows[0], id=f'owner{i}') for i in range(7)])))
    assert main([*args, str(source)+':left', '--catalog', str(ambiguous), *options]) == 1
    message = capsys.readouterr().err
    assert 'left selects 7 components' in message and 'owner4' in message and 'owner5' not in message
    # A stale ID must not recommend the first of several entries or private owners.
    for function in ('left', 'right'):
        assert main([*args, f'{source}:{function}', '--catalog', str(ambiguous),
                     '--component', 'stale', *options]) == 1
        message = capsys.readouterr().err
        assert 'stale' in message and '--component: owner0, owner1, owner2, owner3, owner4' in message
        assert 'owner5' not in message
    assert not out.exists()

    # Another writer takes the name after the early lookup, before mkdir.
    def contended_rows(catalog):
        out.mkdir()
        (out/'component.json').write_text('other build')
        yield from iter_components(catalog)

    monkeypatch.setattr('runtime.cli.catalog_rows', contended_rows)
    assert main([*args, str(source)+':left', '--catalog', str(path), *options]) == 1
    assert 'Use --out with a new directory' in capsys.readouterr().err
    assert (out/'component.json').read_text() == 'other build'


def image_plan(tmp_path):
    plan = tmp_path/'plan'
    plan.mkdir()
    (plan/'object-0_0.o').write_bytes(gzip.compress(b'elf'))
    (plan/'frames-0_0.tsv').write_text('')
    (plan/'shard-000.tsv').write_text('object-0_0.o\tf\tf\tverified\tframes-0_0.tsv\n')
    (plan/'plan.json').write_text(json.dumps(dict(definitions=1, shards=[dict(plan='shard-000.tsv', definitions=1)])))
    bundle = tmp_path/'bundle'
    bundle.mkdir()
    for name in ('native.bzImage', 'rootfs.tar.gz'):
        (bundle/name).write_bytes(b'x')
    (bundle/'manifest.json').write_text(json.dumps(dict(rootfs_format='tar',
        paths=dict(native='native.bzImage', rootfs='rootfs.tar.gz'), files={})))
    return plan, bundle


def test_publish_image_dry_run_checks_the_plan_on_the_host(tmp_path, capsys):
    plan, bundle = image_plan(tmp_path)
    arguments = ['--bundle', str(bundle), 'vm', '--image', 'native', '--publish-image', str(plan), '--dry-run']
    assert main(arguments) == 0
    assert json.loads(capsys.readouterr().out)['members'] == 2
    custom = ['--bundle', str(bundle), 'vm', '--current-cli', '--publish-image', str(plan),
              '--dry-run', '--kernel-image']
    assert main([*custom, str(bundle/'native.bzImage')]) == 0
    library = tmp_path/'libcomponent.so'
    assert main([*custom, str(bundle/'native.bzImage'), '--library', str(library)]) == 1
    assert str(library) in capsys.readouterr().err
    library.touch()
    assert main([*custom, str(bundle/'native.bzImage'), '--library', str(library)]) == 0
    assert main([*custom, str(bundle/'absent')]) == 1
    with pytest.raises(SystemExit):
        main([*custom, str(bundle/'native.bzImage'), '--image', 'native'])
    (plan/'object-0_0.o').unlink()
    assert main(arguments) == 1


def serve(bundle, *requests):
    import select, subprocess, sys
    installed = os.environ.get('EBPFOS_TEST_CLI')
    command = [installed] if installed else [
        sys.executable, '-c', 'import sys\nfrom runtime.cli import main\nsys.exit(main())']
    command += ['--bundle', str(bundle), 'mcp', '--state', str(bundle.parent/'state')]
    replies = []
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                          cwd=bundle.parent if installed else Path(__file__).resolve().parents[2]) as server:
        for request in requests:
            line = request if isinstance(request, str) else json.dumps(request)
            server.stdin.write(line+'\n')
            server.stdin.flush()
            if isinstance(request, dict) and 'id' not in request:
                continue  # notification
            assert select.select([server.stdout], [], [], 5)[0], f'no reply to {line}'
            replies.append(json.loads(server.stdout.readline()))
        assert not server.communicate(timeout=5)[0]
    assert server.returncode == 0
    return replies


def test_mcp_tools_return_the_subcommand_json(tmp_path):
    source = tmp_path/'release.tar.gz'
    archive(source)
    destination = tmp_path/'bundle'
    call = dict(name='fetch', arguments=dict(url=source.as_uri()))
    replies = serve(destination,
        dict(jsonrpc='2.0', id=1, method='initialize', params=dict(protocolVersion='2025-06-18')),
        dict(jsonrpc='2.0', method='notifications/initialized'),
        dict(jsonrpc='2.0', id=2, method='tools/list'),
        dict(jsonrpc='2.0', id=3, method='tools/call', params=call),
        dict(jsonrpc='2.0', id=4, method='tools/call', params=call),
        dict(jsonrpc='2.0', id=5, method='tools/call', params=dict(name='vm', arguments={})),
        dict(jsonrpc='2.0', id=6, method='tools/call', params=dict(name=['fetch'])),
        [1], '{', dict(jsonrpc='2.0', id=7, method='ping'))
    assert [reply['id'] for reply in replies] == [1, 2, 3, 4, 5, 6, None, None, 7]
    assert replies[7]['error']['code'] == -32700
    assert replies[8]['result'] == {}
    assert replies[0]['result']['protocolVersion'] == '2025-06-18'
    assert [tool['name'] for tool in replies[1]['result']['tools']] == [
        'fetch', 'component_build', 'publish', 'list', 'rollback']
    publish = replies[1]['result']['tools'][2]
    inputs = publish['inputSchema']['properties']
    policy = inputs['policy']
    assert policy['enum'] == ['safe', 'livepatch'] and policy['default'] == 'livepatch'
    assert inputs['scope']['enum'] == ['global', 'pid', 'cgroup', 'object']
    result = publish['outputSchema']['properties']['result']
    assert 'null' in result['type']
    fields = result['properties']
    assert fields['scope']['enum'] == inputs['scope']['enum']
    assert fields['policy']['enum'] == policy['enum']
    assert fields['rollback']['required'] == ['publication']
    assert set(fields['tier']['enum']) == {'verified', 'trusted', 'native', 'mixed', None}
    assert 'mixed' not in fields['entry_tiers']['additionalProperties']['enum']
    fetched = replies[2]['result']
    assert not fetched['isError']
    assert fetched['structuredContent']['result'] == dict(bundle=str(destination), files=1)
    assert json.loads(fetched['content'][0]['text']) == fetched['structuredContent']
    refused = replies[3]['result']
    assert refused['isError'] and refused['structuredContent']['returncode'] == 1
    assert 'bundle destination exists' in refused['structuredContent']['log']
    assert replies[4]['error']['code'] == -32602
    assert replies[5]['error']['code'] == -32602
    assert replies[6]['error']['code'] == -32600

    catalog = tmp_path/'entries.json.gz'
    rows = [dict(id=name, entry_points=entries, members=entries+['private']) for name, entries in
            [('a', ['f']), ('b', ['other']), ('c', ['f', 'g']), ('d', ['f'])]]
    catalog.write_bytes(gzip.compress(json.dumps(dict(components=rows)).encode()))
    schema = replies[1]['result']['tools'][3]['inputSchema']['properties']
    assert schema['publication']['type'] == 'string'
    assert schema['limit']['minimum'] == 1 and schema['offset']['minimum'] == 0
    assert schema['summary']['type'] == 'boolean'
    query = dict(catalog=str(catalog), entry='f', offset=1, limit=1)
    options = [dict(limit=n) for n in (None, [], True)]
    options += [dict(catalog=[]), dict(catalog=None), dict(summary='false'), dict(summary=False), dict(summary=True)]
    pages = serve(destination, *(dict(jsonrpc='2.0', id=i, method='tools/call',
                    params=dict(name='list', arguments=query | flags)) for i, flags in enumerate(options)))
    assert [r['error']['code'] for r in pages[:-2]] == [-32602] * (len(options) - 2)
    assert pages[-2]['result']['structuredContent']['result'] == [rows[2]]
    assert pages[-1]['result']['structuredContent']['result'] == [dict(id='c', entry_points=['f', 'g'])]
    saved = [tmp_path/'page.json.gz', tmp_path/'summary.json.gz']
    for path, reply in zip(saved, pages[-2:]):
        page = reply['result']['structuredContent']['result']
        path.write_bytes(gzip.compress(json.dumps(page).encode()))
    full, summary = serve(destination, *(dict(jsonrpc='2.0', id=i, method='tools/call',
                         params=dict(name='list', arguments=dict(catalog=str(path), entry='g')))
                         for i, path in enumerate(saved)))
    assert full['result']['structuredContent']['result'] == [rows[2]]
    assert summary['result']['isError'] and '--summary' in summary['result']['structuredContent']['log']

    # Only an omitted ID selects the latest publication.
    invalid = [None, [], '', dict(publication=None), dict(publication=''), dict(publication=42)]
    replies = serve(destination, *(dict(jsonrpc='2.0', id=i, method='tools/call',
                                      params=dict(name='rollback', arguments=value))
                                   for i, value in enumerate(invalid)))
    assert [r['error']['code'] for r in replies] == [-32602] * len(invalid)

    target = dict(component='hello', scope='pid', pid=7, policy='safe')
    invalid = [dict(scope=['pid', 'global']), dict(scope='other'), dict(pid=[7, 8]),
               dict(pid=True), dict(cgroup=['one', 'two']), dict(policy=['livepatch'])]
    replies = serve(destination, *(dict(jsonrpc='2.0', id=i, method='tools/call',
                                      params=dict(name='publish', arguments=target | values))
                                   for i, values in enumerate(invalid)))
    assert [r['error']['code'] for r in replies] == [-32602] * len(invalid)


def test_mcp_arguments_and_publication_receipt(tmp_path, monkeypatch, capsys):
    from unittest.mock import MagicMock
    from runtime.link import component_version
    from runtime.cli import parser, tool_arguments
    args = parser().parse_args(['--bundle', str(tmp_path), 'mcp', '--state', 's', '--pins', 'p'])
    assert tool_arguments(args, 'publish', dict(component='c', scope='pid', pid=7)) == [
        '--bundle', str(tmp_path), 'publish', '--scope=pid', '--pid=7', '--state', 's', '--pins', 'p', '--', 'c']
    assert tool_arguments(args, 'component_build', dict(target='a.c:f', component='x', btf='base.btf',
                                                       cflag=['-DA', '-DB'])) == [
        '--bundle', str(tmp_path), 'component', 'build', '--component=x', '--btf=base.btf',
        '--cflag=-DA', '--cflag=-DB', '--', 'a.c:f']
    assert tool_arguments(args, 'rollback', dict(publication='id')) == [
        '--bundle', str(tmp_path), 'rollback', '--state', 's', '--', 'id']
    cli = parser()
    publish = ['publish', 'c', '--scope', 'global']
    assert cli.parse_args(publish).policy == 'livepatch'
    for name in ('safe', 'livepatch'):
        assert cli.parse_args([*publish, '--'+name]).policy == name
        assert cli.parse_args([*publish, '--policy', name]).policy == name
    for flags in (['--safe', '--livepatch'], ['--livepatch', '--safe'],
                  ['--policy', 'livepatch', '--safe'], ['--livepatch', '--policy=safe']):
        with pytest.raises(SystemExit) as error:
            cli.parse_args([*publish, *flags])
        assert error.value.code == 2
    for name, values in [('publish', dict(component='c', scope='global')), ('component_build', dict(target='a.c:f')),
                         ('rollback', {}), ('list', dict(catalog='k')), ('fetch', dict(url='u'))]:
        parser().parse_args(tool_arguments(args, name, values))
    with pytest.raises(ValueError):
        tool_arguments(args, 'list', dict(scope='global'))
    for invalid in ('other', None, [], ['safe', 'livepatch']):
        with pytest.raises(ValueError, match='policy'):
            tool_arguments(args, 'publish', dict(component='c', scope='global', policy=invalid))

    args.state, args.pins = tmp_path/'state', tmp_path/'pins'
    paths = dict(component=str(tmp_path), library=str(tmp_path/'lib.so'))
    component = dict(id='pair', entry_points=['f', 'g'])
    (tmp_path/'component.json').write_text(json.dumps(component))
    ctor = MagicMock()
    monkeypatch.setattr(component_version, 'ComponentVersion', ctor)
    version = ctor.return_value.__enter__.return_value
    version.component = component
    links = MagicMock()
    monkeypatch.setattr(component_version, 'ComponentLink', links)
    link = links.open.return_value.__enter__.return_value
    link.info.return_value = dict(detached=False)

    def call(name, **values):
        assert main(tool_arguments(args, name, values)) == 0
        return json.loads(capsys.readouterr().out)

    # The optional cgroup on object publications also survives a client changing directories.
    with monkeypatch.context() as publisher:
        publisher.chdir(tmp_path)
        publisher.setattr(args, 'pins', Path('pins'))
        receipt = call('publish', **paths, scope='object', cgroup='leaf')
    assert receipt['cgroup'] == str(tmp_path/'leaf')
    assert receipt['pin'] == str(tmp_path/'pins'/receipt['id'])
    peer = call('publish', **paths, scope='pid', pid=7)
    assert {row['id'] for row in call('list')} == {peer['id'], receipt['id']}
    links.open.reset_mock()
    assert call('list', **receipt['rollback']) == [dict(receipt, kernel=dict(detached=False))]
    links.open.assert_called_once_with(receipt['pin'], library=receipt['library'])
    assert call('list', publication='*') == []
    with pytest.raises(SystemExit):
        cli.parse_args(['list', '--publication', receipt['id'], '--catalog', 'catalog.json'])
    assert call('rollback', **receipt['rollback']) == dict(rolled_back=receipt['id'])
    assert call('list', **receipt['rollback']) == []
    assert call('list') == [dict(peer, kernel=dict(detached=False))]
    assert call('rollback') == dict(rolled_back=peer['id'])

    for options, reported, expected in [
        (dict(policy='safe'), ['verified', 'verified'], 'verified'),
        (dict(policy='livepatch'), ['trusted', 'trusted'], 'trusted'),
        ({}, ['verified', 'native'], 'mixed'),
        ({}, ['verified', None], None),
    ]:
        version.programs.return_value = [dict(member=name, tier=tier)
                                         for name, tier in zip(component['entry_points'], reported)]
        receipt = call('publish', **paths, scope='pid', pid=42, **options)
        assert version.load.call_args.kwargs['logs'] == tmp_path/'verifier'/receipt['id']
        assert receipt['entry_tiers'] == dict(zip(component['entry_points'], reported))
        assert receipt['policy'] == ctor.call_args.kwargs['policy'] == options.get('policy', 'livepatch')
        assert receipt['tier'] == expected
        assert receipt['scope'] == 'pid' and receipt['pid'] == 42
        assert call('list') == [dict(receipt, kernel=dict(detached=False))]
        assert receipt['rollback'] == dict(publication=receipt['id'])
        assert call('rollback', **receipt['rollback']) == dict(rolled_back=receipt['id'])
        assert call('list') == []

    version.load.side_effect = PermissionError(13, 'Permission denied')
    refused = dict(paths, scope='global', policy='safe')
    assert main(tool_arguments(args, 'publish', refused)) == 1
    logs = version.load.call_args.kwargs['logs']
    failure = capsys.readouterr()
    assert not failure.out and '[Errno 13] Permission denied' in failure.err
    assert logs.is_dir() and logs.parent == tmp_path/'verifier' and str(logs) in failure.err
    assert call('list') == []
