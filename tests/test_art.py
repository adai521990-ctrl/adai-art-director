import unittest, subprocess, sys, json, tempfile, os
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
from PIL import Image
import release
ROOT=Path(__file__).resolve().parents[1]

def deny_scan(folder):
    scandir=os.scandir
    def scan(path):
        if Path(path)==folder:
            raise PermissionError('scan denied')
        return scandir(path)
    return patch('os.scandir',scan)

class Art(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.tmp=Path(t.name); self.img=self.tmp/'asset.png'
        Image.new('RGBA',(20,20),(90,0,0,255)).save(self.img)
    def runcli(self,*args,code=0):
        proc=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'art.py'),*map(str,args)],env={**os.environ,'GAD_DATA':str(self.tmp/'data')},capture_output=True,encoding='utf8')
        self.assertEqual(proc.returncode,code,proc.stderr or proc.stdout)
        return json.loads(proc.stdout) if code!=2 else proc.stderr
    def test_qa(self):
        self.assertIn('alpha',self.runcli('qa',self.img,'--transparent',code=1)['errors'])
        a=Image.open(self.img).convert('RGBA'); a.putpixel((0,0),(90,0,0,0)); f=self.tmp/'edit.png';a.save(f)
        self.assertEqual(1,self.runcli('qa',f,'--base',self.img,'--edit','1,1,8,8',code=1)['outside'])
        self.assertEqual(0,self.runcli('qa',f,'--base',self.img,'--edit','0,0,1,1','--transparent')['outside'])
        self.runcli('qa',f,'--size','30x30',code=1)
        self.runcli('qa',f,'--base',self.img,'--edit','-1,0,5,10',code=2)
    def test_layout(self):
        f=self.tmp/'layout.json'
        f.write_text(json.dumps(dict(size=[20,20],safe=[2,2,18,18],elements=[dict(id='a',box=[1,1,10,10]),dict(id='b',box=[9,9,13,12])],pitch=[1,6,10])),encoding='utf8')
        e=self.runcli('layout',f,code=1)['errors']
        self.assertEqual(set(e),{'safe:a','overlap:a:b','pitch'})
    def test_layout_rejects_malformed_size(self):
        f=self.tmp/'layout.json'
        for size in ([],[20],[20,20,20],None,'20',[True,20],[20,1.5],[0,20],[20,-1]):
            with self.subTest(size=size):
                spec=dict(size=size,safe=[0,0,1,1],elements=[])
                f.write_text(json.dumps(spec),encoding='utf8')
                self.assertIn('size',self.runcli('layout',f,code=2))
    def test_find(self):
        b=self.tmp/'藏品.png';Image.new('RGB',(10,10),'white').save(b)
        self.assertEqual(2,self.runcli('index','one',self.tmp)['indexed'])
        self.assertEqual('藏品.png',self.runcli('find','one','藏品')['hits'][0]['name'])
        self.assertEqual('asset.png',self.runcli('find','one','--like',self.img)['hits'][0]['name'])
        self.assertEqual([],self.runcli('find','two','藏品')['hits'])
        b.unlink(); self.assertFalse(self.runcli('find','one','藏品')['hits'])
        self.runcli('find','../two','藏品',code=2)
    def test_index_keeps_old_rows_on_scan_or_stat_error(self):
        import gc
        self.addCleanup(gc.collect)  # Release any SQLite handles before Windows removes the fixture.
        refs=self.tmp/'refs'
        nested=refs/'nested'
        nested.mkdir(parents=True)
        saved=nested/'old.png'
        saved.write_bytes(self.img.read_bytes())
        self.assertEqual(1,self.runcli('index','one',refs)['indexed'])
        (refs/'new.png').write_bytes(self.img.read_bytes())
        data=self.tmp/'data'
        with patch.dict(os.environ,GAD_DATA=str(data)):
            import art
        stat=Path.stat
        def deny_stat(path,*args,**kwargs):
            if path==saved:
                raise PermissionError('stat denied')
            return stat(path,*args,**kwargs)
        args=SimpleNamespace(project='one',folders=[refs])
        for op,denied in [('stat',patch.object(Path,'stat',deny_stat)),('scan',deny_scan(nested))]:
            with self.subTest(op=op), patch.object(art,'DATA',data), denied:
                with self.assertRaisesRegex(PermissionError,op+' denied'):
                    art.index(args)
            with self.subTest(check=op):
                hits=self.runcli('find','one','png')['hits']
                self.assertEqual(['nested/old.png'],[hit['name'] for hit in hits])
    def test_learn(self):
        key=self.runcli('note','one','框体','太厚','先去内框')['id']
        self.assertFalse(self.runcli('recall','one','太厚')['notes'])
        self.runcli('review','one',key,'approved',' ',code=2)
        self.runcli('review','two',key,'approved','ok',code=2)
        self.runcli('review','one',key,'approved','用户确认')
        self.assertEqual('先去内框',self.runcli('recall','one','太厚')['notes'][0]['action'])
        self.assertFalse(self.runcli('recall','two','太厚')['notes'])
        self.runcli('review','one',key,'retired','新版本替代')
        self.assertFalse(self.runcli('recall','one','太厚')['notes'])
    def test_route(self):
        z=self.runcli('plan','demo','修改框体太重，只修边角')
        self.assertTrue({'ui-frame','image-editing'}<=set(z['modules']))
        self.assertTrue(z['examples'])
        self.assertEqual([],self.runcli('plan','demo','盲测排行')['hits'])
        self.assertEqual(1,self.runcli('prompt','大色块')['prompt'].count('保持高清。'))
        self.assertEqual(10,self.runcli('bench')['passed'])
    def test_inventory(self):
        Image.open(self.img).convert('RGB').save(self.tmp/'copy.png')
        (self.tmp/'broken.png').write_bytes(b'not an image')
        z=self.runcli('inventory',self.tmp,code=1)
        self.assertEqual(z['counts'],{'20x20':2})
        self.assertEqual(len(z['same_pixels']),1)
        self.assertIn('broken.png',z['errors'])
    def test_no_empty(self):
        Image.new('RGBA',(20,20),(0,0,0,0)).save(self.img)
        self.runcli('qa',self.img,'--transparent',code=1)
    def test_blind(self):
        self.runcli('index','one',self.tmp)
        z=self.runcli('plan','one','asset 框体','--blind')
        self.assertEqual([z['notes'],z['examples'],z['hits']],[[],[],[]])
    def test_prompt(self):
        t=self.runcli('prompt','frame')['prompt']
        self.assertEqual(t,self.runcli('prompt',t)['prompt'])
        self.assertEqual('frame',self.runcli('prompt','frame','--omit')['prompt'])
    def make_release(self,name='release'):
        folder=self.tmp/name
        with redirect_stdout(None):
            release.export(folder)
        return folder
    def test_release_rejects_extras(self):
        folder=self.make_release()
        extra=folder/'skills/unreviewed'
        extra.mkdir()
        with self.assertRaises(ValueError):
            release.export(folder)
        extra.rmdir()
        (folder/'skills/art-director/extra.txt').touch()
        with self.assertRaises(ValueError):
            release.export(folder)
    def test_release_rejects_links(self):
        for ref in ('skills','skills/art-director','skills/art-director/SKILL.md'):
            with self.subTest(ref=ref):
                folder=self.make_release(Path(ref).name)
                path=folder/ref
                saved=path.rename(self.tmp/('saved-'+path.name))
                try:
                    path.symlink_to(saved,target_is_directory=saved.is_dir())
                except OSError as exc:
                    if getattr(exc,'winerror',None)==1314:
                        self.skipTest('symlink privilege required')
                    raise
                with self.assertRaises(ValueError):
                    release.export(folder)
    def test_release_rejects_hardlinked_file(self):
        folder=self.make_release()
        (self.tmp/'alias').hardlink_to(folder/'skills/art-director/SKILL.md')
        with self.assertRaises(ValueError):
            release.export(folder)
    def test_release_rejects_unreadable_skill(self):
        folder=self.make_release()
        with deny_scan(folder/'skills/art-director'), self.assertRaises(PermissionError):
            release.export(folder)
    def test_distribution(self):
        folder=self.tmp/'release'
        def sync(code=0):
            z=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'release.py'),str(folder)],capture_output=True)
            self.assertEqual(code,z.returncode,z.stderr)
        sync(); sync()
        self.assertFalse((folder/'.local').exists())
        (folder/'.local').mkdir()
        (folder/'.local/local.db').touch()
        sync()
        self.assertEqual(13,len(list(folder.glob('skills/*/SKILL.md'))))
        f=folder/'skills/art-director/SKILL.md';f.write_bytes(b'local edit');sync(1)
        self.assertEqual(f.read_bytes(),b'local edit')
