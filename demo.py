"""Run every production step with synthetic pixels in a NEW private directory only."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

import production


def shop():
    sheet = Image.new('RGBA', (360,144))
    draw = ImageDraw.Draw(sheet)
    colors = [('#08463D','#16856C','#76E4B9'), ('#07352F','#126953','#53B897'),
              ('#344155','#657283','#A9BBC5')]
    for i, (edge, face, light) in enumerate(colors):
        x, y = 120*i, (7 if i == 1 else 2)
        draw.rounded_rectangle((x+2,y,x+117,45), radius=12, fill=edge)
        draw.rounded_rectangle((x+3,y,x+116,y+36), radius=11, fill=face)
        draw.line((x+16,y+2,x+103,y+2), fill=light, width=2)
    draw.rounded_rectangle((2,50,117,141), radius=16, fill='#243446', outline='#152335', width=3)
    draw.rounded_rectangle((7,55,112,136), radius=12, outline='#DCB577', width=2)
    sample = Path(__file__).resolve().parent/'templates'/'contract.json'
    spec = json.loads(sample.read_text(encoding='utf8'))
    return sheet, spec


def badges():
    sheet = Image.new('RGBA', (160,64))
    draw = ImageDraw.Draw(sheet)
    for x, shade in [(0,'#F8B643'), (80,'#8299A9')]:
        draw.polygon([(x+40,3),(x+66,28),(x+40,59),(x+14,28)], fill='#27364B')
        draw.polygon([(x+40,7),(x+61,28),(x+40,52),(x+19,28)], fill=shade)
        draw.ellipse((x+36,23,x+44,31), fill='#FDF8E1')
    spec = dict(schema=1, project='badges', revision='r1', canvas=[1280,720],
                safe=[24,12,1256,708], entry='achievements', engines=['cocos'],
                review=dict(digest='',evidence=''), tokens={'metal':dict(kind='color',value='#F8B643')},
                screens=[dict(id='achievements',purpose='查看成就',states=['default'],links=[],
                              components=['medal'])],
                components=[dict(id='medal',size=[80,64],states=['earned','locked'],uses=['metal'],
                                 text='none',transparent=True,margins=None,
                                 slots=dict(earned=[0,0,80,64],locked=[80,0,160,64]))])
    return sheet, spec


def demo(folder, scenario='shop'):
    folder.mkdir(parents=True, exist_ok=False)
    sheet, spec = {'shop': shop, 'badges': badges}[scenario]()
    sheet.save(folder/'sheet.png')
    for page in spec['screens']:
        page.update(approved=True, evidence='Synthetic demo only; no project acceptance')
    path = folder/'contract.json'
    path.write_bytes(production.encode(spec))
    for stage in production.COMMANDS:
        result = production.run(argparse.Namespace(stage=stage, file=path))
        if stage == 'sprite-preview':
            spec['review'] = dict(digest=result['digest'], evidence='Synthetic demo only')
            path.write_bytes(production.encode(spec))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_directory', type=Path)
    parser.add_argument('--scenario', choices=['shop', 'badges'], default='shop')
    args = parser.parse_args()
    try:
        print(json.dumps(demo(args.new_directory, args.scenario), indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
