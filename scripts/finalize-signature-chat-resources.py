"""Prepare reviewable chat artwork/masks. Does not build or change the plugin."""
from pathlib import Path
import argparse,json,hashlib,zipfile,math,importlib.util
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageOps
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'creative/signature-chat-cutouts-20261211'
BASE=ROOT/'integrations/signature/resources'
PACK=ROOT/'integrations/signature-chat/resources'
REVIEW=ROOT/'creative/signature-chat-final-review-20261211'
spec=importlib.util.spec_from_file_location('proposal',ROOT/'scripts/compose-signature-chat-proposals.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
spec2=importlib.util.spec_from_file_location('cutouts',ROOT/'scripts/compose-signature-chat-cutouts.py');old=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(old)
FONTS=Path('C:/Windows/Fonts')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def writej(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def toxic_normalize(path):
    raw=Image.open(path).convert('RGBA');a=np.array(raw);a[a[:,:,3]<8]=0;raw=Image.fromarray(a)
    box=raw.getbbox();im=raw.crop(box);ratio=40/im.height
    im=im.resize((round(im.width*ratio),40),Image.Resampling.LANCZOS)
    cap=min(140,im.width//10);result=Image.new('RGBA',(1920,40));result.paste(im.crop((0,0,cap,40)),(0,0));result.paste(im.crop((im.width-cap,0,im.width,40)),(1920-cap,0))
    need=1920-2*cap;center=im.crop((cap,0,im.width-cap,40))
    if center.width>=need:
        start=(center.width-need)//2;result.paste(center.crop((start,0,start+need,40)),(cap,0))
    else:
        x=cap;i=0
        while x<1920-cap:
            tile=center if i%2==0 else ImageOps.mirror(center);w=min(tile.width,1920-cap-x);result.paste(tile.crop((0,0,w,40)),(x,0));x+=w;i+=1
    return result

def height_variant(template,height):
    # Keep every original-base coordinate fixed; edit only rows below y=100.
    if height==40:return template.copy()
    im=Image.new('RGBA',(1920,100+height));im.paste(template.crop((0,0,1920,100)),(0,0))
    if height<40:im.paste(template.crop((0,140-height,1920,140)),(0,100))
    else:
        extra=height-40;row=template.crop((0,100,1920,101))
        for y in range(extra):im.paste(row,(0,100+y))
        im.paste(template.crop((0,100,1920,140)),(0,100+extra))
    return im

def sample_words(id,accent):
    im=Image.new('RGBA',(1920,36));fg='#152435' if id in c.LIGHT else '#fff8ed'
    c.text(im,(128,1,240,35),'LIVE CHAT',accent,18,True)
    ImageDraw.Draw(im).line((250,10,250,26),fill=accent,width=1)
    x=266
    for user,message in [('LunaDJ:','What a track!'),('AlexMix:','Loving this set!'),('BeatFan:','Let’s go!')]:
        x+=c.text(im,(x,1,x+225,35),user,accent,23)+10
        x+=c.text(im,(x,1,x+380,35),message,fg,23,bold=False)+16
        d=ImageDraw.Draw(im);cy=18
        if user=='LunaDJ:':
            d.ellipse((x,cy-8,x+9,cy+1),fill='#ff607b');d.ellipse((x+8,cy-8,x+17,cy+1),fill='#ff607b');d.polygon([(x,cy-3),(x+17,cy-3),(x+9,cy+11)],fill='#ff607b')
        elif user=='AlexMix:':
            points=[(x+10+10*math.cos(-math.pi/2+n*math.pi/5)*(1 if n%2==0 else .45),cy+10*math.sin(-math.pi/2+n*math.pi/5)*(1 if n%2==0 else .45)) for n in range(10)];d.polygon(points,fill='#ffce4d')
        else:
            d.ellipse((x,cy-10,x+20,cy+10),fill='#ffce4d');d.ellipse((x+5,cy-3,x+7,cy),fill='#202631');d.ellipse((x+13,cy-3,x+15,cy),fill='#202631');d.arc((x+5,cy-2,x+15,cy+6),0,180,fill='#202631',width=2)
        x+=42
        if user!='BeatFan:':x+=c.text(im,(x,1,x+25,35),'•',fg,21)+24
    box=im.getbbox();return im.crop((0,box[1],1920,box[3]))

def masks(bg,id,height):
    p=np.asarray(bg);alpha=p[:,:,3];rgb=p[:,:,:3].astype(float);lum=rgb@np.array([.2126,.7152,.0722]);spread=rgb.max(2)-rgb.min(2)
    body=((lum>155)&(spread<95)) if id in c.LIGHT else ((rgb.max(2)<155)&(lum<125))
    material=np.where(body,alpha,0).astype(np.uint8)
    accents=(alpha.astype(np.uint16)-material).astype(np.uint8)
    rows=np.flatnonzero((np.quantile(alpha[:,260:1760],.1,axis=1)>220)&(np.arange(bg.height)>=102)&(np.arange(bg.height)<bg.height-2))
    assert len(rows)>0,id
    # Longest connected reading face; no alpha outside the actual frame.
    runs=np.split(rows,np.flatnonzero(np.diff(rows)>1)+1);run=max(runs,key=len);top=int(run[0]);bottom=int(run[-1])+1
    # Geometry clipping is independent of material opacity: translucent paint
    # must not dim otherwise fully visible text or emotes in the reading face.
    clip=np.zeros_like(alpha);clip[top:bottom,128:1760]=np.where(alpha[top:bottom,128:1760]>=64,255,0).astype(np.uint8)
    badge=np.zeros_like(alpha);badge[top:bottom,128:240]=material[top:bottom,128:240]
    return {'alpha':alpha,'mask-material':material,'mask-accents':accents,'mask-label':badge,'clip-content':clip},[128,top,1760,bottom]

def word_layer(words,meta,mask,offset):
    h=meta['canvas_size'][1];im=Image.new('RGBA',(1920,h));y=meta['text_origin_y']+offset;im.paste(words,(0,y))
    im.putalpha(ImageChops.multiply(im.getchannel('A'),mask));return im

def compose(bg,base,words,meta,mask,offset):
    im=Image.new('RGBA',(1920,bg.height+28));im.alpha_composite(bg,(0,28));im.alpha_composite(base)
    im.alpha_composite(word_layer(words,meta,mask,offset),(0,28));return im

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--toxic-image',type=Path,required=True);args=parser.parse_args()
    PACK.mkdir(parents=True,exist_ok=True);REVIEW.mkdir(parents=True,exist_ok=True);cards=[];styles=[]
    for i,s in enumerate(c.STYLES):
        id=s['id'];dst=PACK/id;dst.mkdir(exist_ok=True);out=REVIEW/id;out.mkdir(exist_ok=True)
        sources={name:sha(BASE/id/name) for name in ('main.png','hype.png','layout.json')}
        if id=='toxic-graffiti':
            skin=toxic_normalize(args.toxic_image);skin.save(dst/'source-frame.png')
            (dst/'generated-source.png').write_bytes(args.toxic_image.read_bytes())
            template=old.prepare_layer(id,skin,40)[0].crop((0,28,1920,168))
        else:
            skin=Image.open(SRC/id/'chat-frame.png').convert('RGBA');skin.save(dst/'source-frame.png')
            template=Image.open(SRC/id/'chat-layer-40.png').convert('RGBA').crop((0,28,1920,168))
        base=Image.open(SRC/id/'base.png').convert('RGBA');base.save(out/'base.png')
        active=Image.open(SRC/id/'chat-breaking-40.png').convert('RGBA').crop((0,0,1920,128));active.save(out/'base-breaking.png')
        words=sample_words(id,c.ACCENTS[i]);words.save(dst/'sample-words.png')
        variants=[]
        for height in range(36,56):
            bg=height_variant(template,height);bg.save(dst/f'chat-{height}.png')
            channels,rect=masks(bg,id,height)
            for name,array in channels.items():Image.fromarray(array).save(dst/f'{name}-{height}.png')
            preview_clip=Image.new('RGBA',bg.size,'white');preview_clip.putalpha(Image.fromarray(channels['clip-content']));preview_clip.save(dst/f'clip-preview-{height}.png')
            y=round((rect[1]+rect[3]-words.height)/2)
            assert rect[3]-rect[1]>=words.height,(id,height,rect,words.height)
            variants.append({'height':height,'canvas_size':[1920,100+height],'body_rect':rect,'text_origin_y':y,'text_ink_height':words.height,'frame':f'chat-{height}.png','clip':f'clip-content-{height}.png','preview_clip':f'clip-preview-{height}.png','alpha':f'alpha-{height}.png','material':f'mask-material-{height}.png','accents':f'mask-accents-{height}.png','label_material':f'mask-label-{height}.png'})
            if height in (36,40,55):
                for offset in (-10,0,10):
                    picture=compose(bg,active,words,variants[-1],Image.fromarray(channels['clip-content']),offset)
                    picture.save(out/f'preview-h{height}-o{offset:+d}.png')
        layout={'schema':'nexus.signature.chat.graphics.v1','id':id,'name':s['name'],'reference_width':1920,'base_height':100,'height_range':[36,55],'default_height':40,'height_step':1,'offset_range':[-10,10],'offset_step':1,'default_offset':0,'chat_draw_origin':[0,0],'chat_draw_order':'chat artwork behind original base; content uses clip-content below base','height_growth':'down only; rows y<100 remain fixed','text_layer':'separate, editable; sample only','sample_text_px':23,'sample_badge_text_px':18,'sample_emote_px':20,'straight_alpha':True,'opaque_backing_plane':False,'original_source_hashes':sources,'hue_policy':'apply to accent mask only; preserve frame alpha','variants':variants}
        writej(dst/'layout.json',layout);styles.append(layout)
        assert sources=={name:sha(BASE/id/name) for name in sources}
        card=Image.new('RGB',(2048,284),'#181d27');d=ImageDraw.Draw(card);c.title(d,(64,22),f'{i+1:02d} · {s["name"]}',28)
        c.title(d,(64,62),'Chat 40 px · posición 0 · transparencia y recortes conservados · ticker original fijo',18,'#b3c2d5')
        picture=Image.open(out/'preview-h40-o+0.png');card.paste(old.presentation(picture),(64,94));card.save(out/'proposal.png');cards.append(card)
        # Nine extreme/nominal cases for this style, all at the same scale.
        matrix=Image.new('RGB',(2048,105+9*242),'#10151f');d=ImageDraw.Draw(matrix);c.title(d,(64,20),s['name']+' · ALTURAS Y DESPLAZAMIENTO',29)
        for row,(height,offset) in enumerate((h,o) for h in (36,40,55) for o in (-10,0,10)):
            y0=95+row*242;c.title(d,(64,y0),f'Altura {height} px · posición {offset:+d} px',20,'#b3c2d5');picture=Image.open(out/f'preview-h{height}-o{offset:+d}.png');matrix.paste(old.presentation(picture),(64,y0+32))
        matrix.save(out/'validation-matrix.png')
        print('RESOURCES',id,len(variants))
    for group,start in enumerate(range(0,11,4),1):
        part=cards[start:start+4];sheet=Image.new('RGB',(2048,120+284*len(part)),'#10151f');d=ImageDraw.Draw(sheet)
        c.title(d,(64,22),f'SIGNATURE · RECURSOS DE CHAT · {group}/3',30);c.title(d,(64,68),'Altura 36–55 px · posición −10 / +10 px · propuestas antes de integrar en OBS',20,'#b3c2d5')
        for n,im in enumerate(part):sheet.paste(im,(0,120+n*284))
        sheet.save(REVIEW/f'comparativa-{group}.png')
    writej(PACK/'catalog.json',{'schema':'nexus.signature.chat.graphics.catalog.v1','styles':[{'id':s['id'],'name':s['name'],'layout':s['id']+'/layout.json'} for s in styles],'status':'graphic_resources_prepared_pending_visual_approval_and_plugin_integration'})
    page=['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Signature · recursos de chat</title>',
      '<style>body{background:#10151f;color:#e8edf5;font:16px Arial;margin:24px}p{line-height:1.55}.stage{position:relative;width:100%;aspect-ratio:1920/183;background:repeating-conic-gradient(#2b3341 0% 25%,#3c4656 0% 50%) 0/24px 24px}.stage canvas{position:absolute;top:0;left:0;width:100%;height:auto}article{padding:18px 0;border-top:1px solid #49556a}button,a{color:inherit}button{background:#283447;padding:8px 14px;border:1px solid #678;border-radius:4px;margin:6px}.controls{position:sticky;top:0;background:#10151f;padding:12px;z-index:2}label{margin-right:24px}</style>',
      '<h1>Signature · paquete gráfico del chat</h1><p>Toxic Graffiti corregido. Diez diseños conservados. Ticker original intacto. Los controles siguientes son una maqueta gráfica local, no una función instalada en OBS.</p><div class="controls"><label>Altura <input id="height" type="range" min="36" max="55" value="40" oninput="update()"><output id="hv">40</output> px</label><label>Posición vertical <input id="offset" type="range" min="-10" max="10" value="0" oninput="update()"><output id="ov">0</output> px</label><button onclick="document.getElementById(\'offset\').value=0;update()">Centrar</button></div><p>En los extremos de posición puede recortarse el contenido; no se reduce la fuente ni se invade el ticker. El damero indica transparencia real.</p>']
    for i,s in enumerate(styles):page.append(f'<article><h2>{i+1:02d} · {s["name"]}</h2><div class="stage"><canvas data-id="{s["id"]}" width="1920" height="183"></canvas></div><p><a href="{s["id"]}/validation-matrix.png">Ver 36 / 40 / 55 px y −10 / 0 / +10</a> · <a href="{s["id"]}/proposal.png">Lámina individual</a></p></article>')
    page.append('''<script>
const cache=new Map();let serial=0;
function img(src){if(!cache.has(src))cache.set(src,new Promise((resolve,reject)=>{let i=new Image();i.onload=()=>resolve(i);i.onerror=reject;i.src=src}));return cache.get(src)}
const layouts='''+json.dumps({s['id']:s for s in styles},ensure_ascii=False)+''';
async function update(){let seq=++serial,h=+document.getElementById('height').value,o=+document.getElementById('offset').value;document.getElementById('hv').value=h;document.getElementById('ov').value=o;
await Promise.all([...document.querySelectorAll('canvas[data-id]')].map(async canvas=>{let id=canvas.dataset.id,v=layouts[id].variants.find(x=>x.height===h),root='resources/'+id+'/';let [bg,base,words,mask]=await Promise.all([img(root+v.frame),img(id+'/base-breaking.png'),img(root+'sample-words.png'),img(root+v.preview_clip)]);if(seq!==serial)return;let ctx=canvas.getContext('2d');ctx.clearRect(0,0,1920,183);ctx.drawImage(bg,0,28);ctx.drawImage(base,0,0);let off=document.createElement('canvas');off.width=1920;off.height=100+h;let a=off.getContext('2d');a.drawImage(words,0,v.text_origin_y+o);a.globalCompositeOperation='destination-in';a.drawImage(mask,0,0);ctx.drawImage(off,0,28)}));}update();
</script>''')
    (REVIEW/'index.html').write_text('\n'.join(page),encoding='utf-8')
    # Self-contained review; runtime resources remain separate from example text.
    import shutil
    shutil.copytree(PACK,REVIEW/'resources',dirs_exist_ok=True)
    writej(REVIEW/'resource-source-hashes.json',{s['id']:s['original_source_hashes'] for s in styles})

if __name__=='__main__':main()
