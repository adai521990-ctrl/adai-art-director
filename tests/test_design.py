import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Design(unittest.TestCase):
    def check(self, cmd, spec, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'spec.json'
            f.write_text(json.dumps(spec), encoding='utf8')
            p = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT/'art.py'), cmd, str(f)],
                               capture_output=True, encoding='utf8')
        self.assertEqual(p.returncode, code, p.stderr or p.stdout)
        return json.loads(p.stdout) if code != 2 else p.stderr

    def scene(self):
        return dict(size=[400,600], safe=[0,0,400,600], elements=[
            dict(id='hero', role='art', z=1, box=[40,30,360,300]),
            dict(id='silk', role='decor', z=2, box=[180,260,300,340])],
            overlaps=[dict(front='silk', back='hero', reason='压住衣角交代前景')])

    def test_declared_overlap(self):
        s = self.scene()
        self.assertEqual(self.check('layout', s)['review'], s['overlaps'])
        for role in ['text','action','price','hitbox','generic']:
            s['elements'][1]['role'] = role
            self.assertIn('overlap:hero:silk', self.check('layout', s, 1)['errors'])
        s = self.scene()
        s['elements'][1]['z'] = 1
        self.check('layout', s, 1)
        s['overlaps'][0]['reason'] = ' '
        self.check('layout', s, 2)
        s['overlaps'][0]['reason'] = '压住衣角交代前景'
        s['overlaps'][0]['front'] = 'missing'
        self.check('layout', s, 2)

    def test_protection(self):
        s = self.scene()
        s['protected'] = [dict(id='eyes', box=[290,280,310,300], owner='hero')]
        self.assertEqual(self.check('layout', s, 1)['errors'], ['protected:eyes:silk'])
        s['protected'][0]['box'] = [300,270,320,280]
        self.check('layout', s)
        s['safe'][0] = 50
        self.assertIn('safe:hero', self.check('layout', s, 1)['errors'])
        s['protected'][0]['owner'] = 'other'
        self.check('layout', s, 2)
        s['protected'] = []
        s['elements'][0]['box'][2] = 77.5
        self.check('layout', s, 2)

    def test_variants(self):
        a = dict(id='A', skeleton='stage', anchor='left', flow='down', depth='layered', color='red')
        s = dict(variants=[a, dict(a, id='B', color='blue'), dict(a, id='C', skeleton='radial', flow='inward')])
        result = self.check('compare', s, 1)
        self.assertEqual(result['errors'], ['same:A:B'])
        self.assertEqual(len(result['pairs']), 3)
        self.assertEqual(result['pairs'][1]['changed'], ['skeleton','flow'])
        s['variants'][1]['anchor'] = 'right'
        self.assertTrue(self.check('compare', s)['review'])
        s['variants'][1]['id'] = 'C'
        self.check('compare', s, 2)
        self.check('compare', dict(variants=[a,dict(a,id='B',flow='red')]), 2)

    def test_design_routes(self):
        import art
        for word, module in [('破框','spatial-composition'),('多方案','creative-divergence'),
                             ('视觉重心','visual-hierarchy'),('贴纸感','art-integration'),
                             ('拆解参考','reference-analysis'),('造型语言','design-languages'),
                             ('盲评','multi-perspective-review'),('动效','motion-design')]:
            self.assertIn(module, art.route(word))
        self.assertNotIn('creative-divergence', art.route('只改按钮颜色'))

    def test_runtime_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'bundle'
            proc = subprocess.run([sys.executable, str(ROOT/'release.py'), str(dest)], capture_output=True)
            self.assertEqual(0, proc.returncode, proc.stderr)
            self.assertEqual(len(list(dest.glob('skills/*/SKILL.md'))), 29)
            for path in dest.glob('skills/*/SKILL.md'):
                self.assertIn('version: 1.0.0', path.read_text(encoding='utf8'))
            for filename in ('templates/variants.json','templates/layers.json','templates/reference.md',
                             'templates/style-review.md','evaluations/design-errors.md','knowledge/compositions.md'):
                self.assertTrue((dest/filename).is_file(), filename)
            for cmd, arg in [('compare','templates/variants.json'),('layout','templates/layers.json'),('bench',None)]:
                result = subprocess.run([sys.executable,'-X','utf8',str(dest/'art.py'),cmd]+([arg] if arg else []),
                                        cwd=dest, capture_output=True,encoding='utf8')
                self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
                self.assertFalse(json.loads(result.stdout)['errors'])

    def test_case_coverage(self):
        tasks = json.loads((ROOT/'evaluations/tasks.json').read_text(encoding='utf8'))
        self.assertEqual(26, len({x['id'] for x in tasks}))
        self.assertEqual(8, len({x['module'] for x in tasks if x['id'].startswith('D')}))
