import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


class Production(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.build = self.dir / 'delivery'
        self.spec = json.loads((ROOT/'templates/contract.json').read_text(encoding='utf8'))
        self.button = self.spec['components'][0]

    def call(self, op, code=0, raw=None):
        path = self.dir/'contract.json'
        path.write_text(json.dumps(self.spec) if raw is None else raw, encoding='utf8')
        p = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT/'art.py'), op, str(path)],
                           capture_output=True, encoding='utf8')
        self.assertNotIn('Traceback', p.stderr)
        self.assertEqual(code, p.returncode, p.stderr or p.stdout)
        return p.stderr if code == 2 else json.loads(p.stdout)

    def test_screen_contract(self):
        self.assertEqual(self.call('contract-check')['pending'], ['shop', 'confirm'])
        self.spec['screens'][0]['links'] = []
        self.assertIn('unreachable', self.call('contract-check', 2))
        self.spec['screens'][0]['links'] = ['ghost']
        self.assertIn('link', self.call('contract-check', 2))
        self.spec['screens'][0]['links'] = ['confirm']
        self.spec['safe'][2] = 800
        self.assertIn('safe', self.call('contract-check', 2))

    def test_contract_rejects_nonfinite_json(self):
        for field, key, literal in [
            (self.spec['screens'][0], 'evidence', 'NaN'),
            (self.spec['review'], 'digest', 'Infinity'),
            (self.spec['review'], 'evidence', '-Infinity'),
            (self.spec['tokens']['edge'], 'value', '1e999'),
            (self.spec['tokens']['edge'], 'value', '-1e999'),
        ]:
            with self.subTest(literal=literal):
                original = field[key]
                field[key] = 'number-here'
                raw = json.dumps(self.spec).replace('"number-here"', literal)
                field[key] = original
                self.assertIn('nonfinite', self.call('contract-check', 2, raw))

    def test_pending_evidence_and_review_require_strings(self):
        for record, key, invalid in [
            (self.spec['screens'][0], 'evidence', None),
            (self.spec['review'], 'digest', 0),
            (self.spec['review'], 'evidence', []),
        ]:
            with self.subTest(key=key, invalid=invalid):
                record[key] = invalid
                self.assertIn('string', self.call('contract-check', 2))
            record[key] = ''
        self.assertEqual(self.call('contract-check')['pending'], ['shop', 'confirm'])

    def test_tokens(self):
        self.assertEqual(self.call('token-check')['tokens'], 3)
        self.spec['tokens']['accent']['value'] = '#f0x'
        self.assertIn('color', self.call('token-check', 2))
        self.spec['tokens']['accent']['value'] = '#000000'
        self.spec['tokens']['edge']['value'] = True
        self.assertIn('px', self.call('token-check', 2))

    def test_component_slots(self):
        self.assertEqual(self.call('component-check')['sprites'], 4)
        slots = self.button['slots']
        original = slots.pop('pressed')
        self.assertIn('state', self.call('component-check', 2))
        slots['pressed'] = slots['normal']
        self.assertIn('overlap', self.call('component-check', 2))
        slots['pressed'] = original
        self.button['uses'] = ['unknown']
        self.assertIn('token', self.call('component-check', 2))
        self.button['uses'] = ['accent']
        self.button['margins'] = [60, 2, 60, 2]
        self.assertIn('margins', self.call('component-check', 2))
        self.button['id'] = '../bad'
        self.assertIn('invalid id', self.call('component-check', 2))

    def source(self):
        for page in self.spec['screens']:
            page.update(approved=True, evidence='synthetic test')
        im = Image.new('RGBA', (360,144))
        draw = ImageDraw.Draw(im)
        for x,y,color in [(0,4,'green'),(120,1,'red'),(240,4,'gray')]:
            draw.rectangle((x+2,y,x+116,43), fill=color)
        draw.rectangle((4,50,118,140), fill='blue')
        im.save(self.dir/'sheet.png')

    def test_preview(self):
        self.assertIn('pending', self.call('sprite-preview', 2))
        self.source()
        report = self.call('sprite-preview')
        self.assertEqual(len(report['digest']), 64)
        self.assertTrue((self.build/'sprite-preview'/'proof.png').is_file())
        self.assertEqual(self.call('sprite-preview'), report)
        Image.new('RGBA', (360,144), 'red').save(self.dir/'sheet.png')
        self.assertIn('alpha', self.call('sprite-preview', 2))
        Image.new('RGBA', (10,10)).save(self.dir/'sheet.png')
        self.assertIn('bounds', self.call('sprite-preview', 2))

    def approve(self):
        self.source()
        self.spec['review'] = dict(digest=self.call('sprite-preview')['digest'], evidence='fixture only')

    def test_named_split(self):
        self.source()
        self.assertIn('review', self.call('sprite-split', 2))
        self.approve()
        self.call('sprite-split')
        split = self.build/'sprite-split'
        self.assertEqual(len(list(split.glob('*.png'))), 4)
        with Image.open(split/'ui-buy-pressed.png') as im:
            self.assertEqual(im.getpixel((10, 10)), (255, 0, 0, 255))
            self.assertEqual(im.size, (120,48))
        self.button['slots']['normal'], self.button['slots']['pressed'] = (
            self.button['slots']['pressed'], self.button['slots']['normal'])
        self.assertIn('review', self.call('sprite-split', 2))

    def test_split_strips_metadata_without_changing_rgba(self):
        self.approve()
        path = self.dir/'sheet.png'
        with Image.open(path) as src:
            sheet = src.copy()
        exif = Image.Exif()
        exif[315] = 'fixture artist'
        sheet.save(path, exif=exif, icc_profile=b'fixture profile')
        with Image.open(path) as tagged:
            self.assertEqual(tagged.getexif()[315], 'fixture artist')
            self.assertEqual(tagged.info['icc_profile'], b'fixture profile')
        self.call('sprite-split')
        for component in self.spec['components']:
            for state, box in component['slots'].items():
                name = f"ui-{component['id']}-{state}.png"
                with Image.open(self.build/'sprite-split'/name) as sprite:
                    self.assertEqual(sprite.mode, 'RGBA')
                    self.assertEqual(sprite.tobytes(), sheet.crop(box).tobytes())
                    self.assertFalse(sprite.getexif())
                    self.assertEqual(sprite.info, {})

    def test_manifest(self):
        self.approve()
        self.call('asset-manifest')
        path = self.build/'asset-manifest'/'assets.json'
        assets = json.loads(path.read_text(encoding='utf8'))
        self.assertEqual(assets['items']['ui-buy-pressed']['box'], [120,0,240,48])
        self.assertEqual(assets['items']['ui-buy-normal']['screens'], ['shop','confirm'])
        self.assertEqual(assets['revision'], 'r1')
        self.assertNotIn(str(self.dir), path.read_text(encoding='utf8'))

    def test_six_sizes(self):
        self.spec['components'][1]['margins'] = None
        self.approve()
        self.call('nine-slice')
        folder = self.build/'nine-slice'
        self.assertFalse(list(folder.glob('ui-panel*.png')))
        variants = list(folder.glob('ui-buy-normal-*.png'))
        self.assertEqual(len(variants), 6)
        dimensions = set()
        with Image.open(self.dir/'sheet.png') as sheet:
            for path in variants:
                with Image.open(path) as im:
                    w,h = im.size
                    dimensions.add(im.size)
                    self.assertEqual(im.crop((0,0,16,10)).tobytes(),sheet.crop((0,0,16,10)).tobytes())
                    self.assertEqual(im.crop((w-18,h-12,w,h)).tobytes(),sheet.crop((102,36,120,48)).tobytes())
        self.assertEqual(len(dimensions),6)
        self.assertIn((35,48), dimensions)

    def test_atlas(self):
        self.approve()
        self.call('atlas-pack')
        directory = self.build/'atlas-pack'
        frames = json.loads((directory/'atlas.json').read_text())['frames']
        self.assertEqual(len(frames), 4)
        with Image.open(self.dir/'sheet.png') as sheet, Image.open(directory/'atlas.png') as atlas:
            for component in self.spec['components']:
                for state, src in component['slots'].items():
                    frame = frames['ui-'+component['id']+'-'+state]
                    x,y,w,h = frame['rect']
                    self.assertEqual(atlas.crop((x,y,x+w,y+h)).tobytes(),sheet.crop(src).tobytes())
        self.call('atlas-pack')
        (directory/'atlas.json').write_text('mine')
        self.assertIn('mismatch', self.call('atlas-pack', 2))
        self.assertEqual((directory/'atlas.json').read_text(), 'mine')

    def test_handoff(self):
        self.approve()
        self.call('atlas-pack')
        self.call('engine-export')
        def frame(target):
            data = json.loads((self.build/'engine-export'/(target+'.json')).read_text())
            self.assertFalse(data['native_import'])
            return data['frames']['ui-buy-normal']
        u, c, g = map(frame, ('unity','cocos','godot'))
        self.assertEqual(u['border'], [16,12,18,10])
        self.assertEqual(g['patch_margins']['top'],10)
        self.assertEqual(c['insets']['bottom'],12)
        x,y,w,h = g['region']
        with Image.open(self.build/'atlas-pack'/'atlas.png') as im:
            self.assertEqual(u['rect'], [x, im.height-y-h,w,h])
            self.assertEqual(c['rect'], [x,y,w,h])

    def test_delivery(self):
        self.approve()
        self.assertIn('missing', self.call('delivery-check', 2))
        for op in ('sprite-split','asset-manifest','nine-slice','atlas-pack','engine-export'):
            self.call(op)
        report = self.call('delivery-check')
        self.assertEqual(report['verified_files'], sum(p.is_file() for p in self.build.rglob('*')))
        target = self.build/'sprite-split'/'ui-buy-disabled.png'
        target.write_bytes((target.parent/'ui-buy-pressed.png').read_bytes())
        self.assertIn('mismatch', self.call('delivery-check', 2))
        (self.build/'unknown.txt').touch()
        self.assertIn('extra', self.call('delivery-check', 2))

    def test_demo(self):
        p = subprocess.run([sys.executable,'-X','utf8',str(ROOT/'demo.py'), str(self.dir/'demo')],
                           encoding='utf8',capture_output=True)
        self.assertEqual(0,p.returncode,p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result['stage'], 'delivery-check')
        self.assertEqual(result['sprites'],4)
        self.assertTrue((self.dir/'demo'/'delivery'/'sprite-preview'/'proof.png').is_file())

    def test_production_skills(self):
        import art
        for query, module in [('项目契约','art-contract'), ('设计参数','game-design-tokens'),
                              ('页面延展','ui-system-extension'), ('组件库','component-library'),
                              ('拆件','asset-production'), ('雪碧图','sprite-processing'),
                              ('伸缩测试','nine-slice-design'), ('引擎交付','engine-handoff')]:
            self.assertIn(module, art.route(query))
            self.assertTrue((ROOT/'skills'/module/'SKILL.md').is_file())
        self.assertEqual(art.VERSION, '1.0.0')

    def test_runtime_demo(self):
        dest = self.dir/'runtime'
        for args in [[ROOT/'release.py',dest],[dest/'demo.py', self.dir/'demo']]:
            result = subprocess.run([sys.executable,'-X','utf8',*args], capture_output=True,
                                    encoding='utf8',cwd=self.dir)
            self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['stage'],'delivery-check')
        self.assertTrue((dest/'knowledge'/'production.md').is_file())

    def test_delivery_links(self):
        self.source()
        target = self.dir/'other.json'
        source = self.dir/'contract.json'
        source.write_text('')
        target.hardlink_to(source)
        self.assertIn('plain local', self.call('sprite-preview',2))

    def test_production_cases(self):
        import art
        tasks = json.loads((ROOT/'evaluations/tasks.json').read_text(encoding='utf8'))
        self.assertEqual(8,len({row['module'] for row in tasks if row['id'].startswith('P')}))
        self.assertEqual(26,art.bench(None)['passed'])
