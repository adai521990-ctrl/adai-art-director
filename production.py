"""One private game UI batch: validate, review, render, verify. No network."""
import hashlib
import json
import math
import re
import stat
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

CHECKS = ('contract-check', 'token-check', 'component-check')
STAGES = ('sprite-preview', 'sprite-split', 'asset-manifest', 'nine-slice', 'atlas-pack', 'engine-export')
COMMANDS = CHECKS + STAGES + ('delivery-check',)


def need(value, message):
    if not value:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    need(len(result) == len(pairs), 'duplicate JSON key')
    return result


def finite_float(literal):
    value = float(literal)
    need(math.isfinite(value), 'nonfinite JSON number')
    return value


def keys(obj, names):
    need(isinstance(obj, dict) and set(obj) == set(names.split()), 'expected fields: ' + names)


def ident(value):
    need(isinstance(value, str) and len(value) <= 48 and
         re.fullmatch('[a-z][a-z0-9]*(-[a-z0-9]+)*', value), 'invalid id')
    return value


def ids(items, empty=False):
    need(isinstance(items, list) and (items or empty), 'expected id list')
    need(len({ident(i) for i in items}) == len(items), 'duplicate id')
    return items


def objects(rows):
    need(isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows), 'records required')
    return dict(zip(ids([r['id'] for r in rows]), rows))


def numbers(values, n, minimum=0):
    need(isinstance(values, list) and len(values) == n and
         all(type(v) is int and minimum <= v <= 65535 for v in values), 'invalid integer dimensions')
    return values


def text(value):
    need(isinstance(value, str) and value.strip(), 'nonempty text required')


def screens(s):
    keys(s, 'schema project revision canvas safe entry screens tokens components engines review')
    need(type(s['schema']) is int and s['schema'] == 1, 'expected schema 1')
    ident(s['project'])
    ident(s['revision'])
    w, h = numbers(s['canvas'], 2, 1)
    l, t, r, b = numbers(s['safe'], 4)
    need(l < r <= w and t < b <= h, 'invalid safe area')
    need(set(ids(s['engines'])) <= {'unity', 'cocos', 'godot'}, 'unknown engine')
    keys(s['review'], 'digest evidence')
    need(all(isinstance(v, str) for v in s['review'].values()), 'review fields must be strings')
    pages = objects(s['screens'])
    pending = []
    for name, page in pages.items():
        keys(page, 'id purpose states links components approved evidence')
        text(page['purpose'])
        ids(page['states'])
        ids(page['components'])
        need(set(ids(page['links'], True)) <= pages.keys(), 'unknown link on ' + name)
        need(type(page['approved']) is bool, 'approval must be boolean')
        if page['approved']:
            text(page['evidence'])
        else:
            need(isinstance(page['evidence'], str), 'evidence must be a string')
            pending.append(name)
    todo = [ident(s['entry'])]
    visited = set()
    while todo:
        name = todo.pop()
        if name not in visited:
            visited.add(name)
            todo.extend(pages[name]['links'])
    need(len(visited) == len(pages), 'unreachable: ' + ','.join(sorted(pages.keys() - visited)))
    return pending


def tokens(items):
    need(isinstance(items, dict) and items, 'tokens required')
    for name, item in items.items():
        ident(name)
        keys(item, 'kind value')
        k, v = item['kind'], item['value']
        if k == 'color':
            need(isinstance(v, str) and re.fullmatch('#[0-9a-fA-F]{6}', v), 'invalid color: ' + name)
        elif k == 'px':
            need(type(v) is int and 0 <= v <= 65535, 'invalid px: ' + name)
        else:
            need(k == 'note', 'unknown token kind')
            text(v)


def components(s):
    library = objects(s['components'])
    wanted = {c for p in s['screens'] for c in p['components']}
    need(library.keys() == wanted, 'unknown or unused component')
    rows = {}
    for name, item in library.items():
        keys(item, 'id size states uses text transparent margins slots')
        need(item['text'] in ('dynamic', 'fixed', 'none'), 'unknown text policy')
        need(type(item['transparent']) is bool, 'transparent must be boolean')
        need(set(ids(item['uses'])) <= s['tokens'].keys(), 'unresolved token: ' + name)
        w, h = numbers(item['size'], 2, 1)
        need(max(w, h) <= 4092, 'sprite too large')
        margins = item['margins']
        if margins is not None:
            l, t, r, b = numbers(margins, 4)
            need(l+r < w and t+b < h, 'invalid margins: ' + name)
        slots = item['slots']
        states = ids(item['states'])
        need(isinstance(slots, dict) and set(states) == slots.keys(), 'state mismatch: ' + name)
        for state in states:
            key = 'ui-' + name + '-' + state
            need(key not in rows, 'ambiguous filename: ' + key)
            x, y, u, v = numbers(slots[state], 4)
            need(u-x == w and v-y == h, 'slot size: ' + key)
            need(len(rows) < 256, 'split into smaller batches')
            for other in rows.values():
                a, b, c, d = other['box']
                need(x >= c or u <= a or y >= d or v <= b, 'slot overlap: ' + key)
            rows[key] = dict(component=name, state=state, box=slots[state], margins=margins,
                             size=item['size'], text=item['text'], transparent=item['transparent'])
    return rows


