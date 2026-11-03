"""All source record storage gets symbolic geometry, without a type list."""
from runtime.link.layout_users import discover
from runtime.link.layout_flow import derive
from tests.toolchain import build


def inspect(tmp_path, source):
    path=tmp_path/'storage.c';path.write_text(source)
    return discover(path,[],plugin=build('migrate/layout_users.cpp',plugin=True),out=tmp_path/'storage.json')


def test_embedded_multidimensional_populations_keep_storage_geometry(tmp_path):
    document=inspect(tmp_path,'''struct item {long value;};
struct owner {char lead;struct item rows[3][5];struct item *pointer;};
static struct owner roots[7];
void local(void){struct owner automatic[2];}
''')
    row=next(r for r in derive([document])['records'] if r['name']=='item')
    assert {p['name']for p in row['population_sites']}=={'roots','automatic'}
    root=next(p for p in row['population_sites'] if p['name']=='roots')
    view=next(v for v in root['record_views'] if v['type']==row['id'])
    assert root['bytes']==7*136 and view['offset_bits']==64 and view['bytes']==8
    assert view['dimensions']==[dict(count=7,stride_bits=136*8),dict(count=3,stride_bits=5*64),dict(count=5,stride_bits=64)]
    assert view['path']==['rows'] and not view['union_alternatives']
    # No array element is expanded, and the pointer is not an embedded object.
    assert len(root['record_views'])==2
    automatic=next(p for p in row['population_sites'] if p['name']=='automatic')
    assert automatic['duration']=='automatic' and automatic['function']
    assert next(v for v in automatic['record_views'] if v['type']==row['id'])['dimensions'][0]['count']==2


def test_union_alternatives_and_flexible_extents_are_not_unconditional_objects(tmp_path):
    document=inspect(tmp_path,'''struct item {long value;};
union choice {struct item left;struct item right[2];};
struct owner {union choice selected;struct item tail[];};
static struct owner root;
extern struct item external[];
''')
    row=next(r for r in derive([document])['records'] if r['name']=='item')
    root=next(p for p in row['population_sites'] if p['name']=='root')
    views=[v for v in root['record_views'] if v['type']==row['id']]
    assert {tuple(v['path'])for v in views}=={('selected','left'),('selected','right'),('tail',)}
    for view in views:
        if view['path']==['tail']:
            assert view['offset_bits']==128 and view['dimensions']==[dict(count=None,stride_bits=64)]
            assert not view['union_alternatives']
        else:assert view['union_alternatives'] and view['offset_bits']==0
    external=next(p for p in row['population_sites'] if p['name']=='external')
    assert not external['definition'] and 'bytes'not in external
    assert external['record_views'][0]['dimensions']==[dict(count=None,stride_bits=64)]


def test_variable_array_shape_keeps_unknown_bound(tmp_path):
    document=inspect(tmp_path,'''struct item {long value;};
void temporary(unsigned n){struct item stack[n][3];}
''')
    row=next(r for r in derive([document])['records'] if r['name']=='item')
    storage,=row['population_sites'];view,=storage['record_views']
    assert storage['duration']=='automatic' and 'bytes'not in storage
    assert view['dimensions']==[dict(count=None,stride_bits=3*64),dict(count=3,stride_bits=64)]
