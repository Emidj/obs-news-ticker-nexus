"""Design-only layout: attach existing chat artwork behind immutable tickers.

No plugin changes or regeneration of approved ticker artwork. Existing images
are composed as separate layers. Extra chat height is inserted below the fixed
base; its bottom rim is moved, not scaled, and text stays vertically centered.
"""
from pathlib import Path
import json,math,hashlib,zipfile,importlib.util
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps

ROOT=Path(__file__).resolve().parents[1]
PREVIOUS=ROOT/'creative/signature-chat-thin-borders-20261211'
OUT=ROOT/'creative/signature-chat-attached-20261211'
RESOURCES=ROOT/'integrations/signature/resources'
spec=importlib.util.spec_from_file_location('proposal_composer',ROOT/'scripts/compose-signature-chat-proposals.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
STYLES=c.STYLES

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

@lru_cache(maxsize=11)
def footer_profile(id):
    a=np.asarray(Image.open(RESOURCES/id/'main.png').convert('RGBA'))[:,:,3]
    occupied=a>180
    last=np.max(np.where(occupied,np.arange(100)[:,None],-1),axis=0)
    return np.maximum(last,0)+1

def tile_material(skin,height):
    pixels=np.array(skin.crop((0,15,1920,25)))
    # Corner ornaments are separate fixed-size layers, not a repeatable texture.
    pixels[:,:128]=pixels[:,128:129];pixels[:,1792:]=pixels[:,1791:1792]
    material=Image.fromarray(pixels)
    out=Image.new('RGBA',(1920,height))
    for y in range(0,height,10):
        tile=material if (y//10)%2==0 else ImageOps.flip(material)
        h=min(10,height-y);out.paste(tile.crop((0,0,1920,h)),(0,y))
    return out

def background(id,height):
    skin=Image.open(PREVIOUS/id/'chat-skin.png').convert('RGBA')
    out=Image.new('RGBA',(1920,128+height))
    # This apron follows the real lower silhouette. It does not paint over it.
    material=tile_material(skin,100+height)
    apron=np.array(material)
    y=np.arange(100+height)[:,None]
    profile=footer_profile(id)
    floor=int(np.percentile(profile[240:1810],10))
    profile=profile.copy();profile[:110]=np.maximum(profile[:110],floor);profile[1810:]=np.maximum(profile[1810:],floor)
    apron[:,:,3]=np.where(y>=profile[None,:],apron[:,:,3],0)
    out.alpha_composite(Image.fromarray(apron),(0,28))
    # Only the bottom rim is needed: the ticker's own footer is the separator.
    out.alpha_composite(skin.crop((0,38,1920,40)),(0,126+height))
    # Keep the new band's decorative end caps at their original pixel scale.
    # Their position follows the bottom edge when height increases.
    caps=Image.new('RGBA',(1920,40));caps.paste(skin.crop((0,0,110,40)),(0,0));caps.paste(skin.crop((1810,0,1920,40)),(1810,0))
    alpha=np.asarray(caps.getchannel('A')).copy()
    for x in range(110):
        strength=1 if x<55 else (1+math.cos(math.pi*(x-55)/55))/2
        alpha[:,x]=np.rint(alpha[:,x]*strength).astype(np.uint8)
        alpha[:,1919-x]=np.rint(alpha[:,1919-x]*strength).astype(np.uint8)
    caps.putalpha(Image.fromarray(alpha));out.alpha_composite(caps,(0,88+height))
    return out

def compose(id,height,accent,hype=True):
    out=background(id,height)
    original=Image.open(PREVIOUS/id/('chat-breaking.png' if hype else 'base.png')).convert('RGBA').crop((0,0,1920,128))
    # Original text, geometry, decorative footer and Breaking News are untouched.
    out.alpha_composite(original,(0,0))
    clear=Image.new('RGBA',(1920,40))
    words=c.chat_example(clear,id,accent)
    out.alpha_composite(words,(0,128+(height-40)//2))
    return out,original

def card(id,name,index,height=40):
    active,original=compose(id,height,c.ACCENTS[index])
    im=Image.new('RGB',(2048,284+height-40),'#181d27');d=ImageDraw.Draw(im)
    c.title(d,(64,22),f'{index+1:02d} · {name}',28)
    c.title(d,(64,62),f'Ticker 1920 × 100 fijo · Chat inferior unido · Altura añadida {height} px',18,'#aab8ca')
    im.paste(active,(64,94),active)
    return im,active,original

def main():
    OUT.mkdir(parents=True,exist_ok=True);records=[];cards=[];height_cards=[]
    for index,s in enumerate(STYLES):
        id=s['id'];folder=OUT/id;folder.mkdir(exist_ok=True)
        source_hashes={k:sha(RESOURCES/id/k) for k in ('main.png','hype.png','layout.json')}
        first,normal,original=card(id,s['name'],index,40)
        taller_card,taller,_=card(id,s['name'],index,64)
        first.save(folder/'proposal.png');normal.save(folder/'chat-breaking-40.png');taller.save(folder/'chat-breaking-64.png')
        compose(id,40,c.ACCENTS[index],False)[0].save(folder/'chat-40.png')
        compose(id,64,c.ACCENTS[index],False)[0].save(folder/'chat-64.png')
        Image.open(PREVIOUS/id/'base.png').save(folder/'base.png')
        # All original fully opaque pixels must remain exact in the new assembly.
        opaque=np.asarray(original)[:,:,3]==255
        assert np.array_equal(np.asarray(normal)[:128][opaque],np.asarray(original)[opaque])
        # An increase in chat height must never move/change the top or base.
        assert normal.crop((0,0,1920,128)).tobytes()==taller.crop((0,0,1920,128)).tobytes()
        assert source_hashes=={k:sha(RESOURCES/id/k) for k in source_hashes}
        # No transparent seam below the original footer across the reading lane.
        bg=np.asarray(background(id,40));gaps=0
        for x in range(240,1810):
            start=28+int(footer_profile(id)[x]);gaps+=int(np.sum(bg[start:129,x,3]<240))
        assert gaps==0,(id,gaps)
        records.append({'id':id,'source_hashes':source_hashes,'original_artwork_unchanged':True,'original_opaque_pixels_identical':True,'base_origin':[0,28],'base_size':[1920,100],'chat_append_origin':[0,128],'chat_heights':[40,64],'total_sizes':[[1920,168],[1920,192]],'extra_height_px':24,'height_growth_direction':'down','top_and_base_pixels_identical_across_heights':True,'transparent_seam_pixels':gaps,'new_top_border':False,'join_strategy':'background apron follows original footer silhouette; original foreground drawn last'})
        cards.append(first)
        growth=Image.new('RGB',(2048,610),'#181d27');d=ImageDraw.Draw(growth)
        c.title(d,(64,16),f'{index+1:02d} · {s["name"]} · CRECIMIENTO HACIA ABAJO',27)
        for row,h in enumerate((40,64)):
            y=84+row*250
            c.title(d,(64,y-26),f'Chat +{h} px · mismo origen del ticker y de Breaking News',19,'#b3c2d5')
            picture=normal if h==40 else taller;growth.paste(picture,(64,y),picture)
            # Fixed guide at the end of the original 100px base, outside the art.
            d.line((42,y+128,60,y+128),fill='#66e2f4',width=2)
            d.line((1988,y+128,2006,y+128),fill='#66e2f4',width=2)
        growth.save(folder/'height-comparison.png');height_cards.append(growth)
        print('ATTACHED',id)
    for group,start in enumerate(range(0,11,4),1):
        part=cards[start:start+4];sheet=Image.new('RGB',(2048,120+284*len(part)),'#10151f');d=ImageDraw.Draw(sheet)
        c.title(d,(64,22),f'SIGNATURE · CHAT PEGADO AL TICKER · {group}/3',30)
        c.title(d,(64,68),'Sin separación · sin doble borde · el aumento de altura se añade hacia abajo',20,'#aab8ca')
        for n,im in enumerate(part):sheet.paste(im,(0,120+n*284))
        sheet.save(OUT/f'comparativa-{group}.png')
    # Three distinct material treatments illustrate height without enlarging fonts.
    examples=[1,5,9];growth_sheet=Image.new('RGB',(2048,120+610*len(examples)),'#10151f');d=ImageDraw.Draw(growth_sheet)
    c.title(d,(64,22),'ALTURA DEL CHAT · +40 px / +64 px',30)
    c.title(d,(64,68),'La base conserva posición y dimensiones. Solo el chat crece por debajo.',20,'#aab8ca')
    for n,i in enumerate(examples):growth_sheet.paste(height_cards[i],(0,120+n*610))
    growth_sheet.save(OUT/'crecimiento-hacia-abajo.png')
    report={'styles':records,'plugin_modified':False,'native_runtime_validation':False,'notes':'Design-only composition. Transparent former footer padding is filled behind the unchanged artwork to make the visible join. Sample emoticons do not demonstrate Twitch integration.'}
    (OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    page=['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Signature · chat pegado</title>',
      '<style>body{background:#10151f;color:#e8edf5;font:16px Arial;margin:24px}p{line-height:1.55;max-width:1100px}.stage{position:relative;width:100%;aspect-ratio:1920/192;background:repeating-conic-gradient(#292f3a 0% 25%,#202631 0% 50%) 0/14px 14px}.stage img{position:absolute;top:0;left:0;width:100%;height:auto}article{padding:18px 0 30px;border-top:1px solid #49556a}button,a{color:inherit}button{background:#283447;padding:8px 14px;border:1px solid #678;border-radius:4px;margin:6px}a{margin-right:15px}</style>',
      '<h1>Signature · chat unido al ticker</h1><p>Los 11 ticker conservan su base de 1920 × 100 y Breaking News conserva su posición y anchura. El fondo del chat prolonga la unión por detrás del remate original, sin hueco y sin añadir otro borde superior. El texto y los emoticonos son ejemplos gráficos.</p>',
      '<p><button onclick="height=40;refresh()">Chat +40 px</button><button onclick="height=64;refresh()">Chat +64 px</button><button onclick="hype=!hype;refresh()">Alternar Breaking News</button><button onclick="base=!base;refresh()">Alternar chat</button></p><p>Al alternar alturas, el origen superior se mantiene fijo. Solo cambia el borde inferior del chat. Propuestas visuales, sin cambios en el plugin.</p>']
    for i,s in enumerate(STYLES):
        id=s['id'];page.append(f'<article><h2>{i+1:02d} · {s["name"]}</h2><div class="stage"><img data-id="{id}" src="{id}/chat-breaking-40.png"></div><p><a href="{id}/proposal.png">Lámina individual</a><a href="{id}/height-comparison.png">Comparar alturas</a><a href="{id}/chat-breaking-40.png">PNG a 1920 px</a></p></article>')
    page.append('<script>let height=40,hype=true,base=false;function refresh(){document.querySelectorAll(".stage img").forEach(i=>i.src=i.dataset.id+"/"+(base?"base.png":(hype?"chat-breaking-":"chat-")+height+".png"))}</script>')
    (OUT/'index.html').write_text('\n'.join(page),encoding='utf-8')
    with zipfile.ZipFile(OUT/'Signature-chat-unido-11-disenos.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT.rglob('*')):
            if f.is_file() and f.suffix!='.zip':z.write(f,f.relative_to(OUT))

if __name__=='__main__':main()
