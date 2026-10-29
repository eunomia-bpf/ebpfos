import json

from tools.eval.whole_image import image_tiers


def test_merged_image_retries_emitted_programs_and_keeps_original_native_causes(tmp_path, monkeypatch):
    compiled = tmp_path/'compiled'
    compiled.mkdir()
    entries = [dict(component_id='a', object='real-compiler-output.o', target='a')]
    refused = [dict(component='b', reason='compiler refused component', members=['b']),
               dict(component='a', reason='native target resolution refused component', members=['a'])]
    (compiled/'programs.json').write_text(json.dumps(entries))
    (compiled/'native.json').write_text(json.dumps(refused))
    catalog = tmp_path/'catalog.json'
    catalog.write_text('{"components":[]}')
    received = []
    def prepare(catalog, programs, native, out, **kwargs):
        received.append((programs, native, kwargs))
        return programs, native
    monkeypatch.setattr(image_tiers, 'prepare_components', prepare)
    result = image_tiers.prepare_compiled(dict(catalog=catalog, target_resolver='current-resolver',
        image_btf='actual-image.btf'), compiled, tmp_path/'prepared')
    assert result == (entries, refused[:1])
    assert received[0][2] == dict(target_resolver='current-resolver', image_btf='actual-image.btf')

    # Optional refusal metadata must not prevent emitted programs from loading.
    (compiled/'native.json').unlink()
    assert image_tiers.prepare_compiled(dict(catalog=catalog), compiled, tmp_path/'without-refusals') == (entries, [])
