"""Design previews using bounded transparent chat frames, never a backing plane."""
from pathlib import Path
import json,hashlib,zipfile,importlib.util,math
import numpy as np
from PIL import Image,ImageDraw,ImageOps
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'creative/signature-chat-cutouts-20261211'
PREVIOUS=ROOT/'creative/signature-chat-thin-borders-20261211'
RESOURCES=ROOT/'integrations/signature/resources'
spec=importlib.util.spec_from_file_location('composer',ROOT/'scripts/compose-signature-chat-proposals.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize(path):
    raw=Image.open(path).convert('RGBA');a=np.array(raw);a[a[:,:,3]<8]=0;raw=Image.fromarray(a)
    box=raw.getbbox();assert box,'Empty generated frame'
    strip=raw.crop(box);scale=40/strip.height
    strip=strip.resize((round(strip.width*scale),40),Image.Resampling.LANCZOS)
    cap=min(150,strip.width//10);middle=strip.crop((cap,0,strip.width-cap,40))
    out=Image.new('RGBA',(1920,40));out.paste(strip.crop((0,0,cap,40)),(0,0));out.paste(strip.crop((strip.width-cap,0,strip.width,40)),(1920-cap,0))
    x=cap;i=0
    while x<1920-cap:
        tile=middle if i%2==0 else ImageOps.mirror(middle);w=min(tile.width,1920-cap-x)
        out.paste(tile.crop((0,0,w,40)),(x,0));x+=w;i+=1
    # The central reading face is solid material. Preserve all exterior cuts;
    # close only accidental holes enclosed between its own top/bottom edges.
    p=np.array(out)
    for x in range(110,1810):
        rows=np.flatnonzero(p[:,x,3]>100)
        if len(rows):p[rows[0]:rows[-1]+1,x,3]=255
    out=Image.fromarray(p)
    if path.stem=='toxic-graffiti':
        # Keep the new torn endcaps, but use the reviewed narrow painted lane
        # for the centre: the generated long drips must not consume reading height.
        previous=np.array(Image.open(PREVIOUS/'toxic-graffiti/chat-skin.png').convert('RGBA'))
        p=np.array(out);p[:,110:1810]=previous[:,110:1810]
        for x in range(110,1810):
            top=1+(x//23)%2;bottom=39-(x//19)%2
            p[:top,x,3]=0;p[bottom:,x,3]=0
        out=Image.fromarray(p)
    return out,{'crop':list(box),'uniform_scale':scale,'scaled_width':strip.width,'horizontal_stretch':False}

def frame_resize(skin,height,id,baseline_height):
    """Scale the new frame uniformly, then remove excess empty middle width.

    Every end ornament and exterior alpha cut is kept as a single piece.
    The original ticker is never rescaled or edited.
    """
    scale=baseline_height/40
    large=skin.resize((round(skin.width*scale),baseline_height),Image.Resampling.LANCZOS)
    cap=min(300,round(150*scale));out=Image.new('RGBA',(1920,baseline_height))
    out.paste(large.crop((0,0,cap,baseline_height)),(0,0))
    out.paste(large.crop((large.width-cap,0,large.width,baseline_height)),(1920-cap,0))
    need=1920-2*cap;start=(large.width-need)//2
    out.paste(large.crop((start,0,start+need,baseline_height)),(cap,0))
    if height>baseline_height:
        extra=height-baseline_height;at=baseline_height-40
        grown=Image.new('RGBA',(1920,height));grown.paste(out.crop((0,0,1920,at)),(0,0))
        row=out.crop((0,at,1920,at+1))
        for y in range(extra):grown.paste(row,(0,at+y))
        grown.paste(out.crop((0,at,1920,baseline_height)),(0,at+extra));out=grown
    return out

def prepare_layer(id,skin,height):
    main=np.array(Image.open(RESOURCES/id/'main.png').convert('RGBA'))
    profile=np.max(np.where(main[:,:,3]>180,np.arange(100)[:,None],-1),axis=0)+1
    a=np.array(skin)[:,:,3];first=np.min(np.where(a>180,np.arange(40)[:,None],40),axis=0)
    anchor=int(np.min(profile[240:1810]-first[240:1810]))-2
    anchor=max(45,min(anchor,95));panel=frame_resize(skin,100+height-anchor,id,140-anchor)
    p=np.array(panel);ys=anchor+np.arange(panel.height)[:,None]
    # Trim its top to the original footer silhouette. Nothing fills outside it.
    p[:,:,3]=np.where(ys>=profile[None,:]-2,p[:,:,3],0)
    panel=Image.fromarray(p);out=Image.new('RGBA',(1920,128+height));out.paste(panel,(0,28+anchor))
    alpha=np.asarray(out)[:,:,3]
    return out,{'anchor_relative_to_base':anchor,'panel_height':panel.height,'transparent_pixels_in_panel':int((p[:,:,3]==0).sum()),'outer_corner_transparent_pixels':int((p[:,:100,3]==0).sum()+(p[:,-100:,3]==0).sum()),'no_backing_plane':True}

def render(id,skin,height,accent,hype=True):
    layer,stats=prepare_layer(id,skin,height)
    before=Image.open(PREVIOUS/id/('chat-breaking.png' if hype else 'base.png')).convert('RGBA').crop((0,0,1920,128))
    final=layer.copy();final.alpha_composite(before)
    words=c.chat_example(Image.new('RGBA',(1920,40)),id,accent)
    w=np.array(words);w[:,1760:]=0;words=Image.fromarray(w)
    # Centre visible ink within the actual opaque face, not the sprite canvas.
    a=np.asarray(layer)[:,:,3];rows=np.flatnonzero((np.quantile(a[:,240:1760],.1,axis=1)>220)&(np.arange(layer.height)>=128))
    top=int(rows[0])+1;bottom=int(rows[-1]);box=words.getbbox();ink=words.crop((0,box[1],1920,box[3]))
    if ink.height>bottom-top:
        scale=(bottom-top)/ink.height;ink=ink.resize((round(ink.width*scale),bottom-top),Image.Resampling.LANCZOS)
    final.alpha_composite(ink,(0,round((top+bottom-ink.height)/2)))
    original_opaque=np.asarray(before)[:,:,3]==255
    assert np.array_equal(np.asarray(before)[original_opaque],np.asarray(final)[:128][original_opaque])
    return final,layer,stats

def checker(size,light=False):
    w,h=size;yy,xx=np.indices((h,w));v=((xx//12+yy//12)%2)
    colors=np.array([[189,194,204],[222,225,230]] if light else [[43,51,65],[60,70,86]],dtype=np.uint8)
    return Image.fromarray(colors[v],'RGB')

def presentation(image):
    bg=checker(image.size);bg.paste(image,(0,0),image);return bg

def main():
    OUT.mkdir(parents=True,exist_ok=True);rawdir=OUT/'generated';rawdir.mkdir(exist_ok=True)
    paths=json.loads((OUT/'generation-inputs.json').read_text(encoding='utf-8'));cards=[];records=[]
    for i,s in enumerate(c.STYLES):
        id=s['id'];folder=OUT/id;folder.mkdir(exist_ok=True);raw=rawdir/(id+'.png');raw.write_bytes(Path(paths[id]).read_bytes())
        skin,norm=normalize(raw);skin.save(folder/'chat-frame.png')
        hashes={n:sha(RESOURCES/id/n) for n in ('main.png','hype.png','layout.json')}
        pictures=[]
        for height in (40,64):
            picture,layer,stats=render(id,skin,height,c.ACCENTS[i]);picture.save(folder/f'chat-breaking-{height}.png');layer.save(folder/f'chat-layer-{height}.png');pictures.append(picture)
            render(id,skin,height,c.ACCENTS[i],False)[0].save(folder/f'chat-{height}.png')
            assert stats['outer_corner_transparent_pixels']>0,(id,'No exterior cutouts')
        assert pictures[0].crop((0,0,1920,128)).tobytes()==pictures[1].crop((0,0,1920,128)).tobytes()
        assert hashes=={n:sha(RESOURCES/id/n) for n in hashes}
        Image.open(PREVIOUS/id/'base.png').save(folder/'base.png')
        card=Image.new('RGB',(2048,284),'#181d27');d=ImageDraw.Draw(card)
        c.title(d,(64,22),f'{i+1:02d} · {s["name"]}',28)
        c.title(d,(64,62),'Contorno recortado · transparencia exterior real · ticker original fijo',18,'#b3c2d5')
        card.paste(presentation(pictures[0]),(64,94));card.save(folder/'proposal.png');cards.append(card)
        detail=Image.new('RGB',(1920,430),'#181d27');d=ImageDraw.Draw(detail)
        c.title(d,(30,16),s['name']+' · CONTORNOS Y TRANSPARENCIA',26)
        proof=presentation(pictures[0]);left=proof.crop((0,70,320,168)).resize((960,294));right=proof.crop((1600,70,1920,168)).resize((960,294))
        detail.paste(left,(0,75));detail.paste(right,(960,75));detail.save(folder/'cutout-detail.png')
        growth=Image.new('RGB',(2048,590),'#181d27');d=ImageDraw.Draw(growth)
        c.title(d,(64,16),s['name']+' · +40 / +64 px, crecimiento inferior',26)
        for n,picture in enumerate(pictures):growth.paste(presentation(picture),(64,78+n*248))
        growth.save(folder/'height-comparison.png')
        records.append({'id':id,'source_hashes':hashes,'original_sources_unchanged':True,'original_opaque_pixels_identical':True,'top_identical_across_heights':True,'base_origin':[0,28],'base_size':[1920,100],'hype_size':[1248,28],'heights':[40,64],'normalization':norm,'chat_frame':stats})
        print('CUTOUT',id,stats['outer_corner_transparent_pixels'])
    for group,start in enumerate(range(0,11,4),1):
        part=cards[start:start+4];sheet=Image.new('RGB',(2048,120+284*len(part)),'#10151f');d=ImageDraw.Draw(sheet)
        c.title(d,(64,22),f'SIGNATURE · CHAT CON RECORTES Y TRANSPARENCIA · {group}/3',29)
        c.title(d,(64,68),'El damero indica transparencia: no hay un rectángulo de fondo detrás del marco.',20,'#b3c2d5')
        for n,im in enumerate(part):sheet.paste(im,(0,120+n*284))
        sheet.save(OUT/f'comparativa-{group}.png')
    report={'styles':records,'plugin_modified':False,'native_runtime_validation':False,'rendering':'Actual PNG alpha. No rectangular apron, matte, or underlay; original foreground and texts composed unchanged.'}
    (OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    page=['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Signature · recortes transparentes</title>',
      '<style>body{background:#10151f;color:#e8edf5;font:16px Arial;margin:24px}p{line-height:1.55;max-width:1100px}.stage{position:relative;width:100%;aspect-ratio:1920/192;background:repeating-conic-gradient(#2b3341 0% 25%,#3c4656 0% 50%) 0/24px 24px}.stage img{position:absolute;top:0;left:0;width:100%;height:auto}article{padding:18px 0 30px;border-top:1px solid #49556a}button,a{color:inherit}button{background:#283447;padding:8px 14px;border:1px solid #678;border-radius:4px;margin:6px}a{margin-right:15px}</style>',
      '<h1>Signature · chat con recortes y transparencia</h1><p>El damero es solo el visor de transparencia; no forma parte del PNG. Se eliminó el relleno rectangular. Cada chat usa su propio marco y contorno, unido al borde inferior del ticker. Base original 1920 × 100 fija, Breaking News intacto, crecimiento únicamente hacia abajo. Texto y emoticonos de ejemplo; no es una función implementada en OBS.</p>',
      '<button onclick="height=40;refresh()">Chat +40 px</button><button onclick="height=64;refresh()">Chat +64 px</button><button onclick="hype=!hype;refresh()">Alternar Breaking News</button><button onclick="base=!base;refresh()">Alternar chat</button><button onclick="document.querySelectorAll(\'.stage\').forEach(x=>x.style.background=\'#586475\')">Fondo liso</button>']
    for i,s in enumerate(c.STYLES):
        id=s['id'];page.append(f'<article><h2>{i+1:02d} · {s["name"]}</h2><div class="stage"><img data-id="{id}" src="{id}/chat-breaking-40.png"></div><p><a href="{id}/chat-breaking-40.png">PNG transparente a 1920 px</a><a href="{id}/cutout-detail.png">Ampliar recortes</a><a href="{id}/height-comparison.png">Comparar alturas</a></p></article>')
    page.append('<script>let height=40,hype=true,base=false;function refresh(){document.querySelectorAll(".stage img").forEach(i=>i.src=i.dataset.id+"/"+(base?"base.png":(hype?"chat-breaking-":"chat-")+height+".png"))}</script>')
    (OUT/'index.html').write_text('\n'.join(page),encoding='utf-8')
    with zipfile.ZipFile(OUT/'Signature-chat-transparente-11-propuestas.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT.rglob('*')):
            if f.is_file() and f.suffix!='.zip' and 'generated' not in f.parts and f.name!='generation-inputs.json':z.write(f,f.relative_to(OUT))

if __name__=='__main__':main()
