"""Map game menu layer names and texture rectangles in the private source folder."""
import argparse
import json
import struct
from loaded_script import array, store, Script
from source_jp import app, headers


def names():
    files = Script(next(store.glob('catalog_*_23872.bin'))).root['file_info']
    span = {r['offset']: r['declared_size'] for r in headers(app/'motion_body.bin')['candidates']}
    result = {}
    for name, (off, _) in files.items():
        result.setdefault(span[off], []).append(name)
    return result


def index(f):
    b = f.read_bytes()
    keys, off, text, end, sizes, body, root = struct.unpack_from('<7I', b, 12)
    offsets, _ = array(b, end)
    lengths, _ = array(b, sizes)
    suffix = f'_{off-keys}_{text-off}_{end-off}_{body}.bin'
    match = next((p for p in store.glob('*'+suffix) if
                  p.name.startswith(('layers_', 'motion')) and p.read_bytes()==b[keys:end]),None)
    if match is None:
        raise ValueError('Panel definition mismatch ' + f.name)
    s = Script(match)
    def chunk(asset):
        tag, i = asset
        if tag != 'asset' or not 0 <= i < len(offsets):
            raise ValueError(asset)
        return [body + offsets[i], lengths[i]]
    icons = {}
    for name, v in s.root['source'].items():
        tex = v['texture']
        if not (tex['type'] in ('RGBA8_SW', 'A8_SW','L8_SW') or tex['type']=='CI8_SW' and tex['palType']=='RGBA8'):
            raise ValueError(tex)
        for code, rect in v['icon'].items():
            icons[code] = dict(src=name, type=tex['type'], rect=[int(rect[k]) for k in ['left','top','width','height']],
                               dims=[tex['width'], tex['height']], pixels=chunk(tex['pixel']),
                               palette=chunk(tex['pal']) if 'pal' in tex else None, layers=[])
    def find(node, path):
        if isinstance(node, dict):
            if node.get('label'):
                path = path + [node['label']]
            icon = node.get('icon')
            if isinstance(icon, str) and icon in icons and node.get('src') == icons[icon]['src']:
                if path not in icons[icon]['layers']:
                    icons[icon]['layers'].append(path)
            for v in node.values():
                find(v, path)
        elif isinstance(node, list):
            for item in node:
                find(item, path)
    for actor, obj in s.root['object'].items():
        for motion, v in obj['motion'].items():
            find(v, [actor, motion])
    return dict(file=f.name, label=s.root['label'], icons=icons)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    sizes = names()
    catalog = {}
    for f in store.glob('panel_*.psb'):
        choices = sizes[f.stat().st_size]
        key = choices[0] if len(choices) == 1 else f.stem
        panel = index(f)
        print(key, panel['label'], len(panel['icons']))
        catalog[key] = panel
    if args.write:
        (store / 'panels.json').write_text(json.dumps(catalog, ensure_ascii=False, indent=1), encoding='utf8')
