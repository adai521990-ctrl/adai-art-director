import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from PIL import Image
import demo

ROOT = Path(__file__).resolve().parents[1]


class Handoff(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a = self.root/'a'
        demo.demo(self.a)
        self.path = self.a/'contract.json'
        self.spec = json.loads(self.path.read_bytes())

    def cli(self, *args, code=0, data='private'):
        env = dict(os.environ, GAD_DATA=str(self.root/data))
        p = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT/'art.py'), *map(str, args)],
                           env=env, capture_output=True, encoding='utf8')
        self.assertNotIn('Traceback', p.stderr)
        self.assertEqual(p.returncode, code, p.stderr or p.stdout)
        return p.stderr if code else json.loads(p.stdout)

    def test_impact(self):
        b = self.root/'next'
        b.mkdir()
        src = b/'contract.json'
        with Image.open(self.a/'sheet.png') as im:
            im.putpixel((140,20),(255,0,0,255))
            im.save(b/'sheet.png')
        self.spec['revision'] = 'r2'
        src.write_text(json.dumps(self.spec))
        report = self.cli('impact', self.path, src)
        self.assertEqual(report['changed_pixels'], ['ui-buy-pressed'])
        self.assertEqual(report['screens'], ['confirm','shop'])
        self.assertEqual(report['components'], ['buy'])
        self.assertFalse(report['review_matches'])
        self.spec['tokens']['edge']['value'] += 1
        src.write_text(json.dumps(self.spec))
        self.assertEqual(self.cli('impact', self.path, src)['components'], ['buy','panel'])
        self.spec['project'] = 'other'
        src.write_text(json.dumps(self.spec))
        self.assertIn('different project',self.cli('impact',self.path,src,code=2))
    def test_approved_build(self):
        import shutil
        shutil.rmtree(self.a/'delivery')
        self.assertIn('sprite-preview',self.cli('batch-build', self.path, code=2))
        self.cli('sprite-preview',self.path)
        self.assertNotIn('verified_files',self.cli('sprite-preview',self.path))
        result = self.cli('batch-build', self.path)
        self.assertEqual(result['verified_files'],37)
        self.assertEqual(result,self.cli('batch-build',self.path))
        self.spec['review']['evidence'] = ''
        self.path.write_text(json.dumps(self.spec))
        self.cli('batch-build',self.path,code=2)
    def test_handoff_zip(self):
        package = self.a/'handoff.zip'
        info = self.cli('handoff-zip', self.path)
        self.assertEqual(info['packed_files'],10)
        self.assertEqual(info['sha256'], self.cli('handoff-check',self.path)['sha256'])
        self.assertEqual(info,self.cli('handoff-zip', self.path))
        with zipfile.ZipFile(package) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual({p.split('/')[0] for p in z.namelist()},
                             {'asset-manifest','atlas-pack','sprite-split','engine-export'})
            self.assertNotIn(b'Synthetic demo', b''.join(z.read(n) for n in z.namelist()))
        package.write_bytes(b'keep local edits')
        for op in ['handoff-zip','handoff-check']:
            self.assertIn('mismatch', self.cli(op,self.path,code=2))
        self.assertEqual(package.read_bytes(), b'keep local edits')
        package.unlink()
        (self.a/'delivery'/'engine-export'/'notes.txt').touch()
        self.cli('handoff-zip',self.path,code=2)
        self.assertFalse(package.exists())
    def test_second_project(self):
        folder = self.root/'b'
        p = subprocess.run([sys.executable, '-X','utf8',str(ROOT/'demo.py'),str(folder),'--scenario','badges'],
                           capture_output=True,encoding='utf8')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)['sprites'],2)
        path = folder/'contract.json'
        other = self.cli('handoff-zip',path)
        self.assertEqual(other['packed_files'],6)
        with zipfile.ZipFile(folder/'handoff.zip') as z:
            self.assertEqual([n for n in z.namelist() if n.startswith('engine-export/')],
                             ['engine-export/cocos.json'])
        self.cli('handoff-zip',self.path)
        (folder/'handoff.zip').write_bytes((self.a/'handoff.zip').read_bytes())
        self.assertIn('mismatch',self.cli('handoff-check',path,code=2))
    def test_external_store(self):
        import art
        from unittest.mock import patch
        with patch.object(art, 'ROOT', self.root), patch.object(art,'DATA',self.a):
            with self.assertRaisesRegex(ValueError, 'GAD_DATA'):
                art.db().close()
        self.assertFalse((self.a/'local.db').exists())
    def test_stable_version(self):
        self.assertEqual(self.cli('--version-json')['version'], '1.0.0')
    def test_routing_release(self):
        import art
        self.assertIn('engine-handoff', art.route('开发交付包'))
        self.assertIn('component-library', art.route('改版影响分析'))
        self.assertIn('art-contract', art.route('批次构建'))
    def test_impact_state_identity(self):
        # The same export filename can refer to different component/state pairs.
        b = self.root/'next'
        b.mkdir()
        (b/'sheet.png').write_bytes((self.a/'sheet.png').read_bytes())
        for folder, name, state in [(self.a,'buy-now','idle'),(b,'buy','now-idle')]:
            spec = json.loads(json.dumps(self.spec))
            button = spec['components'][0]
            button.update(id=name, states=[state], slots={state:button['slots']['normal']})
            for page in spec['screens']:
                page['components'][0] = name
            (folder/'contract.json').write_text(json.dumps(spec))
        result = self.cli('impact',self.path,b/'contract.json')
        self.assertEqual(result['changed_pixels'],['ui-buy-now-idle'])
        self.assertEqual(result['components'], ['buy','buy-now'])
