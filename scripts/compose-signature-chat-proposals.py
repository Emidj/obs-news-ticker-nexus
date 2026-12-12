"""Compose design-only chat proposals from generated chat art and intact skins.

No plugin, approved runtime artwork, or installer is changed. The new chat strip
is normalized by uniform scale and centre reconstruction, never X-only stretch.
"""
from pathlib import Path
import json,hashlib,math,zipfile,html,argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'creative/signature-chat-proposals-20261211'
ASSETS=ROOT/'integrations/signature/resources'
FONT=Path('C:/Windows/Fonts')
STYLES=json.loads((ROOT/'integrations/signature/catalog.json').read_text(encoding='utf-8'))['styles']
ACCENTS=['#e9c774','#ffcd72','#f2ff24','#94f7ff','#f392ee','#b90031','#e3bc75','#103c77','#ffa359','#086a68','#ff7b5d']
LIGHT={'pop-art-riot','porcelain-wave','paper-theatre'}
METRICS=[]
THIN_BORDERS=False

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def text(im,box,value,fill,size=20,center=False,bold=True,angle=0):
    a,b,c,d=box
    for px in range(size,5,-1):
        font=ImageFont.truetype(str(FONT/('arialbd.ttf' if bold else 'arial.ttf')),px)
        bounds=font.getbbox(value)
        mask=Image.new('L',(bounds[2]-bounds[0]+8,bounds[3]-bounds[1]+8))
        ImageDraw.Draw(mask).text((4-bounds[0],4-bounds[1]),value,font=font,fill=255)
        mask=mask.crop(mask.getbbox())
        if angle:mask=mask.rotate(angle,Image.Resampling.BICUBIC,expand=True);mask=mask.crop(mask.getbbox())
        if mask.width<=c-a-4 and mask.height<=d-b-2:break
    x=round((a+c-mask.width)/2) if center else a+2
    y=round((b+d-mask.height)/2)
    stamp=Image.new('RGBA',mask.size,fill);stamp.putalpha(mask);im.alpha_composite(stamp,(x,y))
    METRICS.append({'text':value,'box':list(box),'ink':[x,y,x+mask.width,y+mask.height],'vertical_error':y+mask.height/2-(b+d)/2})
    return mask.width

