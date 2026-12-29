"""Game Art Director • local-only toolkit."""
import argparse, hashlib, json, os, re, sqlite3, stat, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageChops, ImageOps, ImageFilter

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ['GAD_DATA']).resolve() if os.getenv('GAD_DATA') else None
VERSION = '1.0.0'

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def pixels(p):
    with Image.open(p) as src:
        return ImageOps.exif_transpose(src).convert('RGBA')

def box(values, size):
    x,y,r,b = values
    if not 0 <= x < r <= size[0] or not 0 <= y < b <= size[1]:
        raise ValueError('invalid bounds')
    return x,y,r,b

def qa(a):
    im = pixels(a.file)
    alpha = im.getchannel('A').getextrema()
    errors = []
    report = dict(file=a.file.name, size=im.size, alpha=alpha, errors=errors,
                  sha256=hashlib.sha256(a.file.read_bytes()).hexdigest())
    if a.size and a.size != '%dx%d'%im.size:
        errors.append('size')
    if a.transparent and (alpha[0] != 0 or alpha[1] == 0):
        errors.append('alpha')
    if bool(a.base) != bool(a.edit):
        raise ValueError('pair --base with --edit x,y,right,bottom')
    if a.base:
        base = pixels(a.base)
        if base.size != im.size:
            raise ValueError('canvas mismatch')
        region = box(list(map(int,a.edit.split(','))), im.size)
        bands = ImageChops.difference(im,base).split()
        diff = ImageChops.lighter(ImageChops.lighter(*bands[:2]),ImageChops.lighter(*bands[2:]))
        report['changed'] = sum(diff.histogram()[1:])
        diff.paste(0,region)
        report['outside'] = sum(diff.histogram()[1:])
        if report['outside']:
            errors.append('outside')
    return report


