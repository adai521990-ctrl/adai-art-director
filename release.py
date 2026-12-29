"""Materialize the reviewed workflow, not project data, into a new version directory."""
import json
import os
import stat
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent

def plain_stat(path):
    info=path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('linked destination not supported')
    return info

def check_directory(path,expected):
    if not stat.S_ISDIR(plain_stat(path).st_mode):
        raise ValueError('expected a skill directory')
    with os.scandir(path) as entries:
        if {entry.name for entry in entries} != expected:
            raise ValueError('unexpected skill directory contents')

def export(target):
    names=set(json.loads((ROOT/'routes.json').read_text(encoding='utf8')))
    names.update(('art-director','design-foundations','art-review'))
    if names != {f.parent.name for f in ROOT.glob('skills/*/SKILL.md')}:
        raise ValueError('skills and router disagree')
    files=['art.py','production.py','demo.py','knowledge/production.md','templates/contract.json','routes.json','defaults.json','cases/library.json','templates/layout.json',
           'templates/project.md','templates/layers.json','templates/variants.json',
           'templates/reference.md','templates/style-review.md','evaluations/design-errors.md',
           'knowledge/compositions.md','knowledge/design.md','evaluations/tasks.json','evaluations/README.md','requirements.txt']
    for name in sorted(names):
        ref='skills/'+name+'/SKILL.md'
        text=(ROOT/ref).read_text(encoding='utf8')
        if not text.startswith('---\nname: '+name+'\n') or 'version: 1.0.0' not in text or '## When to Use' not in text:
            raise ValueError('metadata mismatch '+name)
        files.append(ref)
    if any((ROOT/f).resolve()!=ROOT/f for f in files):
        raise ValueError('linked source not supported')
    target=target.absolute()
    try:
        plain_stat(target)
    except FileNotFoundError:
        target.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as stage:
            work=Path(stage)/'verified'
            for f in files:
                p=work/f
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes((ROOT/f).read_bytes())
            work.rename(target)
    else:
        skills=target/'skills'
        check_directory(skills,names)
        for name in names:
            check_directory(skills/name,{'SKILL.md'})
            info=plain_stat(skills/name/'SKILL.md')
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
                raise ValueError('expected an unlinked skill file')
        if any(not (target/f).is_file() or (target/f).read_bytes()!=(ROOT/f).read_bytes() for f in files):
            raise ValueError('refusing to overwrite local changes; choose a fresh directory')
    print('Matched',len(files),'files /',len(names),'skills:',target)

if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('usage: python release.py NEW_VERSION_DIRECTORY')
    try:
        export(Path(sys.argv[1]))
    except (ValueError,OSError) as exc:
        sys.exit(str(exc))