def normalize_chat(path):
    source=Image.open(path).convert('RGBA');p=np.asarray(source)
    occupied=(p[:,:,3]>150).sum(1)
    rows=np.flatnonzero(occupied>source.width*.25)
    if not len(rows):raise ValueError('No continuous chat strip in '+str(path))
    y0=max(0,int(rows[0])-2);y1=min(source.height,int(rows[-1])+3)
    band=source.crop((0,y0,source.width,y1))
    alpha=np.asarray(band)[:,:,3];cols=np.flatnonzero((alpha>100).sum(0)>band.height*.1)
    band=band.crop((int(cols[0]),0,int(cols[-1])+1,band.height))
    ratio=40/band.height
    band=band.resize((round(band.width*ratio),40),Image.Resampling.LANCZOS)
    cap=min(160,band.width//12)
    result=Image.new('RGBA',(1920,40))
    result.paste(band.crop((0,0,cap,40)),(0,0))
    result.paste(band.crop((band.width-cap,0,band.width,40)),(1920-cap,0))
    center=band.crop((cap,0,band.width-cap,40));space=1920-2*cap
    if center.width>=space:
        x=(center.width-space)//2;result.paste(center.crop((x,0,x+space,40)),(cap,0))
    else:
        # Mirrored continuation preserves border height and material scale.
        x=cap;i=0
        while x<1920-cap:
            tile=center if i%2==0 else ImageOps.mirror(center)
            width=min(tile.width,1920-cap-x);result.paste(tile.crop((0,0,width,40)),(x,0));x+=width;i+=1
    if THIN_BORDERS:
        # Reconstruct only the new chat lane, preserving its original end caps.
        # Two-pixel rims plus a 36px material face; no X/Y-only scaling.
        a=np.asarray(result)
        occupied=np.flatnonzero(np.median(a[:,300:1620,3],axis=1)>128)
        top=int(occupied[0]);bottom=int(occupied[-1])+1
        slim=Image.new('RGBA',(1920,40))
        slim.paste(result.crop((0,top,1920,min(top+2,bottom))),(0,0))
        slim.paste(result.crop((0,max(top,bottom-2),1920,bottom)),(0,38))
        # Preserve the approved proposal's reading material and its contrast.
        previous=ROOT/'creative/signature-chat-proposals-20261211'/path.stem/'chat-skin.png'
        material_source=Image.open(previous).convert('RGBA') if previous.exists() else result
        material=material_source.crop((0,15,1920,25))
        y=2;i=0
        while y<38:
            tile=material if i%2==0 else ImageOps.flip(material)
            h=min(tile.height,38-y);slim.paste(tile.crop((0,0,1920,h)),(0,y));y+=h;i+=1
        # Blend the small end ornaments into the thinner rim, avoiding a step.
        mask=np.zeros((40,1920),dtype=np.uint8)
        for x in range(110):
            value=255 if x<55 else round(255*(1+math.cos(math.pi*(x-55)/55))/2)
            mask[:,x]=value;mask[:,1919-x]=value
        slim=Image.composite(material_source,slim,Image.fromarray(mask))
        result=slim
    return result,{'generated_crop':[int(cols[0]),y0,int(cols[-1])+1,y1],'uniform_scale':ratio,'scaled_width':band.width,'endcap_width':cap,'target':[1920,40],'horizontal_stretch':False,'rim_height_px':2 if THIN_BORDERS else None,'reading_face_height_px':36 if THIN_BORDERS else None}

def base_text(main,j):
    im=main.copy();r=j['text_safe_rects'];colors=j['default_text_colors'];rot=j['text_rotation_degrees_ccw']
    text(im,r['header'],'YOUR CHANNEL',colors['header'],22,True,angle=rot.get('header',0))
    text(im,r['subtitle'],'ON AIR',colors['subtitle'],18,True,angle=rot.get('subtitle',0))
    a,b,c,d=r['upper']
    if 'music_label' in r:text(im,r['music_label'],'NOW PLAYING',colors['upper'],18,True)
    else:text(im,(a,b,min(a+160,c),d),'NOW PLAYING',colors['upper'],18);a+=172
    text(im,(a,b,c-410,d),'Artist — Track title',colors['upper'],22)
    text(im,(c-400,b,c-132,d),'23°C  MADRID',colors['upper'],20,True)
    text(im,(c-122,b,c,d),'18:24:36',colors['upper'],20,True)
    text(im,r['news'],'LAST SUB — Alex   •   DAILY SUBS — 9   •   DAILY BITS — 1200   •   YOUR NEWS HEADLINE',colors['news'],22)
    return im

def chat_example(skin,id,accent,phase=0):
    im=skin.copy();fg='#152435' if id in LIGHT else '#fff8ed'
    text(im,(86,3,214,37),'LIVE CHAT',accent,19,True)
    draw=ImageDraw.Draw(im);draw.line((216,10,216,30),fill=accent,width=1)
    lane=Image.new('RGBA',(3300,40));x=12
    for user,msg in [('LunaDJ:','What a track!'),('AlexMix:','Loving this set!'),('BeatFan:','Let’s go!')]:
        x+=text(lane,(x,3,x+250,37),user,accent,23)+12
        x+=text(lane,(x,3,x+460,37),msg,fg,23,bold=False)+20
        # Example emoji-like artwork, not a claim of Twitch emote integration.
        d=ImageDraw.Draw(lane);cy=20
        if user=='LunaDJ:':
            d.ellipse((x,cy-8,x+9,cy+1),fill='#ff607b');d.ellipse((x+8,cy-8,x+17,cy+1),fill='#ff607b');d.polygon([(x,cy-3),(x+17,cy-3),(x+9,cy+11)],fill='#ff607b')
        elif user=='AlexMix:':
            points=[(x+10+10*math.cos(-math.pi/2+n*math.pi/5)*(1 if n%2==0 else .45),cy+10*math.sin(-math.pi/2+n*math.pi/5)*(1 if n%2==0 else .45)) for n in range(10)];d.polygon(points,fill='#ffce4d')
        else:
            d.ellipse((x,cy-10,x+20,cy+10),fill='#ffce4d');d.ellipse((x+5,cy-3,x+7,cy),fill='#202631');d.ellipse((x+13,cy-3,x+15,cy),fill='#202631');d.arc((x+5,cy-2,x+15,cy+6),0,180,fill='#202631',width=2)
        x+=50;text(lane,(x,3,x+30,37),'•',fg,23);x+=60
    repeat=Image.new('RGBA',(x*2,40));repeat.alpha_composite(lane.crop((0,0,x,40)),(0,0));repeat.alpha_composite(lane.crop((0,0,x,40)),(x,0))
    start=phase%x;im.alpha_composite(repeat.crop((start,0,start+1600,40)),(240,0))
    return im

def title(draw,xy,value,size=26,fill='#f1f4fa'):
    draw.text(xy,value,font=ImageFont.truetype(str(FONT/'arialbd.ttf'),size),fill=fill)

def main():
    global OUT,THIN_BORDERS
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path);parser.add_argument('--thin-borders',action='store_true');args=parser.parse_args()
    if args.output:OUT=args.output.resolve()
    THIN_BORDERS=args.thin_borders
    OUT.mkdir(parents=True,exist_ok=True);raw=OUT/'generated';raw.mkdir(exist_ok=True)
    paths=json.loads((OUT/'generation-inputs.json').read_text(encoding='utf-8'));checks=[];previews=[]
    for index,s in enumerate(STYLES):
        id=s['id'];folder=OUT/id;folder.mkdir(exist_ok=True);src=ASSETS/id;j=json.loads((src/'layout.json').read_text(encoding='utf-8'))
        original=Image.open(src/'main.png').convert('RGBA');hype=Image.open(src/'hype.png').convert('RGBA')
        assert original.size==(1920,100) and hype.size==(1248,28)
        before={'main':sha(src/'main.png'),'hype':sha(src/'hype.png')}
        gen=Path(paths[id]);copy=raw/(id+'.png')
        if not copy.exists():copy.write_bytes(gen.read_bytes())
        chat,normalization=normalize_chat(copy);chat.save(folder/'chat-skin.png')
        base=base_text(original,j)
        bg=Image.new('RGBA',(1920,128));bg.alpha_composite(base,(0,28));bg.save(folder/'base.png')
        hs=hype.copy();hcolor='#17212b' if id in LIGHT else '#ffffff'
        for key,value in zip(('badge','message','level','percent','remaining'),('BREAKING NEWS','WE HAVE A HYPE TRAIN!','LEVEL 3','67%','02:14')):
            text(hs,j['hype']['field_rects'][key],value,hcolor,16,True)
        full=Image.new('RGBA',(1920,168));full.alpha_composite(bg,(0,0));full.alpha_composite(chat_example(chat,id,ACCENTS[index]),(0,128));full.save(folder/'chat.png')
        active=full.copy();active.alpha_composite(hs,(0,j['hype']['attach_y']));active.save(folder/'chat-breaking.png')
        # Verify the original skin is preserved before adding separate text.
        plain=Image.new('RGBA',(1920,140));plain.paste(original,(0,0));plain.paste(chat,(0,100))
        assert plain.crop((0,0,1920,100)).tobytes()==original.tobytes()
        plain.save(folder/'clean-skins.png')
        card=Image.new('RGB',(2048,284),'#181d27');d=ImageDraw.Draw(card)
        title(d,(64,22),f'{index+1:02d} · {s["name"]}',28)
        title(d,(64,62),'Base 1920 × 100 intacta · Chat 1920 × 40 · Bordes 2 px' if THIN_BORDERS else 'Base 1920 × 100 intacta · Chat inferior 1920 × 40 · Breaking News 1248 × 28',18,'#aab8ca')
        card.paste(active,(64,94),active);card.save(folder/'proposal.png');previews.append((s,card,chat,full,hs,j))
        checks.append({'id':id,'source_main_sha256':before['main'],'source_hype_sha256':before['hype'],'original_files_unchanged':before=={'main':sha(src/'main.png'),'hype':sha(src/'hype.png')},'base_pixels_identical':True,'base_size':[1920,100],'chat_size':[1920,40],'hype_size':[1248,28],'composite_size':[1920,168],'chat_origin':[0,128],'base_origin':[0,28],'hype_origin':[0,j['hype']['attach_y']],'normalization':normalization})
        print('COMPOSED',id)
    for group,start in enumerate(range(0,11,4),1):
        subset=previews[start:start+4];sheet=Image.new('RGB',(2048,120+284*len(subset)),'#10151f');d=ImageDraw.Draw(sheet)
        title(d,(64,22),f'SIGNATURE · CHAT INFERIOR · {"BORDES FINOS · " if THIN_BORDERS else ""}{group}/3',30)
        title(d,(64,68),'Propuestas gráficas · mensajes y emotes de ejemplo · scroll de derecha a izquierda',20,'#aab8ca')
        for n,(_,card,*_) in enumerate(subset):sheet.paste(card,(0,120+n*284))
        sheet.save(OUT/f'comparativa-{group}.png')
    assert max(abs(m['vertical_error']) for m in METRICS)<=.5
    (OUT/'checks.json').write_text(json.dumps({'styles':checks,'text_vertical_error_max':max(abs(m['vertical_error']) for m in METRICS),'plugin_modified':False,'native_runtime_validation':False},indent=2),encoding='utf-8')
    (OUT/'text-metrics.json').write_text(json.dumps(METRICS,ensure_ascii=False,indent=2),encoding='utf-8')
    page=['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Signature · Chat inferior</title>',
      '<style>body{background:#10151f;color:#e8edf5;font:16px Arial;margin:24px}p{line-height:1.55;max-width:1100px}.bar{display:block;width:100%;height:auto;background:repeating-conic-gradient(#292f3a 0% 25%,#202631 0% 50%) 0/14px 14px}article{padding:18px 0 30px;border-top:1px solid #49556a}button,a{color:inherit}button{background:#283447;padding:8px 14px;border:1px solid #678;border-radius:4px;margin:6px}a{margin-right:15px}</style>',
      '<h1>Signature · propuesta de chat inferior</h1><p>Los 11 diseños originales, a 1920 × 100 px sin estirar. Se añade debajo una banda de chat de 1920 × 40 px. Breaking News mantiene sus 1248 × 28 px y su posición original. La altura de chat es una propuesta para revisión. Texto centrado verticalmente por sus píxeles visibles.</p>',
      '<p>Son láminas de diseño, no capturas de una función implementada. Los símbolos de chat son ejemplos gráficos, no pruebas de compatibilidad de emotes. El scroll previsto va de derecha a izquierda.</p>',
      '<p><button onclick="setView(\'base.png\')">Base original</button><button onclick="setView(\'chat.png\')">Con chat</button><button onclick="setView(\'chat-breaking.png\')">Chat + Breaking News</button></p>']
    for i,(s,*_) in enumerate(previews):
        id=s['id'];page.extend([f'<article><h2>{i+1:02d} · {html.escape(s["name"])}</h2><img class="bar" data-id="{id}" src="{id}/chat-breaking.png"><p><a href="{id}/chat-breaking.png">PNG a 1920 px</a><a href="{id}/proposal.png">Lámina individual</a><a href="{id}/chat-skin.png">Fondo de chat sin texto</a></p></article>'])
    page.append('<script>function setView(name){document.querySelectorAll(".bar").forEach(i=>i.src=i.dataset.id+"/"+name)}</script>')
    (OUT/'index.html').write_text('\n'.join(page),encoding='utf-8')
    with zipfile.ZipFile(OUT/'Signature-chat-11-propuestas.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file() and p.suffix!='.zip' and 'generated' not in p.parts:z.write(p,p.relative_to(OUT))

if __name__=='__main__':main()
