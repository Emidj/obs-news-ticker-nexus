"""Present actual D3D11 test captures, never substitute generated mockups."""
from pathlib import Path
import json
import argparse
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'creative/signature-native-preview'
def load(path):
    raw=path.read_bytes();assert len(raw)%(1920*4)==0
    h=len(raw)//(1920*4);p=np.frombuffer(raw,np.uint8).reshape(h,1920,4).copy()
    a=p[:,:,3:4].astype(float)
    p[:,:,:3]=np.clip(np.rint(p[:,:,:3].astype(float)*255/np.maximum(a,1)),0,255).astype(np.uint8)
    p[p[:,:,3]==0,:3]=0
    return Image.fromarray(p,'RGBA')
def main():
    global OUT
    parser=argparse.ArgumentParser();parser.add_argument('--capture-dir',type=Path,default=ROOT/'validation');parser.add_argument('--output-dir',type=Path,default=OUT);args=parser.parse_args();OUT=args.output_dir
    styles=json.loads((ROOT/'integrations/signature/catalog.json').read_text())['styles'];OUT.mkdir(exist_ok=True)
    html=['<!doctype html><meta charset="utf-8"><title>Signature · render nativo</title>',
      '<style>body{background:#242a34;color:#eee;font:16px Arial;margin:24px}img{display:block;width:100%;margin:12px 0}article{padding:16px 0;border-bottom:1px solid #59616f}p{line-height:1.5;max-width:1000px}</style>',
      '<h1>Signature · primeras capturas nativas</h1>',
      '<p>Capturas del módulo compilado, renderizado con OBS y Direct3D 11 en un proceso aislado de pruebas. Los textos son fuentes nativas editables. Los datos son ejemplos y el tren usa la vista previa local; estas capturas no acreditan una emisión real ni actividad Twitch real.</p>',
      '<p>Base de 1920 × 100. Breaking News conserva el ancho automático de 1248 px. El ajuste final de tipografía y los tamaños personalizados continúan sujetos a revisión visual.</p>']
    sheet=Image.new('RGB',(1920,160*len(styles)),'#242a34');draw=ImageDraw.Draw(sheet)
    for i,style in enumerate(styles):
        id=style['id'];main_image=load(args.capture_dir/f'signature-text-{id}.rgba');hype=load(args.capture_dir/f'signature-hype-{id}.rgba')
        main_image.save(OUT/f'{id}-text.png');hype.save(OUT/f'{id}-hype.png')
        html.append(f'<article><h2>{style["name"]}</h2><p>Barra principal</p><img src="{id}-text.png"><p>Con Breaking News</p><img src="{id}-hype.png"></article>')
        draw.text((0,i*160),style['name'],fill='white');sheet.paste(hype,(0,i*160+20),hype)
    (OUT/'index.html').write_text('\n'.join(html),encoding='utf-8');sheet.save(OUT/'native-comparison.png')
    print('Saved eleven native text and Hype capture pairs:',OUT)
if __name__=='__main__':main()
