import json

from runtime.link import image_rebuild


def test_rebuild_repairs_every_native_holder_and_keeps_other_components(monkeypatch, tmp_path):
    previous = tmp_path/'previous'
    previous.mkdir()
    components = [dict(id=name, members=[name, 'shared'], entry_points=[name])
                  for name in ['a', 'b', 'other', 'ready']]
    (previous/'catalog.json').write_text(json.dumps({'components': components}))
    (previous/'entries.json').write_text(json.dumps([dict(component_id='ready', target='ready')]))
    (previous/'native.json').write_text(json.dumps([
        dict(component=name, members=[name, 'shared'], reason='source extraction refused component')
        for name in ['a', 'b', 'other']]))
    (previous/'extract.log').write_text(
        'COMPONENT 0 a\nprivate source parameters: scalar\n'
        'COMPONENT 1 b\nprivate source parameters: pointer\n'
        'COMPONENT 2 other\nunavailable native import\n')

    def compile_components(catalog, source, out, **options):
        assert {c['id'] for c in catalog.list()} == {'a', 'b'}
        assert source == 'unchanged.bc'
        out.mkdir(parents=True)
        (out/'extract.log').write_text('COMPONENT 0 a\nCOMPONENT 1 b\n')
        return [dict(component_id='a', target='a')], [
            dict(component='b', members=['b', 'shared'], reason='compiler refused component')]

    def prepare_components(catalog, entries, native, out):
        assert {c['id'] for c in catalog.list()} == {'a', 'b', 'other', 'ready'}
        assert {e['component_id'] for e in entries} == {'a', 'ready'}
        assert {r['component']: r['reason'] for r in native} == {
            'b': 'compiler refused component', 'other': 'source extraction refused component'}
        return entries, native

    monkeypatch.setattr(image_rebuild, 'compile_components', compile_components)
    monkeypatch.setattr(image_rebuild, 'prepare_components', prepare_components)
    image_rebuild.rebuild(previous, {'catalog': 'catalog.json', 'source_ir': 'unchanged.bc'},
                         tmp_path/'rebuilt', 'private source parameters')


def test_undefined_symbol_class_selects_every_holder_from_real_objects(tmp_path):
    import subprocess
    paths = []
    for name, source in [('needs helper', 'extern long helper(long) __asm__("p.lift.div64"); long entry(long x){return helper(x);}'),
                         ('ordinary', 'extern long native(long); long entry(long x){return native(x);}'),
                         ('defined', 'long helper(long x) __asm__("p.lift.div64"); long helper(long x){return x+1;}')]:
        text, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        text.write_text(source)
        subprocess.run(['clang-18', '-c', text, '-o', obj], check=True)
        paths.append(str(obj))
    entries = [dict(object=paths[0], component_id='a'), dict(object=paths[0], component_id='b'),
               dict(object=paths[1], component_id='other'), dict(object=paths[2], component_id='defined')]
    assert image_rebuild.unresolved_components(entries, 'p.lift.div64') == {'a', 'b'}
    assert image_rebuild.unresolved_components(entries[:1], 'p.lift.div64') == {'a'}
    assert image_rebuild.unresolved_components(entries, 'p.lift.*') == {'a', 'b'}