def label(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError('expected nonempty trimmed text')
    return value


def rect(coords, size):
    if not isinstance(coords, list) or len(coords) != 4 or any(type(n) is not int for n in coords):
        raise ValueError('expected four integer edges')
    return box(coords, size)


def intersects(a, b):
    return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def records(value):
    if not isinstance(value, list) or not all(isinstance(x, dict) for x in value):
        raise ValueError('expected list of objects')
    return value


def layout(a):
    """Check declared boxes; intentional visual overlaps still need human review."""
    spec = read(a.file)
    if not isinstance(spec, dict):
        raise ValueError('expected layout object')
    size = spec['size']
    if not isinstance(size, list) or len(size) != 2 or any(type(n) is not int or n <= 0 for n in size):
        raise ValueError('size must be an array of two positive integers')
    l, t, r, b = rect(spec['safe'], size)
    errors, review, seen = [], [], {}
    for item in records(spec['elements']):
        name = label(item['id'])
        role = label(item.get('role', 'generic'))
        if name in seen or role not in ('art','decor','action','text','price','hitbox','generic'):
            raise ValueError('duplicate id or unknown role')
        z = item.get('z', 0)
        if type(z) is not int:
            raise ValueError('z must be an integer')
        bounds = rect(item['box'], size)
        x, y, u, v = bounds
        if not (x >= l and y >= t and u <= r and v <= b):
            errors.append('safe:' + name)
        seen[name] = (bounds, role, z)
    zones = set()
    for zone in records(spec.get('protected', [])):
        key = label(zone['id'])
        if key in zones:
            raise ValueError('duplicate protected id')
        zones.add(key)
        region = rect(zone['box'], size)
        owner = zone.get('owner')
        if owner is not None:
            x, y, u, v = seen[label(owner)][0]
            if not (x <= region[0] and y <= region[1] and u >= region[2] and v >= region[3]):
                raise ValueError('protected detail outside owner')
        for name, (bounds, _, _) in seen.items():
            if name != owner and intersects(bounds, region):
                errors.append('protected:' + key + ':' + name)
    allowed = {}
    for rule in records(spec.get('overlaps', [])):
        front, back = label(rule['front']), label(rule['back'])
        label(rule['reason'])
        pair = frozenset((front, back))
        if len(pair) != 2 or pair in allowed or not pair.issubset(seen):
            raise ValueError('invalid overlap pair')
        allowed[pair] = rule
    names = list(seen)
    for i, left in enumerate(names):
        for right in names[i+1:]:
            if not intersects(seen[left][0], seen[right][0]):
                continue
            intent = allowed.pop(frozenset((left, right)), None)
            if (intent and {seen[left][1], seen[right][1]} <= {'art', 'decor'}
                    and seen[intent['front']][2] > seen[intent['back']][2]):
                review.append(intent)
            else:
                errors.append('overlap:' + left + ':' + right)
    if allowed:
        raise ValueError('stale overlap declaration')
    points = spec.get('pitch', [])
    if not isinstance(points, list) or any(type(p) is not int for p in points):
        raise ValueError('pitch must be a list of integer positions')
    steps = [q-p for p, q in zip(points, points[1:])]
    if steps and (min(steps) <= 0 or len(set(steps)) > 1):
        errors.append('pitch')
    return dict(errors=errors, review=review, steps=steps, boxes=len(seen))

def compare(a):
    """Compare declared composition choices, not pixels or art quality."""
    variants = records(read(a.file)['variants'])
    if len(variants) < 2:
        raise ValueError('need at least two variants')
    axes = {
        'skeleton': ('stage','radial','split','stack','frame','grid','list','path'),
        'anchor': ('left','center','right','top','bottom','distributed'),
        'flow': ('down','across','diagonal','inward','outward','loop'),
        'depth': ('flat','layered','breakout'),
    }
    seen, pairs, errors, review = {}, [], [], []
    for item in variants:
        name = label(item['id'])
        if name in seen or any(item[k] not in choices for k, choices in axes.items()):
            raise ValueError('duplicate id or unknown composition option')
        for key, other in seen.items():
            changed = [k for k in axes if other[k] != item[k]]
            pairs.append(dict(ids=[key, name], changed=changed))
            if not changed:
                errors.append('same:' + key + ':' + name)
            elif len(changed) == 1:
                review.append('one-axis:' + key + ':' + name)
        seen[name] = item
    return dict(pairs=pairs, errors=errors, review=review)


def project(x):
    if not re.fullmatch('[a-z][a-z0-9_-]{0,47}',x):
        raise ValueError('invalid project slug')
    return x

def db():
    if DATA is None or DATA.is_relative_to(ROOT):
        raise ValueError('set GAD_DATA to a private directory outside the tool folder')
    DATA.mkdir(parents=True,exist_ok=True)
    path = DATA/'local.db'
    try:
        meta = path.lstat()
    except FileNotFoundError:
        pass
    else:
        if (not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or
                getattr(meta, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError('GAD_DATA expects a plain private database')
    con=sqlite3.connect(path,timeout=12)
    con.row_factory=sqlite3.Row
    con.execute('CREATE TABLE IF NOT EXISTS images (project, path, name, stamp, features, PRIMARY KEY(project,path))')
    return con

def signature(file):
    im=pixels(file)
    gray=Image.new('RGB',im.size,(128,128,128))
    gray.paste(im,mask=im.getchannel('A'))
    reduced=gray.resize((12,18), Image.Resampling.BOX)
    return reduced.tobytes()+reduced.convert('L').filter(ImageFilter.FIND_EDGES).tobytes()

def stamp(p):
    s=p.stat()
    return str(s.st_mtime_ns)+':'+str(s.st_size)

def index_files(folder):
    """Unlike rglob, propagate traversal errors before replacing the index."""
    pending=[folder]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                path=Path(entry.path)
                info=path.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    if os.name=='nt' and info.st_reparse_tag==stat.IO_REPARSE_TAG_MOUNT_POINT:
                        continue  # Do not descend into Windows junctions.
                    pending.append(path)
                elif path.suffix.lower() in {'.jpg','.webp','.png','.jpeg'}:
                    if stat.S_ISLNK(info.st_mode):
                        info=path.stat()
                    if stat.S_ISREG(info.st_mode):
                        yield path

def index(a):
    """Replace one project's index from explicitly specified local reference folders."""
    rows={}; errors=[]
    for folder in a.folders:
        folder=folder.resolve(strict=True)
        if not stat.S_ISDIR(folder.stat().st_mode):
            raise ValueError('folder required')
        for f in sorted(index_files(folder)):
            target=f.resolve(strict=True)
            if not target.is_relative_to(folder) or target in rows:
                continue
            try:
                meta=stamp(target)
                vec=signature(target)
                if meta!=stamp(target):
                    raise ValueError('changed during read')
                rows[target]=(a.project,str(target),f.relative_to(folder).as_posix(),meta,vec)
            except (OSError,ValueError,Image.DecompressionBombError):
                errors.append(f.name)
    if errors or not rows:
        return dict(indexed=0,errors=errors or ['empty index; old index kept'])
    with db() as con:
        con.execute('DELETE FROM images WHERE project=?',(a.project,))
        con.executemany('INSERT INTO images VALUES (?,?,?,?,?)',rows.values())
    return dict(indexed=len(rows),project=a.project)

def grams(s):
    return {s[i:i+2] for i in range(max(1,len(s)-1))}

def relevance(q,name):
    name=name.casefold(); q=q.casefold().strip()
    if not q:
        return 0
    return 1 if q in name else len(grams(q)&grams(name))/len(grams(q))

def find(a):
    """Search within a project by filename, coarse color/edge similarity or both."""
    target=signature(a.like) if a.like else None
    if not target and not a.query.strip():
        raise ValueError('specify query or --like')
    hits=[]; stale=0
    with db() as con:
        for row in con.execute('SELECT * FROM images WHERE project=?',(a.project,)):
            path=Path(row['path'])
            if not path.is_file() or stamp(path)!=row['stamp']:
                stale+=1;continue
            lexical=relevance(a.query,row['name'])
            if a.query.strip() and not lexical:
                continue
            diff=sum(abs(i-j) for i,j in zip(target,row['features']))/len(target) if target else None
            hits.append(dict(name=row['name'],path=str(path),match=round(lexical,4),distance=round(diff,3) if target else None))
    hits.sort(key=lambda x:(-x['match'],x['distance'] or 0,x['path']))
    return dict(hits=hits[:a.limit],stale=stale)

def notes(a):
    """Project-specific feedback with explicit transitions; never grants asset acceptance."""
    now=datetime.now(timezone.utc).isoformat()
    with db() as con:
        con.execute('CREATE TABLE IF NOT EXISTS notes (id TEXT PRIMARY KEY,project,scope,issue,action,status,created)')
        con.execute('CREATE TABLE IF NOT EXISTS revisions (id,status,evidence,changed)')
        if a.op=='note':
            key=uuid.uuid4().hex
            if not all(x.strip() for x in (a.scope,a.issue,a.action)):
                raise ValueError('empty rule')
            con.execute('INSERT INTO notes VALUES(?,?,?,?,?,?,?)',(key,a.project,a.scope,a.issue,a.action,'candidate',now))
            return dict(id=key,status='candidate')
        if a.op=='review':
            if not a.evidence.strip():
                raise ValueError('decision needs evidence')
            prev='candidate' if a.status=='approved' else 'approved'
            n=con.execute('UPDATE notes SET status=? WHERE id=? AND project=? AND status=?',(a.status,a.id,a.project,prev))
            if not n.rowcount:
                raise ValueError('unknown id or invalid transition')
            con.execute('INSERT INTO revisions VALUES(?,?,?,?)',(a.id,a.status,a.evidence,now))
            return dict(id=a.id,status=a.status)
        rows=[dict(row) for row in con.execute('SELECT * FROM notes WHERE project=? AND status=? ORDER BY created DESC',(a.project,a.state))]
    def score(x):
        return relevance(a.query,' '.join([x['scope'],x['issue'],x['action']]))
    def rank(items,fn):
        return sorted([v for v in items if fn(v) or not a.query],key=fn,reverse=True)[:6]
    common=read(ROOT/'cases/library.json') if a.state=='approved' else []
    return dict(notes=rank(rows,score),examples=rank(common,lambda x:relevance(a.query,x['tags']+' '+x['diagnosis'])))

def route(text):
    mods=['art-director','design-foundations']
    for key,words in read(ROOT/'routes.json').items():
        if any(w.casefold() in text.casefold() for w in words):
            mods.append(key)
    return mods+['art-review']

def plan(a):
    """Route a task and suggest cases, notes and local reference candidates."""
    out=dict(project=a.project,modules=route(a.query),hits=[],examples=[],notes=[])
    if a.blind or '盲测' in a.query:
        return dict(out,blind=True)
    out.update(notes(argparse.Namespace(op='recall',project=a.project,state='approved',query=a.query)))
    out.update(find(a))
    return out

def prompt(a):
    q=read(ROOT/'defaults.json')['quality']
    s=a.text.strip()
    if not s:
        raise ValueError('empty prompt')
    if not a.omit:
        s=(s.replace(q,'').rstrip()+chr(10)*2+q).strip()
    return {'prompt':s}

def bench(a):
    """Score routing and recall only, not image quality."""
    fail=[]
    tests=read(ROOT/'evaluations/tasks.json')
    for row in tests:
        txt=row['task']
        top=sorted(read(ROOT/'cases/library.json'),key=lambda c:relevance(txt,c['tags']+' '+c['diagnosis']),reverse=True)[:3]
        hits=[c['id'] for c in top if relevance(txt,c['tags']+' '+c['diagnosis'])]
        if row['module'] not in route(txt) or row['case'] not in hits:
            fail.append(row['id'])
    return dict(total=len(tests),passed=len(tests)-len(fail),errors=fail)

def inventory(a):
    """Report broken images and equal RGBA pixels, never delete files."""
    folder=a.folder.resolve(strict=True)
    counts={}; groups={}; errors=[]; items=[]
    if not folder.is_dir():
        raise ValueError('folder required')
    for f in sorted(folder.rglob('*')):
        if f.suffix.lower() not in {'.png','.webp','.jpg','.jpeg'} or not f.is_file() or not f.resolve().is_relative_to(folder):
            continue
        name=f.relative_to(folder).as_posix()
        try:
            im=pixels(f)
            size='%dx%d'%im.size
            counts[size]=counts.get(size,0)+1
            checksum=hashlib.sha256(im.tobytes()).hexdigest()
            groups.setdefault((size,checksum),[]).append(name)
            items.append(dict(name=name,size=size,alpha=im.getchannel('A').getextrema(),rgba_sha256=checksum))
        except (OSError,ValueError,Image.DecompressionBombError):
            errors.append(name)
    if not errors and not items:
        raise ValueError('no images')
    return dict(counts=counts,errors=errors,same_pixels=[v for v in groups.values() if len(v)>1],items=items)

def main():
    parser = argparse.ArgumentParser(description='Game Art Director '+VERSION)
    parser.add_argument('--version', action='version', version=VERSION)
    parser.add_argument('--version-json', action='version', version=json.dumps({'version': VERSION, 'contract_schema': 1}))
    sub = parser.add_subparsers(required=True)
    def command(name, fn):
        p = sub.add_parser(name,help=fn.__doc__ or name)
        p.set_defaults(fn=fn)
        return p
    p=command('qa',qa)
    p.add_argument('file',type=Path); p.add_argument('--size'); p.add_argument('--transparent',action='store_true')
    p.add_argument('--base',type=Path); p.add_argument('--edit')
    command('layout',layout).add_argument('file',type=Path)
    command('compare',compare).add_argument('file',type=Path)
    p=command('index',index);p.add_argument('project',type=project);p.add_argument('folders',type=Path,nargs='+')
    p=command('find',find);p.add_argument('project',type=project);p.add_argument('query',nargs='?',default='')
    p.add_argument('--like',type=Path);p.add_argument('--limit',type=int,choices=range(1,7),default=3)
    for op in ('note','review','recall'):
        p=command(op,notes);p.set_defaults(op=op);p.add_argument('project',type=project)
        if op=='note':
            for name in ['scope','issue','action']:
                p.add_argument(name)
        elif op=='review':
            p.add_argument('id');p.add_argument('status',choices=['approved','retired']);p.add_argument('evidence')
        else:
            p.add_argument('query',nargs='?',default='');p.add_argument('--state',choices=['candidate','approved','retired'],default='approved')
    p=command('plan',plan);p.add_argument('project',type=project);p.add_argument('query');p.add_argument('--blind',action='store_true');p.set_defaults(limit=3,like=None)
    p=command('prompt',prompt);p.add_argument('text');p.add_argument('--omit',action='store_true')
    command('bench',bench)
    command('inventory',inventory).add_argument('folder',type=Path)
    import production
    p=command('impact',production.impact)
    p.add_argument('previous',type=Path);p.add_argument('current',type=Path)
    for op in production.COMMANDS + production.BATCH_COMMANDS:
        p=command(op,production.run);p.set_defaults(stage=op);p.add_argument('file',type=Path)
    a=parser.parse_args()
    try:
        result=a.fn(a)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 1 if result.get('errors') else 0
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error, Image.DecompressionBombError) as e:
        parser.error(str(e))

if __name__=='__main__':
    sys.exit(main())
