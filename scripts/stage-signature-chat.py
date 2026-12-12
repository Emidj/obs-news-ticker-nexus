"""Stage only approved runtime art; never package sample text or review canvases."""
from pathlib import Path
import json, shutil
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def main():
    package=ROOT/'integrations/signature-chat/resources'
    colors=[]
    for style in json.loads((package/'catalog.json').read_text())['styles']:
        source=package/style['id']; target=ROOT/'data/graphics/signature-chat'/style['id'];target.mkdir(parents=True,exist_ok=True)
        layout=json.loads((source/'layout.json').read_text())
        frame=np.asarray(Image.open(source/'chat-40.png').convert('RGBA'));material=np.asarray(Image.open(source/'mask-material-40.png').convert('L'));accent=np.asarray(Image.open(source/'mask-accents-40.png').convert('L'))
        def median(mask):
            selected=(mask>200)&(frame[:,:,3]>200);selected[:100]=False
            rgb=np.median(frame[:,:,:3][selected],axis=0).astype(int) if selected.any() else np.array([255,255,255])
            return int(rgb[0])|(int(rgb[1])<<8)|(int(rgb[2])<<16)|0xff000000
        colors.append((median(material),median(accent)))
        for variant in layout['variants']:
            h=variant['height'];shutil.copy2(source/variant['frame'],target/f'chat-{h}.png')
            masks=[Image.open(source/variant[k]).convert('L') for k in ('clip','material','accents','label_material')]
            Image.merge('RGBA',masks).save(target/f'masks-{h}.png')
    (ROOT/'src/signature-chat-colors.h').write_text('/* Generated from approved chat artwork. */\n#pragma once\nstatic const uint32_t chat_material_colors[11][2]={\n'+''.join('{0x%08xu,0x%08xu},\n'%c for c in colors)+'};\n')
if __name__=='__main__':main()
