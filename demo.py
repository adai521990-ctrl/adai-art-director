"""Run every production step with synthetic pixels in a NEW private directory only."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

import production


def demo(folder):
    folder.mkdir(parents=True, exist_ok=False)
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
    sheet.save(folder/'sheet.png')
    sample = Path(__file__).resolve().parent/'templates'/'contract.json'
    spec = json.loads(sample.read_text(encoding='utf8'))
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
    try:
        print(json.dumps(demo(parser.parse_args().new_directory), indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
