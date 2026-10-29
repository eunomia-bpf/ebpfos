from runtime.link.image_native import native_functions


def test_native_private_copy_keeps_its_holder_and_extraction_reason():
    native = dict(id='function:entry', root_function='entry', entry_points=['entry'],
                  members=['entry', 'shared'], source_functions=['entry', 'shared'])
    compiled = dict(id='function:other', entry_points=['other'], members=['other', 'shared'])
    refusal = dict(component=native['id'], members=native['members'],
                   reason='source extraction refused component', logs='extract.log')
    log = ('COMPONENT 0 function:entry\nnative import needs its original C register ABI: leaf\n'
           'COMPONENT 1 function:other\nother diagnostic\n')
    rows = list(native_functions({'components': [native, compiled]}, [refusal], log))
    assert {r['function'] for r in rows} == {'entry', 'shared'}
    assert all(r['entry'] == 'entry' and r['component'] == native['id'] for r in rows)
    assert all(r['detail'] == 'native import needs its original C register ABI: leaf' for r in rows)


def test_unpatchable_entry_explains_its_attached_native_members():
    component = dict(id='function:entry', entry_points=['entry'], members=['entry', 'inline'],
                     unbound_entries=['entry'])
    refusal = dict(component=component['id'], members=component['members'],
                   reason='component is not replaceable in the discovered image')
    rows = list(native_functions({'components': [component]}, [refusal], ''))
    assert {r['function'] for r in rows} == {'entry', 'inline'}
    assert all(r['detail'] == 'Native entry has no patchable binding: entry' for r in rows)
