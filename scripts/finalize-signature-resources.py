"""Assemble text-free layered Signature assets and integration geometry.

This builds graphic resources, not an OBS plugin or installer. Reference
ornament stays raster-native; alpha and hidden surfaces are reconstructed.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import zipfile
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('graphics',ROOT/'scripts/signature-graphics.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
WORK=ROOT/'creative/signature-assets-v1'
OUT=ROOT/'integrations/signature/resources'
PREVIEW=ROOT/'creative/signature-finished'
SAFE={
 'royal-velvet':([71,34,217,60],[84,73,190,91]),
 'las-vegas':([99,28,226,48],[111,63,193,78]),
 'toxic-graffiti':([64,22,207,47],[96,65,171,81]),
 'holographic-origami':([119,14,230,35],[121,49,213,64]),
 'retro-laser':([147,25,240,44],[153,54,248,68]),
 'pop-art-riot':([70,31,241,65],[166,84,225,101]),
 'kinetic-watchmaker':([124,31,248,48],[153,60,225,74]),
 'porcelain-wave':([159,30,270,48],[172,65,244,81]),
 'woven-signal':([163,31,260,52],[167,68,247,83]),
 'paper-theatre':([156,27,269,48],[171,64,260,80]),
 'lacquer-ink':([144,15,279,37],[166,52,234,68])}
LIGHT_NEWS={'royal-velvet','las-vegas','toxic-graffiti','holographic-origami','pop-art-riot','porcelain-wave','paper-theatre'}
INK={
 'royal-velvet':['#fff2d6','#fff2d6','#fff6df','#35200f'],
 'las-vegas':['#fff7d9','#fff7d9','#fff7e8','#24170e'],
 'toxic-graffiti':['#101010','#ffffff','#ffffff','#111111'],
 'holographic-origami':['#ffffff','#15152f','#ffffff','#171728'],
 'retro-laser':['#ffffff','#ffffff','#ffffff','#ffffff'],
 'pop-art-riot':['#111111','#ffffff','#111111','#111111'],
 'kinetic-watchmaker':['#171717','#ffffff','#ffffff','#ffffff'],
 'porcelain-wave':['#123568','#ffffff','#123568','#123568'],
 'woven-signal':['#ffffff','#ffffff','#ffffff','#ffffff'],
 'paper-theatre':['#183b3c','#ffffff','#ffffff','#183b3c'],
 'lacquer-ink':['#fff8e4','#ffffff','#ffffff','#ffffff']}

# Inner vertical faces, measured in the unchanged source crop. These are
# independent of horizontal safe insets and contain no font-specific offset.
HEADER_BANDS={
 'royal-velvet':(27,62),'las-vegas':(21,58),'toxic-graffiti':(8,55),
 'holographic-origami':(5,45),'retro-laser':(16,49),'pop-art-riot':(16,70),
 'kinetic-watchmaker':(17,53),'porcelain-wave':(15,60),'woven-signal':(20,61),
 'paper-theatre':(20,56),'lacquer-ink':(9,45)}
SUBTITLE_BANDS={'royal-velvet':(62,97),'las-vegas':(59,81),'retro-laser':(49,73)}
TEXT_METRICS=[]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def savej(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def binary_image(value):return Image.fromarray(value.astype(np.uint8)*255)
def union(masks,size):
    out=Image.new('L',size)
    for m in masks:out=ImageChops.lighter(out,m)
    return out

def matte(image,forced):
    """Recover a soft silhouette from the flattened dark reference matte.

    Dark enclosed panel interiors are protected. The exterior color field is
    estimated from border samples; RGB is un-matted for straight-alpha PNGs.
    This does not claim recovery of the unavailable original alpha channel.
    """
    p=np.asarray(image).astype(float);rgb=p[:,:,:3];h,w=rgb.shape[:2]
    candidate=(rgb.max(2)<100)&(np.asarray(forced)<64)
    exterior=np.zeros((h,w),bool)
    for points,edge in g.region_groups(candidate):
        if edge:
            yy,xx=zip(*points);exterior[yy,xx]=True
    # Estimate the exterior matte per row; the top/bottom colors can differ.
    edges=np.concatenate([rgb[:3].reshape(-1,3),rgb[-3:].reshape(-1,3)],axis=0)
    dark=edges[edges.max(1)<40]
    background=np.median(dark,axis=0) if len(dark) else np.array([18,19,21])
    bg=np.broadcast_to(background,rgb.shape).copy()
    for y in range(h):
        values=rgb[y,exterior[y]]
        values=values[values.max(1)<40]
        if len(values)>20:bg[y]=np.median(values,axis=0)
    delta=rgb-bg
    positive=np.maximum(delta-3,0)/np.maximum(255-bg,1)
    amin=positive.max(2)
    core=binary_image(~exterior).filter(ImageFilter.GaussianBlur(.55))
    alpha=np.maximum(amin,np.asarray(core).astype(float)/255)
    alpha=np.maximum(alpha,np.asarray(forced).astype(float)/255)
    alpha=np.clip(alpha,0,1)
    fg=np.clip((rgb-bg*(1-alpha[:,:,None]))/np.maximum(alpha[:,:,None],1/255),0,255)
    q=np.zeros(p.shape,np.uint8);q[:,:,:3]=np.rint(fg).astype(np.uint8);q[:,:,3]=np.rint(alpha*255).astype(np.uint8)
    q[q[:,:,3]==0,:3]=0
    result=Image.fromarray(q,'RGBA')
    return result,{'method':'border-connected matte extraction; estimated straight alpha',
      'original_alpha_available':False,'transparent_pixels':int((q[:,:,3]==0).sum()),
      'soft_alpha_pixels':int(((q[:,:,3]>0)&(q[:,:,3]<255)).sum()),
      'opaque_pixels':int((q[:,:,3]==255).sum())}

def layout_transform(style,source_size,status):
    w,h=source_size;scale=100/h;sw=round(w*scale)
    left,right=status['horizontal_guides'];id=style['id']
    badge_end={'royal-velvet':480,'las-vegas':500,'toxic-graffiti':495,'holographic-origami':500,'retro-laser':510}.get(id,left)
    guard=48 if id in {'las-vegas','retro-laser'} else 8
    c1=max(round(max(left,badge_end)*scale)+guard,round(sw*.36))
    c2=min(round(right*scale)-8,round(sw*.70))
    quiet={'royal-velvet':510,'las-vegas':540,'toxic-graffiti':540,'holographic-origami':540,'retro-laser':560}
    if id in quiet:c1=round(quiet[id]*scale)
    missing=1920-sw;adds=[missing//2,missing-missing//2]
    def xmap(x):
        xx=round(x*scale)
        return xx+(adds[0] if xx>=c1 else 0)+(adds[1] if xx>=c2 else 0)
    def rect(box):return [xmap(box[0]),round(box[1]*scale),xmap(box[2]),round(box[3]*scale)]
    return scale,xmap,rect,{'uniform_scale':scale,'scaled_source_size':[sw,100],
      'source_cuts_scaled':[c1,c2],'inserted_widths':adds,'horizontal_stretch':False}

def largest_rect(mask,left=0,right=None,min_height=0):
    """Largest solid axis-aligned rectangle inside a shape mask."""
    a=np.asarray(mask)>230;h,w=a.shape;right=w if right is None else right
    a[:,:left]=False;a[:,right:]=False
    heights=np.zeros(w,dtype=int);best=(0,[left,0,left,0])
    for y in range(h):
        heights=np.where(a[y],heights+1,0);stack=[]
        for x in range(w+1):
            hh=int(heights[x]) if x<w else 0;start=x
            while stack and stack[-1][1]>hh:
                xx,prev=stack.pop();area=prev*(x-xx)
                score=(x-xx)*10000+area if min_height and prev>=min_height else area if not min_height else 0
                if score>best[0]:best=(score,[xx,y-prev+1,x,y+1])
                start=xx
            if not stack or stack[-1][1]<hh:stack.append((start,hh))
    assert best[0]>0,'Empty text-safe surface'
    return best[1]

def rectmask(size,rect):
    out=Image.new('L',size);a,b,c,d=rect
    ImageDraw.Draw(out).rectangle((a,b,c-1,d-1),fill=255);return out

def face_y(mask,left,right,limit=None):
    """Median inner top/bottom over the center of the physical face.

    A largest rectangle is a clipping aid, not the vertical text anchor:
    folds and sloped borders can move that rectangle far off the midline.
    """
    a=np.asarray(mask)>128;h,w=a.shape
    left=max(0,int(left));right=min(w,int(right));span=max(1,right-left)
    samples=[]
    for x in range(left+span//5,right-span//5):
        yy=np.flatnonzero(a[:,x])
        if limit is not None:yy=yy[(yy>=limit[0])&(yy<limit[1])]
        if len(yy)>3:samples.append((yy[0],yy[-1]+1))
    assert samples,('No physical face for vertical anchor',left,right,limit)
    top,bottom=np.median(samples,axis=0)
    return float(top),float(bottom)

def recenter_y(box,bounds,center=None):
    top,bottom=bounds;cy=(top+bottom)/2 if center is None else center
    height=min(box[3]-box[1],math.floor(2*min(cy-top,bottom-cy)))
    height=max(4,height);y=round(cy-height/2)
    return [box[0],y,box[2],y+height]

def face_centroid(mask):
    coverage=np.asarray(mask).astype(float)/255
    yy,xx=np.mgrid[:coverage.shape[0],:coverage.shape[1]]
    total=coverage.sum();assert total>0
    return [float(((xx+.5)*coverage).sum()/total),float(((yy+.5)*coverage).sum()/total)]

def place_center(box,cx=None,cy=None):
    width=box[2]-box[0];height=box[3]-box[1]
    x=box[0] if cx is None else round(cx-width/2)
    y=box[1] if cy is None else round(cy-height/2)
    return [x,y,x+width,y+height]

def face_height(box,bounds):
    top,bottom=bounds
    y=math.ceil(top+1);end=math.floor(bottom-1)
    return [box[0],y,box[2],max(y+4,end)]

def move_music_plate(image,planes,dx,dy,style_id):
    """Reassemble the existing plate as a masked layer; no warped outline.

    The covered lane is reconstructed from quiet material on the same row.
    This is an explicitly requested geometry correction, not a new design.
    """
    original=image.copy();mask=planes['music'];box=mask.getbbox()
    stencil=mask.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(.7))
    gate=Image.new('L',image.size);draw=ImageDraw.Draw(gate)
    top,bottom=(23,56) if style_id=='holographic-origami' else (17,49)
    draw.rectangle((box[0]-16,top,box[2]+16,bottom-1),fill=255)
    stencil=ImageChops.multiply(stencil,gate)
    pixels=np.asarray(original).copy();sample=min(image.width-1,box[2]+25)
    pixels[:]=np.asarray(original)[:,sample:sample+1]
    quiet=Image.fromarray(pixels)
    clean=Image.composite(quiet,original,stencil)
    if style_id=='retro-laser':
        # The old badge's thin upper stroke sits outside its filled-face mask.
        # Restore the complete old top edge before pasting the moved badge.
        edge=Image.new('L',image.size)
        ImageDraw.Draw(edge).rectangle((box[0]-16,17,box[2]+18,24),fill=255)
        clean=Image.composite(quiet,clean,edge)
    shifted=Image.new('RGBA',image.size);shifted.paste(original,(dx,dy))
    moved_mask=Image.new('L',image.size);moved_mask.paste(stencil,(dx,dy))
    clean=Image.composite(shifted,clean,moved_mask)
    moved=Image.new('L',image.size);moved.paste(mask,(dx,dy))
    planes['upper']=ImageChops.subtract(ImageChops.lighter(planes['upper'],mask.filter(ImageFilter.MaxFilter(5))),moved.filter(ImageFilter.MaxFilter(5)))
    planes['music']=moved
    return clean

def text(canvas,box,value,fill,size=20,bold=True,center=False,rotation=0):
    a,b,c,d=box
    if not value or c<=a or d<=b:return
    fontfile='arialbd.ttf' if bold else 'arial.ttf'
    for px in range(size,3,-1):
        font=ImageFont.truetype('C:/Windows/Fonts/'+fontfile,px)
        bbox=font.getbbox(value)
        glyph=Image.new('L',(bbox[2]-bbox[0]+8,bbox[3]-bbox[1]+8))
        ImageDraw.Draw(glyph).text((4-bbox[0],4-bbox[1]),value,font=font,fill=255)
        ink=glyph.getbbox()
        if not ink:return
        glyph=glyph.crop(ink)
        if rotation:
            glyph=glyph.rotate(rotation,resample=Image.Resampling.BICUBIC,expand=True)
            glyph=glyph.crop(glyph.getbbox())
        tw,th=glyph.size
        if tw<=c-a-4 and th<=d-b-2:break
    x=round(a+(c-a-tw)/2) if center else a+2
    y=round(b+(d-b-th)/2)
    stamp=Image.new('RGBA',glyph.size,fill);stamp.putalpha(glyph)
    canvas.alpha_composite(stamp,(x,y))
    TEXT_METRICS.append({'text':value,'space':list(box),'ink_bounds':[x,y,x+tw,y+th],
      'vertical_error_px':(y+th/2)-(b+d)/2,'horizontal_alignment':'center' if center else 'left',
      'rotation_degrees_ccw':rotation})

def accents(image,planes):
    p=np.asarray(image);rgb=p[:,:,:3].astype(float)
    colorful=((rgb.max(2)-rgb.min(2))>22)&(rgb.max(2)>45)
    out=binary_image(colorful)
    protect=union(planes.values(),image.size).filter(ImageFilter.MaxFilter(3))
    return ImageChops.multiply(ImageChops.subtract(out,protect),image.getchannel('A'))

def highlights(image,allowed):
    rgb=np.asarray(image)[:,:,:3].astype(float);lum=rgb@np.array([.2126,.7152,.0722])
    value=np.clip((lum-75)/140,0,1)*np.asarray(allowed)
    return Image.fromarray(value.astype(np.uint8))

def crop_layer(image,mask,path):
    box=mask.getbbox();assert box,'Empty animation layer'
    piece=image.crop(box);piece.putalpha(ImageChops.multiply(piece.getchannel('A'),mask.crop(box)))
    piece.save(path)
    return {'file':path.name,'origin':[box[0],box[1]],'size':list(piece.size)}

def gear_layers(style,folder,native,source,status):
    """Separate brass wheels, stationary steel and reconstructed recesses.

    Missing material underneath wheels comes from the explicit cleanup
    candidate. Hidden wheel sectors use rotational repetition of the visible
    original wheel, confined behind the original steel occlusion layer.
    """
    reference=Image.open(source/'source-clean.png').convert('RGBA')
    raw=ROOT/'creative/signature-preparation/kinetic-watchmaker/stationary-material-candidate.png'
    material,_=g.build.candidate_strip(Image.open(raw).convert('RGBA'))
    material=material.resize(reference.size,Image.Resampling.LANCZOS)
    p=np.asarray(reference);r,gg,b=np.moveaxis(p[:,:,:3].astype(float),-1,0)
    gold=(r>gg*1.08)&(gg>b*1.2)&(r>70)
    # Measured actual wheel centers in the original reference.
    wheels=[(55,41,20),(75,55,14),(91,81,10),(1093,26,13),(1095,57,16),(1094,78,10)]
    opening=Image.new('L',reference.size);steel=Image.new('L',reference.size)
    od=ImageDraw.Draw(opening)
    for cx,cy,radius in wheels:od.ellipse((cx-radius-2,cy-radius-2,cx+radius+2,cy+radius+2),fill=255)
    # Grey steel struts remain a foreground layer and never rotate.
    grey=(np.max(p[:,:,:3],2)-np.min(p[:,:,:3],2)<45)&(p[:,:,:3].mean(2)>65)
    steel=ImageChops.multiply(binary_image(grey),opening).filter(ImageFilter.MaxFilter(3))
    recess=ImageChops.subtract(opening,steel)
    stationary=Image.composite(material,reference,recess)
    fitted=g.build.fit_native(stationary,status['split_source'],*status['horizontal_guides'],style_id=style['id'])
    fitted.putalpha(native.getchannel('A'));fitted.save(folder/'animation-stationary.png')
    steel_native=g.build.fit_native(steel.convert('RGBA'),status['split_source'],*status['horizontal_guides'],style_id=style['id'],mask_mode=True).getchannel('R')
    steel_native=ImageChops.multiply(steel_native,native.getchannel('A'))
    foreground=crop_layer(native,steel_native,folder/'animation-steel-foreground.png')
    scale,xmap,_,_=layout_transform(style,reference.size,status)
    layers=[]
    for i,(cx,cy,radius) in enumerate(wheels):
        n=radius*2+5;center=n//2
        patch=reference.crop((cx-center,cy-center,cx-center+n,cy-center+n))
        yy,xx=np.mgrid[:n,:n];circle=(xx-center)**2+(yy-center)**2<=radius**2
        good=gold[cy-center:cy-center+n,cx-center:cx-center+n]&circle
        layer=np.asarray(patch).copy();layer[:,:,3]=good.astype(np.uint8)*255
        # Complete only the steel-occluded sectors. Repeating an entire wheel
        # would add spokes and change the visible original geometry.
        occluded=np.asarray(steel.crop((cx-center,cy-center,cx-center+n,cy-center+n)))>0
        original=layer.copy()
        for py,px in zip(*np.where(occluded&circle)):
            for sy,sx in ((py,n-1-px),(n-1-py,px),(n-1-py,n-1-px)):
                if not occluded[sy,sx]:
                    layer[py,px]=original[sy,sx];break
        assembled=Image.fromarray(layer)
        size=max(5,round(n*scale));assembled=assembled.resize((size,size),Image.Resampling.LANCZOS)
        name=f'animation-gear-{i+1}.png';assembled.save(folder/name)
        layers.append({'file':name,'origin':[xmap(cx)-size//2,round(cy*scale)-size//2],
          'pivot':[size/2,size/2],'degrees_per_second':(1 if i%2==0 else -1)*(3+i*.3),
          'reconstructed_occluded_sectors':True})
    return {'kind':'slow_gear_rotation','stationary':'animation-stationary.png','foreground':foreground,
      'layers':layers,'disabled_draw':'main.png','enabled_phase_zero':'layered_reconstructed_gears',
      'note':'Only brass wheels rotate; original steel is an independent foreground occluder.'}

def animation(image,planes,folder,style,source,status):
    id=style['id'];accent=Image.open(folder/'mask-accents.png').convert('L')
    light=highlights(image,accent)
    kind=style['animation'];meta={'kind':kind,'enabled_default':True,'speed_default':1,'intensity_default':.15,
      'disabled_draw':'main.png','affects_text':False,'moves_layout':False}
    if kind=='slow_gear_rotation':
        meta.update(gear_layers(style,folder,image,source,status));return meta
    if kind=='halftone_soft_pulse':
        dots=Image.open(source/'mask-halftone-review.png').convert('L')
        dots=ImageChops.multiply(dots,image.getchannel('A'));dots.save(folder/'animation-mask.png')
        meta.update({'mask':'animation-mask.png','operation':'mix_white','maximum_mix':.07,'period_seconds':2.56})
    elif kind=='bulb_chase':
        rgb=np.asarray(image)[:,:,:3].astype(float)
        bright=(rgb[:,:,0]>200)&(rgb[:,:,1]>120)&(rgb.mean(2)>135)&(np.asarray(accent)>0)
        cores=np.zeros(bright.shape,np.uint8);centers=[]
        for pts,edge in g.region_groups(bright):
            ys,xs=zip(*pts);w=max(xs)-min(xs)+1;h=max(ys)-min(ys)+1
            if not edge and 1<=len(pts)<=90 and w<16 and h<16:
                centers.append([round(float(np.mean(xs)),2),round(float(np.mean(ys)),2)])
                for y,x in pts:cores[y,x]=255
        # Warm white bulbs can be outside the hue mask; use the perimeter.
        if not centers:
            bright=(rgb[:,:,0]>220)&(rgb[:,:,1]>170)&(rgb[:,:,2]>65)
            bright&=np.asarray(union(planes.values(),image.size))==0
            for pts,edge in g.region_groups(bright):
                if 2<=len(pts)<=80:
                    ys,xs=zip(*pts);centers.append([float(np.mean(xs)),float(np.mean(ys))])
                    for y,x in pts:cores[y,x]=255
        mask=Image.fromarray(cores).filter(ImageFilter.GaussianBlur(1))
        mask=ImageChops.multiply(mask,image.getchannel('A'));mask.save(folder/'animation-mask.png')
        meta.update({'mask':'animation-mask.png','operation':'perimeter_chase_light','bulb_centers':sorted(centers),
          'period_seconds':3.2,'maximum_mix':.22})
    else:
        # Material-specific masks include neutral glazes or silver highlights
        # where appropriate, independently of ornament hue recoloring.
        allowed=accent
        if id in {'porcelain-wave','paper-theatre','lacquer-ink','holographic-origami'}:
            allowed=ImageChops.subtract(image.getchannel('A'),union([planes[k] for k in ('upper','news') if k in planes],image.size))
        if id=='paper-theatre':
            rgb=np.asarray(image)[:,:,:3].astype(float);lum=rgb.mean(2)
            shadow=np.clip((130-lum)/130,0,1)*np.asarray(allowed)
            light=Image.fromarray(shadow.astype(np.uint8))
            operation='shadow_opacity_pulse'
        else:light=highlights(image,allowed);operation='traveling_material_sheen'
        light.save(folder/'animation-mask.png')
        meta.update({'mask':'animation-mask.png','operation':operation,'period_seconds':6.4,'maximum_mix':.10,
          'band_width_fraction':.16})
    return meta

def animate(image,folder,meta,t):
    if meta['kind']=='slow_gear_rotation':
        out=Image.open(folder/meta['stationary']).convert('RGBA')
        for layer in meta['layers']:
            part=Image.open(folder/layer['file']).convert('RGBA')
            part=part.rotate(t*layer['degrees_per_second'],resample=Image.Resampling.BICUBIC)
            out.alpha_composite(part,tuple(layer['origin']))
        fg=meta['foreground'];out.alpha_composite(Image.open(folder/fg['file']).convert('RGBA'),tuple(fg['origin']))
        return out
    p=np.asarray(image).copy();rgb=p[:,:,:3].astype(float)
    mask=np.asarray(Image.open(folder/meta['mask'])).astype(float)/255
    phase=t/meta['period_seconds']
    if meta['operation'] in {'mix_white','shadow_opacity_pulse'}:
        strength=(1-math.cos(phase*math.tau))/2*meta['maximum_mix']
    elif meta['operation']=='perimeter_chase_light':
        x=np.arange(image.width)[None,:]/image.width
        strength=(.5+.5*np.cos((x-phase)*math.tau*3))**8*meta['maximum_mix']
    else:
        x=np.arange(image.width)[None,:]/image.width
        distance=((x-phase+.5)%1)-.5
        strength=np.exp(-(distance/.08)**2)*meta['maximum_mix']
    target=0 if meta['operation']=='shadow_opacity_pulse' else 255
    blend=np.asarray(strength)*mask
    p[:,:,:3]=np.rint(rgb*(1-blend[:,:,None])+target*blend[:,:,None]).astype(np.uint8)
    return Image.fromarray(p,'RGBA')

def solid_preview(image,bg):
    canvas=Image.new('RGBA',image.size,bg);canvas.alpha_composite(image);return canvas.convert('RGB')

def build_style(style):
    id=style['id'];source=WORK/id;folder=OUT/id;folder.mkdir(parents=True,exist_ok=True)
    native=Image.open(source/'main-opaque.png').convert('RGBA')
    planes={path.name[5:-11]:Image.open(path).convert('L') for path in source.glob('mask-*-review.png')
      if path.name not in {'mask-accents-review.png','mask-halftone-review.png'}}
    badge_moves={'holographic-origami':(-80,0),'retro-laser':(-64,0)}
    if id in badge_moves:native=move_music_plate(native,planes,*badge_moves[id],id)
    keep=union(planes.values(),native.size)
    if id=='lacquer-ink':
        # The flattened black lacquer backing is open between brush strokes.
        # It is a real dark face behind the subtitle, not exterior matte.
        # Protect that enclosure without extending any recolor mask over ink.
        backing=Image.new('L',native.size)
        scale=100/Image.open(source/'source-clean.png').height
        points=[(116,6),(300,6),(309,80),(140,80),(108,71),(108,22)]
        ImageDraw.Draw(backing).polygon([(round(x*scale),round(y*scale)) for x,y in points],fill=255)
        keep=ImageChops.lighter(keep,backing)
    elif id=='woven-signal':
        # Denim remains behind the crossed straps. Its dark stitched edge
        # has small gaps, so an exterior flood alone can enter the backing.
        backing=Image.new('L',native.size)
        ImageDraw.Draw(backing).rounded_rectangle((7,21,1912,87),radius=11,fill=255)
        keep=ImageChops.lighter(keep,backing)
    main,alpha_report=matte(native,keep);main.save(folder/'main.png')
    for role,plane in planes.items():
        if id=='toxic-graffiti' and role=='subtitle':
            # The former flood mask included dark spill to the left of the
            # torn sticker. Use its measured inner quadrilateral instead.
            plane=Image.new('L',main.size)
            ImageDraw.Draw(plane).polygon([(97,58),(175,52),(175,73),(96,79)],fill=255)
        plane=ImageChops.multiply(plane,main.getchannel('A'));plane.save(folder/f'mask-{role}.png');planes[role]=plane
    accent=accents(main,planes);accent.save(folder/'mask-accents.png')
    clean=Image.open(source/'source-clean.png')
    status=json.loads((ROOT/'creative/signature-preparation'/id/'restoration-review-status.json').read_text())
    scale,xmap,rect,transform=layout_transform(style,clean.size,status)
    header,subtitle=map(rect,SAFE[id]);text_regions={'header':header,'subtitle':subtitle}
    # Readable spans are measured within eroded real shape masks, not a
    # rectangular overlay pretending every design has rectangular plates.
    for role in ('upper','news'):
        safe=planes[role].filter(ImageFilter.MinFilter(5))
        left=planes['music'].getbbox()[2]+12 if 'music' in planes and role=='upper' else xmap(335)
        available=safe.getbbox();min_height=min(17,available[3]-available[1])
        text_regions[role]=largest_rect(safe,left,1860,min_height=min_height)
        clip=ImageChops.multiply(safe,rectmask(main.size,text_regions[role]));clip.save(folder/f'clip-{role}.png')
    if 'music' in planes:text_regions['music_label']=largest_rect(planes['music'].filter(ImageFilter.MinFilter(3)))
    # Keep every existing X bound and horizontal alignment. Only replace Y
    # anchors, using actual face midlines rather than the largest safe box.
    upper_y=face_y(planes['upper'],max(600,text_regions['upper'][0]),1700)
    news_y=face_y(planes['news'],600,1700)
    visible_lanes={'holographic-origami':(22,54),'retro-laser':(18,48),'porcelain-wave':(20,48)}
    if id in visible_lanes:upper_y=visible_lanes[id]
    if id=='woven-signal':news_y=(53,80)
    if id=='toxic-graffiti':
        # The irregular paint edge lets dark exterior pixels connect to the
        # upper plane mask. Anchor to the final continuous dark lane instead.
        rgb=np.asarray(native)[:,:,:3];limits=[]
        for column in range(600,1700):
            dark=rgb[:48,column].max(1)<85;start=None;runs=[]
            for row,active in enumerate(dark):
                if active and start is None:start=row
                if start is not None and (not active or row==47):
                    end=row if not active else row+1
                    if end-start>=8:runs.append((start,end))
                    start=None
            if runs:limits.append(runs[-1])
        upper_y=tuple(float(v) for v in np.median(limits,axis=0))
    if id=='paper-theatre':
        # Light-background segmentation also included pale edges of the
        # turquoise paper layers. Measure only the actual cream news face.
        rgb=np.asarray(native)[:,:,:3].astype(float);r,gg,b=np.moveaxis(rgb,-1,0)
        cream=(r>140)&(gg>125)&(b>100)&(r>=gg)&(gg>=b)
        cream_face=ImageChops.multiply(planes['news'],binary_image(cream))
        news_y=face_y(cream_face,600,1700)
    if upper_y[1]>news_y[0]:
        split=(upper_y[1]+news_y[0])/2
        upper_y=(upper_y[0],split);news_y=(split,news_y[1])
    upper_center=sum(upper_y)/2
    if 'music' in planes:
        music_box=text_regions['music_label']
        music_y=face_y(planes['music'],music_box[0],music_box[2])
        if id=='holographic-origami':music_y=(25,51)
        elif id=='retro-laser':music_y=(21,45)
        if id not in {'toxic-graffiti','holographic-origami','retro-laser'}:upper_center=sum(music_y)/2
        text_regions['music_label']=face_height(music_box,music_y)
        if id=='toxic-graffiti':text_regions['music_label']=place_center(text_regions['music_label'],cy=upper_center)
    text_regions['upper']=face_height(text_regions['upper'],upper_y)
    text_regions['news']=face_height(text_regions['news'],news_y)
    header_band=tuple(round(y*scale) for y in HEADER_BANDS[id])
    header_y=face_y(planes['header'],header[0],header[2],header_band)
    text_regions['header']=header=face_height(header,header_y)
    if 'subtitle' in planes:
        subtitle_y=face_y(planes['subtitle'],subtitle[0],subtitle[2])
    else:subtitle_y=tuple(y*scale for y in SUBTITLE_BANDS[id])
    text_regions['subtitle']=subtitle=face_height(subtitle,subtitle_y)
    if id in badge_moves:
        text_regions['upper'][0]=planes['music'].getbbox()[2]+16
    plate_centers={}
    if id in {'pop-art-riot','toxic-graffiti'}:
        for role in ('header','subtitle'):
            plate_centers[role]=face_centroid(planes[role])
            text_regions[role]=place_center(text_regions[role],*plate_centers[role])
        if id=='toxic-graffiti':
            box=text_regions['subtitle'];cx,cy=plate_centers['subtitle']
            text_regions['subtitle']=place_center([box[0],box[1],box[2],box[1]+18],cx,cy)
        header=text_regions['header'];subtitle=text_regions['subtitle']
    elif id in {'paper-theatre','las-vegas','holographic-origami','retro-laser','porcelain-wave'}:
        # Explicit horizontal correction: both labels belong to the same
        # cream/coral assembly, not to the previous manual safe X inset.
        for role in ('header','subtitle'):
            plate_centers[role]=face_centroid(planes[role] if role in planes else planes['header'])
            text_regions[role]=place_center(text_regions[role],cx=plate_centers[role][0])
        header=text_regions['header'];subtitle=text_regions['subtitle']
    for role in ('upper','news'):
        ImageChops.multiply(planes[role],rectmask(main.size,text_regions[role])).save(folder/f'clip-{role}.png')
    for role in ('header','subtitle'):rectmask(main.size,text_regions[role]).save(folder/f'clip-{role}.png')
    # Hype keeps its own 65% width and its own material/color masks.
    h=Image.open(source/'hype-opaque.png').convert('RGBA')
    hm=Image.open(source/'hype-source-ink-mask.png').convert('L')
    hm=g.build.fit_native(hm.convert('RGBA'),hm.height//2,90,hm.width-90,upper=14,lower=14,width=1248,style_id='hype-'+id,mask_mode=True).getchannel('R')
    # Restoration bounds cover lettering; the editable plane also includes
    # its surrounding material up to the actual inner bevel.
    kind='wine' if id=='royal-velvet' else 'light_bg' if id in {'pop-art-riot','porcelain-wave','paper-theatre'} else 'navy_bg' if id=='woven-signal' else 'dark_bg'
    material=binary_image(g.bg_pred(np.asarray(h),kind))
    hm=ImageChops.lighter(hm,ImageChops.multiply(hm.filter(ImageFilter.MaxFilter(5)),material))
    hype,hypereport=matte(h,hm);hype.save(folder/'hype.png')
    hm=ImageChops.multiply(hm,hype.getchannel('A'));hm.save(folder/'mask-hype-background.png')
    ha=accents(hype,{'background':hm});ha.save(folder/'mask-hype-accents.png')
    hype_safe=largest_rect(hm,50 if id=='toxic-graffiti' else 35,1213,min_height=10)
    hype_safe=recenter_y(hype_safe,face_y(hm,200,1100))
    badge=ImageChops.multiply(hm,rectmask(hype.size,[0,0,round(1248*.265),28]))
    badge.save(folder/'mask-hype-badge.png');ImageChops.subtract(hm,badge).save(folder/'mask-hype-body.png')
    edges=[hype_safe[0],round(1248*.265),round(1248*.605),round(1248*.765),round(1248*.875),hype_safe[2]]
    hype_fields={role:[edges[i]+3,hype_safe[1],edges[i+1]-3,hype_safe[3]] for i,role in enumerate(('badge','message','level','percent','remaining'))}
    rectmask(hype.size,hype_safe).save(folder/'clip-hype.png')
    highlights(hype,ha).save(folder/'animation-hype-mask.png')
    # Hype attaches to the actual top edge of the upper plate. Its foreground
    # covers only the overlap with ornament, and base coordinates never move.
    rows=np.asarray(planes['upper'])[:,int(main.width*.45):int(main.width*.6)].max(1)
    attach_y=int(np.flatnonzero(rows>100)[0])
    anim=animation(main,planes,folder,style,source,status)
    savej(folder/'animation.json',anim)
    for n in (0,90,180,270,360):
        g.hue_shift(main,accent,n).save(PREVIEW/f'{id}-hue-{n}.png')
        g.hue_shift(hype,ha,n).save(PREVIEW/f'{id}-hype-hue-{n}.png')
    assert main.tobytes()==g.hue_shift(main,accent,0).tobytes()==g.hue_shift(main,accent,360).tobytes()
    shifted=np.asarray(g.hue_shift(main,accent,90));outside=np.asarray(accent)==0
    assert np.array_equal(shifted[outside],np.asarray(main)[outside])
    colors=INK[id];fields={k:v for k,v in zip(('header','subtitle','upper','news'),colors)}
    palette={}
    for role,m in planes.items():
        pix=np.asarray(main)[:,:,:3][np.asarray(m)>230]
        palette[role]='#'+''.join(f'{int(v):02x}' for v in np.median(pix,axis=0)) if len(pix) else '#000000'
    meta={'schema':'nexus.signature.graphic-resource.v1','id':id,'name':style['name'],
      'planned_style_id':style['planned_style_id'],'resource_status':'assembled_for_integration',
      'native_render_validated':False,'base_size':[1920,100],'hype_size':[1248,28],
      'alpha':'straight','color_space':'sRGB','reference_transform':transform,
      'text_safe_rects':text_regions,'default_text_colors':fields,'default_background_colors':palette,
      'music_plate_translation':list(badge_moves.get(id,(0,0))),
      'text_rotation_degrees_ccw':{'header':7.0,'subtitle':7.0} if id=='pop-art-riot' else {'header':0,'subtitle':4.0} if id=='toxic-graffiti' else {},
      'plate_centroid_anchors':plate_centers,
      'vertical_alignment':{'method':'visible_ink_bounds_centered_on_physical_face',
        'upper_shared_center_y':upper_center,'news_center_y':sum(news_y)/2,
        'horizontal_alignment_changed':bool(plate_centers),
        'horizontal_change_scope':['header','subtitle'] if plate_centers else []},
      'text_baked_into_artwork':False,'hue':{'degrees':[0,360],'neutral_values':[0,360],
        'main_mask':'mask-accents.png','hype_mask':'mask-hype-accents.png','preserve_luminance':True},
      'hype':{'width_policy':'existing_hype_width_setting; 0 = 0.65 * source_width',
        'safe_rect':hype_safe,'field_rects':hype_fields,'attach_y':attach_y,'base_anchor':'unchanged',
        'relative_top':attach_y-28,'draw_order':['main','native_main_text','hype','native_hype_text'],
        'overlap_policy':'hype_front_masks_only_overlap; no vertical gap'},
      'alpha_reconstruction':{'main':alpha_report,'hype':hypereport},
      'reference_source_sha256':sha(ROOT/'creative/signature-preparation'/id/'reference.png'),
      'restoration_note':'Original ornament retained outside restoration faces. Hidden text surfaces, exterior alpha and hidden gear sectors are reconstructed from flattened reference sheets.'}
    savej(folder/'layout.json',meta)
    # Representative native text: examples only, never included in the skins.
    TEXT_METRICS.clear()
    sample=main.copy()
    rotations=meta['text_rotation_degrees_ccw']
    text(sample,header,'YOUR CHANNEL',colors[0],22,center=True,rotation=rotations.get('header',0))
    text(sample,subtitle,'ON AIR',colors[1],16,center=True,rotation=rotations.get('subtitle',0))
    a,b,c,d=text_regions['upper']
    if 'music_label' in text_regions:text(sample,text_regions['music_label'],'NOW PLAYING',colors[2],16,center=True)
    else:text(sample,[a,b,min(a+145,c),d],'NOW PLAYING',colors[2],18);a+=155
    text(sample,[a,b,c-400,d],'Artist — Track title',colors[2],19)
    text(sample,[c-390,b,c-130,d],'23°C  MADRID',colors[2],18,center=True)
    text(sample,[c-120,b,c,d],'18:24:36',colors[2],18,center=True)
    text(sample,text_regions['news'],'LATEST SUB — Alex   •   DAILY SUBS — 9   •   DAILY BITS — 1200   •   YOUR NEWS HEADLINE',colors[3],19)
    hs=hype.copy();hcolor='#17212b' if id in {'pop-art-riot','porcelain-wave','paper-theatre'} else '#ffffff'
    for key,value in zip(('badge','message','level','percent','remaining'),('BREAKING NEWS','WE HAVE A HYPE TRAIN!','LEVEL 3','67%','02:14')):
        text(hs,hype_fields[key],value,hcolor,16,center=True)
    # Keep baseline anchored at y=128 in all exported comparison frames.
    preview=Image.new('RGBA',(1920,128));preview.alpha_composite(sample,(0,28))
    active=preview.copy();active.alpha_composite(hs,(0,attach_y))
    preview.save(PREVIEW/f'{id}-text.png');active.save(PREVIEW/f'{id}-hype.png')
    assert all(abs(item['vertical_error_px'])<=.5 for item in TEXT_METRICS)
    savej(folder/'text-centering.json',{'method':'measured_raster_ink_bounds','horizontal_alignment_changed':bool(plate_centers),
      'max_vertical_error_px':max(abs(item['vertical_error_px']) for item in TEXT_METRICS),
      'fields':TEXT_METRICS.copy(),'native_obs_validated':False})
    frames=[]
    for frame in range(24):
        t=frame/24*anim.get('period_seconds',12)
        picture=animate(main,folder,anim,t)
        frames.append(solid_preview(picture,'#242a34'))
    frame_ms=round(anim.get('period_seconds',12)*1000/24/10)*10
    frames[0].save(PREVIEW/f'{id}-animation.gif',save_all=True,append_images=frames[1:],duration=frame_ms,loop=0)
    checks={'id':id,'main_size':list(main.size),'hype_size':list(hype.size),
      'main_alpha':alpha_report,'hype_alpha':hypereport,'neutral_hue_bit_exact':True,
      'hue_changes_outside_mask':0,'text_safe_regions':text_regions,
      'all_clip_regions_nonempty':True,'horizontal_stretch':False,
      'runtime_obs_tested':False}
    savej(folder/'checks.json',checks)
    return meta

def gallery(styles):
    html=['<!doctype html><meta charset="utf-8"><title>Signature · recursos gráficos</title>',
      '<style>body{background:#171a1f;color:#eee;font:16px Arial;margin:24px}p{line-height:1.5;max-width:1100px}article{padding:18px 0;border-bottom:1px solid #555}img{display:block;width:100%;margin:12px 0}.skin{background:repeating-conic-gradient(#4b5260 0% 25%,#333945 0% 50%) 0/16px 16px}.white{background:white}.hype{width:65%}label{margin-right:20px}button,select{font:inherit;padding:5px}</style>',
      '<h1>Signature · recursos para integrar</h1>',
      '<p>Once estilos. Base 1920 × 100; Breaking News 1248 × 28 por defecto, con el mismo ancho configurable que los estilos anteriores. Letras y datos de estas vistas son ejemplos separados de los PNG de fondo. Los fondos no contienen nombres, noticias ni separadores de datos.</p>',
      '<p>Se conservan los adornos de las láminas fuera de las caras restauradas. Las superficies ocultas por texto y la transparencia exterior se reconstruyen; las láminas no incluyen sus capas originales. La integración y verificación en OBS son el siguiente paso.</p>',
      '<p><button onclick="document.querySelectorAll(\'.skin\').forEach(x=>x.classList.toggle(\'white\'))">Alternar fondo claro / damero</button></p>']
    for s in styles:
        id=s['id'];html.extend([f'<article><h2>{s["number"]} · {s["name"]}</h2>',
          f'<label>Tono de adornos <select onchange="document.getElementById(\'{id}-main\').src=\'{id}-hue-\'+this.value+\'.png\';document.getElementById(\'{id}-short\').src=\'{id}-hype-hue-\'+this.value+\'.png\'">'+''.join(f'<option>{n}</option>' for n in (0,90,180,270,360))+'</select></label>',
          f'<img class="skin" id="{id}-main" src="{id}-hue-0.png"><img class="skin hype" id="{id}-short" src="{id}-hype-hue-0.png">',
          f'<p>Con textos y Breaking News; base anclada en la misma posición:</p><img class="skin" src="{id}-hype.png">',
          f'<details><summary>Animación de los adornos</summary><img src="{id}-animation.gif"></details></article>'])
    html='\n'.join(html).replace('.png"','.png?v=las-vegas-111"')
    (PREVIEW/'index.html').write_text(html,encoding='utf-8')
    (PREVIEW/'vertical-centering.html').write_text(html,encoding='utf-8')
    (PREVIEW/'paper-pop-corrections.html').write_text(html,encoding='utf-8')
    (PREVIEW/'plate-centers.html').write_text(html,encoding='utf-8')
    (PREVIEW/'graffiti-centering.html').write_text(html,encoding='utf-8')

def main():
    catalog=g.prep.load_catalog();OUT.mkdir(parents=True,exist_ok=True);PREVIEW.mkdir(parents=True,exist_ok=True)
    parser=argparse.ArgumentParser()
    parser.add_argument('--style',action='append',choices=[s['id'] for s in catalog['styles']])
    args=parser.parse_args()
    metadata=[]
    for style in catalog['styles']:
        if args.style and style['id'] not in args.style:continue
        metadata.append(build_style(style));print('ASSEMBLED',style['id'])
    gallery(catalog['styles'])
    lock={str(p.relative_to(OUT)).replace('\\','/'):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    savej(OUT/'manifest.json',{'schema':'nexus.signature.resource-pack.v1','styles':len(catalog['styles']),
      'status':'graphic_resources_assembled_not_integrated_in_obs','files':lock})
    savej(ROOT/'validation/signature-resource-checks.json',{'styles':[json.loads((OUT/m['id']/'checks.json').read_text()) for m in catalog['styles']],
      'native_render_validated':False})
    with zipfile.ZipFile(PREVIEW/'Signature-graphics-resources-v1.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file():z.write(p,str(p.relative_to(OUT)))
    print('PACK',len(lock),'files; gallery',PREVIEW/'index.html')

if __name__=='__main__':main()