def plain(path, directory=False):
    info = path.lstat()
    test = stat.S_ISDIR if directory else stat.S_ISREG
    need(test(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
         and (directory or info.st_nlink == 1), 'expected plain local path: ' + path.name)


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode('utf8')


def load_sheet(path, s, rows):
    plain(path)
    with Image.open(path) as src:
        need(src.format == 'PNG' and src.n_frames == 1 and src.width*src.height <= 16777216,
             'expected single PNG up to 16 MP')
        im = src.convert('RGBA')
        im.info.clear()  # Strip source metadata before any crop inherits it.
    digest = hashlib.sha256(encode({k: v for k, v in s.items() if k != 'review'}))
    digest.update(encode(im.size))
    digest.update(im.tobytes())
    images = {}
    for key, row in rows.items():
        x, y, u, v = row['box']
        need(u <= im.width and v <= im.height, 'sheet bounds: ' + key)
        img = im.crop((x, y, u, v))
        lo, hi = img.getchannel('A').getextrema()
        need(hi and (not row['transparent'] or lo == 0), 'empty or missing alpha: ' + key)
        row.update(alpha=[lo, hi], rgba_sha256=hashlib.sha256(img.tobytes()).hexdigest())
        images[key] = img
    return images, digest.hexdigest()


def proof(path, images, digest):
    board = Image.new('RGB', (784, 82+128*len(images)), '#18212D')
    draw = ImageDraw.Draw(board)
    draw.text((22,16), 'GAD   /   SPRITE REVIEW', fill='#80EAC6', font_size=20)
    draw.text((22,45), 'CHECK STATE, TRIM AND EDGES     /     ' + digest[:16], fill='#BBCCDB', font_size=13)
    for i, (key, sprite) in enumerate(images.items()):
        y = 76+128*i
        draw.line((22,y,762,y), fill='#384657')
        draw.text((22,y+15), f'{i+1:02d}    {sprite.width} x {sprite.height}', fill='#80EAC6', font_size=14)
        for j in range(0, len(key), 24):
            draw.text((22,y+38+16*(j//24)), key[j:j+24], fill='white', font_size=13)
        thumb = sprite.copy()
        thumb.thumbnail((232, 98))
        for x, color in [(250, '#101218'), (510, '#EEECE7')]:
            draw.rectangle((x,y+10,x+251,y+117), fill=color)
            board.paste(thumb, (x+(252-thumb.width)//2,y+(128-thumb.height)//2), thumb)
    board.save(path/'proof.png')


def same_stage(actual, expected):
    plain(actual, True)
    need({f.name for f in actual.iterdir()} == {f.name for f in expected.iterdir()},
         'missing or extra file: ' + actual.name)
    for ref in expected.iterdir():
        dst = actual/ref.name
        plain(dst)
        need(dst.stat().st_size == ref.stat().st_size and dst.read_bytes() == ref.read_bytes(),
             'mismatch: ' + ref.name)


def stretch(img, margins, size):
    l, t, r, b = margins
    w, h = img.size
    u, v = size
    out = Image.new('RGBA', size)
    xs, ys = (0,l,w-r,w), (0,t,h-b,h)
    dx, dy = (0,l,u-r,u), (0,t,v-b,v)
    for i in range(3):
        for j in range(3):
            dims = dx[i+1]-dx[i], dy[j+1]-dy[j]
            if not all(dims):
                continue
            tile = img.crop((xs[i], ys[j], xs[i+1], ys[j+1]))
            target = (dx[i], dy[j], dx[i+1], dy[j+1])
            out.paste(tile if tile.size == dims else tile.resize(dims, Image.Resampling.BILINEAR), target)
            if i != 1 and j != 1:
                need(out.crop(target).tobytes() == tile.tobytes(), 'corner changed')
    return out


def pack(rows, digest):
    frames = {}
    x = y = height = width = 0
    for key in sorted(rows, key=lambda k: (-rows[k]['size'][1], k)):
        row = rows[key]
        w, h = row['size']
        if x + w + 4 > 4096:
            x, y, height = 0, y+height, 0
        need(y+h+4 <= 4096, 'atlas overflow; split batch')
        frames[key] = dict(rect=[x+2, y+2, w, h], margins=row['margins'])
        x += w+4
        width, height = max(width, x), max(height, h+4)
    return dict(digest=digest, image='atlas.png', origin='top-left', rect='xywh', margins='LTRB',
                size=[width, y+height], padding=2, rotated=False, frames=frames)


def handoff(atlas, engine):
    frames = {}
    for key, item in atlas['frames'].items():
        x, y, w, h = item['rect']
        l, t, r, b = item['margins'] or (0,0,0,0)
        sides = dict(top=t, left=l, bottom=b, right=r)
        if engine == 'unity':
            frames[key] = dict(rect=[x, atlas['size'][1]-y-h, w, h], pivot=[0.5,0.5], border=[l,b,r,t])
        elif engine == 'godot':
            frames[key] = dict(region=item['rect'], patch_margins=sides)
        else:
            frames[key] = dict(rect=item['rect'], insets=sides)
        frames[key]['sliced'] = item['margins'] is not None
    return dict(engine=engine, native_import=False, texture='atlas-pack/atlas.png', size=atlas['size'],
                origin='bottom-left' if engine == 'unity' else 'top-left', rect_format='xywh',
                digest=atlas['digest'], frames=frames)


def render(stage, path, s, rows, images, digest):
    path.mkdir()
    if stage == 'sprite-preview':
        proof(path, images, digest)
        (path/'review.json').write_bytes(encode(dict(digest=digest, slots=rows)))
        return
    if stage == 'sprite-split':
        for key, img in images.items():
            img.save(path/(key+'.png'))
        return
    if stage == 'asset-manifest':
        items = {}
        for key, row in rows.items():
            used = [p['id'] for p in s['screens'] if row['component'] in p['components']]
            items[key] = dict(row, screens=used, file='sprite-split/'+key+'.png')
        data = dict(project=s['project'], revision=s['revision'], digest=digest, items=items,
                    source='sheet.png', coordinates='xyxy-exclusive', margins='LTRB')
        (path/'assets.json').write_bytes(encode(data))
        return
    if stage == 'nine-slice':
        checks = {}
        for key, img in images.items():
            margins = rows[key]['margins']
            if margins is None:
                continue
            w, h = img.size
            l, t, r, b = margins
            sizes = [(l+r+1,h), (w,h), (w+max(1,w//2),h), (2*w+1,h), (w,2*h), (2*w,2*h)]
            for i, size in enumerate(sizes, 1):
                name = f'{key}-{i}.png'
                stretch(img, margins, size).save(path/name)
                checks[name] = dict(size=size, fixed_corners='matched')
        (path/'sizes.json').write_bytes(encode(checks))
        return
    if stage == 'atlas-pack':
        atlas = pack(rows, digest)
        image = Image.new('RGBA', atlas['size'])
        for key, item in atlas['frames'].items():
            image.paste(images[key], tuple(item['rect'][:2]))
        image.save(path/'atlas.png')
        (path/'atlas.json').write_bytes(encode(atlas))
        return
    if stage == 'engine-export':
        atlas = pack(rows, digest)
        for engine in s['engines']:
            (path/(engine+'.json')).write_bytes(encode(handoff(atlas, engine)))
        return
    raise ValueError('unsupported stage')


def publish(root, stage, *args):
    root.mkdir(exist_ok=True)
    plain(root, True)
    with TemporaryDirectory(dir=root.parent) as tmp:
        work = Path(tmp)/stage
        render(stage, work, *args)
        dest = root/stage
        if dest.exists() or dest.is_symlink():
            same_stage(dest, work)
        else:
            work.rename(dest)


def verify(root, *args):
    plain(root, True)
    need({f.name for f in root.iterdir()} == set(STAGES), 'missing or extra delivery stage')
    count = 0
    with TemporaryDirectory(dir=root.parent) as tmp:
        for stage in STAGES:
            work = Path(tmp)/stage
            render(stage, work, *args)
            same_stage(root/stage, work)
            count += len(list(work.iterdir()))
    return count


def run(a):
    """Check a production contract or build a local handoff stage."""
    plain(a.file)
    s = json.loads(a.file.read_text(encoding='utf-8-sig'), object_pairs_hook=unique,
                   parse_constant=finite_float, parse_float=finite_float)
    report = dict(pending=screens(s), errors=[])
    if a.stage == 'contract-check':
        return report
    tokens(s['tokens'])
    report['tokens'] = len(s['tokens'])
    if a.stage == 'token-check':
        return report
    rows = components(s)
    report['sprites'] = len(rows)
    if a.stage == 'component-check':
        return report
    need(not report['pending'], 'pending page approval')
    folder = a.file.resolve(strict=True).parent
    images, digest = load_sheet(folder/'sheet.png', s, rows)
    report.update(digest=digest, stage=a.stage)
    root = folder/'delivery'
    if a.stage != 'sprite-preview':
        need(s['review']['digest'] == digest, 'missing or stale review digest')
        text(s['review']['evidence'])
    if a.stage == 'delivery-check':
        report['verified_files'] = verify(root, s, rows, images, digest)
    else:
        publish(root, a.stage, s, rows, images, digest)
    return report
