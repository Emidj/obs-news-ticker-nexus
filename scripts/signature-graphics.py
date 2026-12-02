"""Prepare layered Signature graphic resources, independently of OBS code.

Original raster ornament is retained. AI candidates supply material only under
the measured lettering. Native-size resources use proportional reconstruction.
"""
from pathlib import Path
from collections import deque
import argparse
import hashlib
import importlib.util
import json
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT=Path(__file__).resolve().parents[1]
def module(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
prep=module("signature_prep","scripts/prepare-signature.py")
build=module("signature_build","scripts/build-signature-candidates.py")
OUT=ROOT/"creative/signature-assets-v1"

HYPE={
 "royal-velvet":([40,134,925,212],[129,165,854,195]),
 "las-vegas":([38,267,927,337],[129,288,856,320]),
 "toxic-graffiti":([40,392,928,472],[129,412,855,443]),
 "holographic-origami":([39,520,925,594],[130,542,856,574]),
 "retro-laser":([39,645,923,720],[139,667,856,700]),
 "pop-art-riot":([44,771,919,845],[141,794,856,825]),
 "kinetic-watchmaker":([40,896,930,971],[140,917,854,949]),
 "porcelain-wave":([40,1017,930,1093],[143,1038,854,1072]),
 "woven-signal":([39,1137,933,1208],[148,1154,855,1186]),
 "paper-theatre":([39,1251,932,1333],[147,1273,857,1310]),
 "lacquer-ink":([39,1381,931,1455],[148,1397,856,1432])}

# Source-coordinate badge protection: restore lettering, never the outline.
BADGES={
 "royal-velvet":([329,29,469,61],[339,34,458,56],"gold"),
 "las-vegas":([334,10,488,50],[350,20,474,42],"light"),
 "toxic-graffiti":([343,13,488,50],[357,21,477,43],"dark"),
 "holographic-origami":([340,12,487,46],[354,18,475,40],"light"),
 "retro-laser":([361,13,498,47],[374,20,486,42],"light")}

# Generous search bounds; the selected connected material determines the
# actual contour. Letter islands are filled, outlines remain outside the mask.
PLANES={
 "royal-velvet":{
  "header":([10,8,270,115],"wine",[130,65]),"upper":([252,16,1045,65],"wine",[650,55]),"news":([240,61,1040,108],"light_bg",[650,94]),"music":([315,23,501,63],"wine",[410,51])},
 "las-vegas":{
  "header":([25,0,280,104],"red_bg",[160,60]),"upper":([275,8,1040,52],"dark_bg",[700,40]),"news":([255,51,1040,94],"light_bg",[650,80]),"music":([330,8,500,51],"red_bg",[420,39])},
 "toxic-graffiti":{
  "header":([15,0,272,75],"yellow_bg",[180,56]),"subtitle":([75,51,205,96],"dark_bg",[130,82]),"upper":([270,9,1045,53],"dark_bg",[680,44]),"news":([250,49,1040,97],"light_bg",[650,83]),"music":([335,10,500,51],"pink_bg",[451,42])},
 "holographic-origami":{
  "header":([50,0,298,54],"dark_bg",[182,36]),"subtitle":([75,41,274,80],"light_bg",[150,68]),"upper":([285,9,1048,51],"dark_bg",[650,38]),"news":([260,46,1048,80],"light_bg",[650,69]),"music":([330,9,510,49],"dark_bg",[420,38])},
 "retro-laser":{
  "header":([95,5,292,82],"dark_bg",[200,47]),"upper":([285,9,1045,49],"dark_bg",[650,40]),"news":([260,47,1045,83],"dark_bg",[650,71]),"music":([350,12,510,49],"dark_bg",[450,39])},
 "pop-art-riot":{
  "header":([30,5,310,113],"yellow_bg",[110,61]),"subtitle":([140,67,252,116],"red_bg",[200,100]),"upper":([323,22,1053,65],"light_bg",[650,55]),"news":([315,60,1053,107],"light_bg",[650,97])},
 "kinetic-watchmaker":{
  "header":([90,10,292,94],"silver_bg",[140,52]),"subtitle":([135,48,253,90],"dark_bg",[180,76]),"upper":([285,10,1061,51],"dark_bg",[650,41]),"news":([285,46,1061,92],"dark_bg",[650,84])},
 "porcelain-wave":{
  "header":([112,8,302,103],"light_bg",[225,53]),"subtitle":([145,54,263,96],"blue_bg",[190,78]),"upper":([298,8,1060,58],"light_bg",[650,49]),"news":([298,52,1060,98],"light_bg",[650,88])},
 "woven-signal":{
  "header":([115,16,306,99],"navy_bg",[240,60]),"subtitle":([150,59,266,98],"orange_bg",[210,84]),"upper":([307,17,1064,59],"navy_bg",[650,48]),"news":([307,53,1064,102],"navy_bg",[650,93])},
 "paper-theatre":{
  "header":([112,4,311,98],"light_bg",[230,51]),"subtitle":([155,56,279,98],"coral_bg",[210,79]),"upper":([307,8,1073,55],"navy_bg",[650,42]),"news":([307,49,1073,99],"light_bg",[650,88])},
 "lacquer-ink":{
  "header":([108,0,312,50],"dark_bg",[195,42]),"subtitle":([139,39,263,84],"red_bg",[190,68]),"upper":([298,7,1073,47],"dark_bg",[650,37]),"news":([282,41,1073,88],"dark_bg",[650,79])}}

def bg_pred(a,kind):
    p=a[:,:,:3].astype(float);r,g,b=np.moveaxis(p,-1,0);hi=p.max(2);lo=p.min(2);lum=p.mean(2)
    if kind=="wine":return (r>g*1.6)&(b>g*1.05)&(r>b*1.04)
    if kind=="red_bg":return (r>g*1.7)&(r>b*1.5)&(r>55)
    if kind=="yellow_bg":return (r>85)&(g>75)&(b<np.minimum(r,g)*.65)
    if kind=="pink_bg":return (r>95)&(b>60)&(g<r*.6)
    if kind=="light_bg":return (lum>100)&((hi-lo)<110)
    if kind=="silver_bg":return (lum>65)&((hi-lo)<60)
    if kind=="blue_bg":return (b>r*1.3)&(b>g*.95)&(b>35)
    if kind=="orange_bg":return (r>g*1.15)&(g>b*1.4)&(r>75)
    if kind=="coral_bg":return (r>g*1.15)&(r>b*1.12)&(r>90)
    if kind=="navy_bg":return (hi<170)&(b>=r*.8)
    return hi<145

def region_groups(binary):
    h,w=binary.shape;seen=np.zeros((h,w),bool);groups=[]
    for y,x in zip(*np.where(binary)):
        if seen[y,x]:continue
        q=deque([(int(y),int(x))]);seen[y,x]=True;points=[];edge=False
        while q:
            yy,xx=q.popleft();points.append((yy,xx));edge|=yy==0 or xx==0 or yy==h-1 or xx==w-1
            for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):
                ny,nx=yy+dy,xx+dx
                if 0<=ny<h and 0<=nx<w and binary[ny,nx] and not seen[ny,nx]:seen[ny,nx]=True;q.append((ny,nx))
        groups.append((points,edge))
    return groups

def fill_holes(binary):
    out=binary.copy()
    for points,edge in region_groups(~binary):
        if not edge:
            for y,x in points:out[y,x]=True
    return out

def surface_mask(reference,roi,kind,seed,enclosed=False):
    w,h=reference.size;a,b,c,d=roi;a=max(0,a);b=max(0,b);c=min(w,c);d=min(h,d)
    p=np.asarray(reference);binary=bg_pred(p[b:d,a:c],kind)
    groups=[(points,edge) for points,edge in region_groups(binary) if len(points)>25]
    assert groups,(kind,roi)
    closed=[g for g in groups if not g[1] and len(g[0])>(c-a)*(d-b)*.06]
    if enclosed and closed:groups=closed
    sx,sy=seed[0]-a,seed[1]-b
    def score(group):
        points,_=group
        distance=min((x-sx)**2+(y-sy)**2 for y,x in points)
        return (-len(points),distance)
    points,_=min(groups,key=score);selected=np.zeros(binary.shape,bool)
    for y,x in points:selected[y,x]=True
    selected=fill_holes(selected)
    out=Image.new("L",reference.size);out.paste(Image.fromarray(selected.astype(np.uint8)*255),(a,b))
    return out

def source_planes(reference,id):
    masks={key:surface_mask(reference,*values,enclosed=key in {"music","subtitle"}) for key,values in PLANES[id].items()}
    # Measured inner faces. Material segmentation alone mistakes letter
    # counters for faces when glyphs touch a bevel. Keep the original bevel.
    measured={
      "royal-velvet":{"music":[(350,34),(469,34),(463,56),(339,56)]},
      "las-vegas":{"header":[(77,20),(158,20),(168,12),(196,12),(207,22),(240,22),(257,40),(231,80),(100,80),(65,47)]},
      "holographic-origami":{"music":[(368,21),(488,21),(477,37),(360,37)]}}
    measured["lacquer-ink"]={"upper":[(310,9),(1070,9),(1070,42),(310,42)],
      "news":[(298,44),(1070,44),(1070,76),(312,76)]}
    for role,points in measured.get(id,{}).items():
        plane=Image.new("L",reference.size)
        ImageDraw.Draw(plane).polygon(points,fill=255)
        masks[role]=plane
    # Independent plates must not be recolored as part of their parent plane.
    if "subtitle" in masks:masks["header"]=ImageChops.subtract(masks["header"],masks["subtitle"].filter(ImageFilter.MaxFilter(3)))
    if "music" in masks:masks["upper"]=ImageChops.subtract(masks["upper"],masks["music"].filter(ImageFilter.MaxFilter(5)))
    return masks

def color_pred(a,kind):
    p=a[:,:,:3].astype(float);r,g,b=np.moveaxis(p,-1,0)
    high=p.max(2);low=p.min(2);lum=p.mean(2)
    if kind=="dark":return lum<120
    if kind=="navy":return (b>r*1.35)&(b>g*1.05)&(lum<160)
    if kind=="gold":return (r>140)&(g>95)&(b<g*.85)
    if kind=="warm_light":return (r>150)&(g>95)
    return (lum>115)&((high-low)<100)

def components(binary,min_area=4,min_height=3,max_width=220):
    """Keep isolated ink, reject panel edges crossing the ROI boundary."""
    h,w=binary.shape;seen=np.zeros((h,w),bool);out=np.zeros((h,w),np.uint8)
    for y,x in zip(*np.where(binary)):
        if seen[y,x]:continue
        queue=deque([(int(y),int(x))]);seen[y,x]=True;points=[];edge=False
        while queue:
            yy,xx=queue.popleft();points.append((yy,xx))
            edge|=yy==0 or xx==0 or yy==h-1 or xx==w-1
            for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):
                ny,nx=yy+dy,xx+dx
                if 0<=ny<h and 0<=nx<w and binary[ny,nx] and not seen[ny,nx]:
                    seen[ny,nx]=True;queue.append((ny,nx))
        ys=[p[0] for p in points];xs=[p[1] for p in points]
        if not edge and len(points)>=min_area and max(ys)-min(ys)+1>=min_height and max(xs)-min(xs)+1<=max_width:
            for yy,xx in points:out[yy,xx]=255
    return out

def ink_mask(reference,style):
    p=np.asarray(reference);w,h=reference.size;result=Image.new("L",(w,h))
    x0,y0,_,_=style["crop"];id=style["id"]
    for role,global_box in style["surfaces"].items():
        a,b,c,d=global_box;box=[a-x0,b-y0,c-x0,d-y0]
        x,y,r,bottom=box;region=p[y:bottom,x:r]
        if role=="header":
            kind="dark" if id in {"toxic-graffiti","pop-art-riot","kinetic-watchmaker","paper-theatre"} else "navy" if id=="porcelain-wave" else "warm_light" if id=="las-vegas" else "light"
        elif role=="news":kind="dark" if id in {"royal-velvet","las-vegas","toxic-graffiti","holographic-origami","pop-art-riot","porcelain-wave","paper-theatre"} else "light"
        elif role=="subtitle":kind="dark" if id=="holographic-origami" else "light"
        else:kind="dark" if id=="pop-art-riot" else "navy" if id=="porcelain-wave" else "light"
        binary=color_pred(region,kind)
        if role=="upper" and id in BADGES:
            protected,_,_=BADGES[id];pa,pb,pc,pd=protected
            binary[max(0,pb-y):min(bottom-y,pd-y),max(0,pa-x):min(r-x,pc-x)]=False
        low=role=="header" and id=="las-vegas"
        kept=components(binary,min_area=1 if low else 4,min_height=1 if low else 3)
        patch=Image.fromarray(kept).filter(ImageFilter.MaxFilter(5))
        result.paste(ImageChops.lighter(result.crop(box),patch),(x,y))
    if id in BADGES:
        _,box,kind=BADGES[id];x,y,r,b=box
        kept=components(color_pred(p[y:b,x:r],kind),min_area=2,min_height=2)
        patch=Image.fromarray(kept).filter(ImageFilter.MaxFilter(5))
        result.paste(ImageChops.lighter(result.crop(box),patch),(x,y))
    # Weather suns have colored fill in addition to the white/black outline.
    upper=style["surfaces"]["upper"];y=upper[1]-y0;b=upper[3]-y0
    if id not in {"porcelain-wave"}:
        x=max(0,round(w*.67));r=min(w,round(w*.76))
        gold=components(color_pred(p[y:b,x:r],"gold"),min_area=2,min_height=2,max_width=40)
        patch=Image.fromarray(gold).filter(ImageFilter.MaxFilter(5))
        result.paste(ImageChops.lighter(result.crop((x,y,r,b)),patch),(x,y))
    draw=ImageDraw.Draw(result)
    for a,b,c,d in style.get("separator_cleanup_boxes",[]):draw.rectangle((a,b,c-1,d-1),fill=255)
    return result

def source_material(folder,size):
    image,crop=build.candidate_strip(Image.open(folder/"restoration-candidate.png").convert("RGBA"))
    image=image.resize(size,Image.Resampling.LANCZOS)
    if (folder/"separator-clean-candidate.png").exists():
        clean,_=build.candidate_strip(Image.open(folder/"separator-clean-candidate.png").convert("RGBA"))
        clean=clean.resize(size,Image.Resampling.LANCZOS)
        mask=Image.open(folder/"separator-cleanup-mask.png")
        image=Image.composite(clean,image,mask)
    if folder.name=="holographic-origami":
        # Generated blank material carried a rectangular bevel remnant.
        # Retain the reference fold and use its quiet navy material under
        # only the removable music icon and divider.
        original=Image.open(folder/"reference.png").convert("RGBA")
        image.paste(original.crop((260,0,350,46)),(260,0))
        pixels=np.asarray(image).copy();ref=np.asarray(original)
        for a,b,c,d in ((300,16,323,44),(336,16,348,44)):
            pixels[b:d,a:c]=ref[b:d,328:329]
        image=Image.fromarray(pixels)
    return image

def extract_main(style,source):
    folder=source/style["id"];reference=Image.open(folder/"reference.png").convert("RGBA")
    material=source_material(folder,reference.size)
    planes=source_planes(reference,style["id"])
    mask=Image.new("L",reference.size)
    for plane in planes.values():mask=ImageChops.lighter(mask,plane)
    clean=Image.composite(material,reference,mask)
    assert prep.protected_changes(reference,clean,mask)==0
    folderout=OUT/style["id"];folderout.mkdir(parents=True,exist_ok=True)
    mask.save(folderout/"source-restoration-mask.png");clean.save(folderout/"source-clean.png")
    for name,plane in planes.items():plane.save(folderout/("source-zone-"+name+".png"))
    status=json.loads((folder/"restoration-review-status.json").read_text())
    native=build.fit_native(clean,status["split_source"],*status["horizontal_guides"],style_id=style["id"])
    native.save(folderout/"main-opaque.png")
    native_planes={}
    for role,plane in planes.items():
        fitted=build.fit_native(plane.convert("RGBA"),status["split_source"],*status["horizontal_guides"],style_id=style["id"],mask_mode=True).getchannel("R")
        fitted.save(folderout/("mask-"+role+"-review.png"));native_planes[role]=fitted
    native_controls(native,native_planes,folderout,style)
    return native

def hue_shift(image,mask,degrees):
    """Rotate chroma about Rec.709 luminance; compress to RGB gamut.

    Both neutral endpoints bypass all conversion, preserving original bytes.
    A native renderer must reproduce this policy; this is the asset preview.
    """
    if degrees%360==0:return image.copy()
    p=np.asarray(image).astype(float);rgb=p[:,:,:3]/255
    weights=np.array([.2126,.7152,.0722]);y=rgb@weights
    u=rgb[:,:,0]-y;v=rgb[:,:,2]-y
    theta=np.deg2rad(degrees);co,si=np.cos(theta),np.sin(theta)
    uu=u*co-v*si;vv=u*si+v*co
    chroma=np.stack([uu,-(weights[0]*uu+weights[2]*vv)/weights[1],vv],axis=2)
    scale=np.ones(y.shape)
    for channel in range(3):
        c=chroma[:,:,channel]
        bound=np.where(c>0,(1-y)/np.maximum(c,1e-12),y/np.maximum(-c,1e-12))
        scale=np.minimum(scale,bound)
    shifted=np.clip(y[:,:,None]+chroma*scale[:,:,None],0,1)*255
    mix=np.asarray(mask).astype(float)[:,:,None]/255
    p[:,:,:3]=np.rint(rgb*255*(1-mix)+shifted*mix)
    return Image.fromarray(p.astype(np.uint8),"RGBA")

def native_controls(native,planes,folder,style):
    p=np.asarray(native);rgb=p[:,:,:3].astype(float);hi=rgb.max(2);lo=rgb.min(2)
    union=Image.new("L",native.size)
    for mask in planes.values():union=ImageChops.lighter(union,mask)
    # Colorful ornament only: exclude neutral matte/highlights and protect
    # independently editable surface contours explicitly.
    colorful=((hi-lo)>22)&(hi>45)
    accents=Image.fromarray(colorful.astype(np.uint8)*255)
    accents=ImageChops.subtract(accents,union.filter(ImageFilter.MaxFilter(3)))
    accents.save(folder/"mask-accents-review.png")
    for degrees in (0,90,180,270,360):hue_shift(native,accents,degrees).save(folder/f"hue-{degrees:03d}-review.png")
    assert hue_shift(native,accents,0).tobytes()==native.tobytes()
    assert hue_shift(native,accents,360).tobytes()==native.tobytes()
    shifted=np.asarray(hue_shift(native,accents,90));outside=np.asarray(accents)==0
    assert np.array_equal(shifted[outside],p[outside])
    # Do not silently promote tentative contour masks to production resources.
    metadata={"style":style["id"],"status":"visual_review_required","production_ready":False,
      "base_size":[1920,100],"accent_hue":{"range":[0,360],"default":0,
      "neutral_endpoints_byte_identical":True,"scope":"mask-accents-review.png",
      "algorithm":"Rec709_luminance_chroma_rotation_with_gamut_compression",
      "native_implementation":False},"animation":style["animation"],
      "animation_controls":{"enabled":True,"speed":"independent","intensity":"independent"},
      "pending":["visual_contour_acceptance","transparent_silhouette","animation_layers","native_integration"]}
    if style["id"]=="pop-art-riot":
        # Isolated dark round marks on colored paper. Never include a large
        # black outline, lettering or a data plane in the pulse mask.
        candidates=(hi<110)&(np.asarray(union)==0)
        dots=np.zeros(candidates.shape,np.uint8)
        for points,edge in region_groups(candidates):
            ys,xs=zip(*points);w=max(xs)-min(xs)+1;h=max(ys)-min(ys)+1
            if not edge and 3<=len(points)<=70 and 2<=w<=11 and 2<=h<=11 and .6<w/h<1.6:
                for y,x in points:dots[y,x]=255
        pulse=Image.fromarray(dots);pulse.save(folder/"mask-halftone-review.png")
        frames=[]
        for phase in np.linspace(0,2*np.pi,32,endpoint=False):
            strength=.07*(1-np.cos(phase))/2
            q=p.copy();blend=np.asarray(pulse).astype(float)[:,:,None]/255*strength
            q[:,:,:3]=np.rint(rgb*(1-blend)+255*blend).astype(np.uint8)
            frames.append(Image.fromarray(q).convert("RGB"))
        frames[0].save(folder/"halftone-pulse-review.gif",save_all=True,append_images=frames[1:],duration=80,loop=0)
        metadata["halftone_pulse"]={"preview_period_ms":2560,"max_light_mix":.07,"moves_geometry":False,"mask_pixels":int((dots>0).sum())}
    (folder/"controls-review.json").write_text(json.dumps(metadata,indent=2)+"\n")

def extract_hype(style,reference_atlas,clean_atlas):
    crop,box=HYPE[style["id"]];reference=reference_atlas.crop(crop).convert("RGBA")
    material=clean_atlas.crop(crop).convert("RGBA")
    a,b,c,d=box;x0,y0,_,_=crop;local=(a-x0,b-y0,c-x0,d-y0)
    p=np.asarray(reference);x,y,r,bottom=local
    kind="wine" if style["id"]=="royal-velvet" else "light_bg" if style["id"] in {"pop-art-riot","porcelain-wave","paper-theatre"} else "navy_bg" if style["id"]=="woven-signal" else "dark_bg"
    mask=surface_mask(reference,[max(0,x-8),max(0,y-6),min(reference.width,r+7),min(reference.height,bottom+6)],kind,[reference.width//2,(y+bottom)//2])
    clean=Image.composite(material,reference,mask)
    assert prep.protected_changes(reference,clean,mask)==0
    folder=OUT/style["id"];reference.save(folder/"hype-reference.png");mask.save(folder/"hype-source-ink-mask.png")
    clean.save(folder/"hype-source-clean.png")
    # Geometry is proportionally scaled, and the missing width reconstructed.
    native=build.fit_native(clean,reference.height//2,90,reference.width-90,upper=14,lower=14,width=1248,style_id="hype-"+style["id"])
    native.save(folder/"hype-opaque.png")
    return native

def main():
    catalog=prep.load_catalog();source=ROOT/catalog["output_directory"];OUT.mkdir(exist_ok=True)
    ref=Image.open(source/"breaking-news-proposals.png").convert("RGBA")
    clean=Image.open(source/"breaking-news-clean-candidate.png").convert("RGBA")
    assert ref.size==clean.size
    for style in catalog["styles"]:
        extract_main(style,source);extract_hype(style,ref,clean)
        print("REVIEW contour restoration:",style["id"])
    gallery=['<!doctype html><meta charset="utf-8"><title>Signature · pruebas de color</title>',
      '<style>body{background:#171a1f;color:#eee;font:16px Arial;margin:24px}img{display:block;width:100%;margin:12px 0}img[src$="hype-opaque.png"]{width:65%}article{border-bottom:1px solid #555;padding:16px 0}input{width:320px}p{line-height:1.5;max-width:950px}</style>',
      '<h1>Signature · tono de adornos y acentos</h1>',
      '<p>La base mide 1920 px. Breaking News mantiene la anchura de los estilos existentes: 65% en automático (1248 px), o el ancho personalizado de los ajustes. No ocupa toda la pantalla.</p>',
      '<p>Pruebas gráficas de los once estilos. No están incorporadas al plugin. Las máscaras y los fondos siguen en revisión; faltan las siluetas transparentes y la separación definitiva de animaciones. Esta página muestra muestras de tono, no el deslizador continuo del futuro plugin.</p>',
      '<p>0° y 360° conservan exactamente los píxeles originales. Las superficies editables quedan protegidas por sus máscaras; el cambio de tono conserva la luminancia y reduce la saturación cuando el color queda fuera del rango disponible.</p>']
    for style in catalog["styles"]:
        id=style['id'];gallery.append(f'<article><h2>{style["number"]} · {style["name"]}</h2><label>Tono: <select onchange="this.parentElement.nextElementSibling.src=\'{id}/hue-\'+this.value+\'-review.png\'">'+''.join(f'<option value="{n:03d}">{n}°</option>' for n in (0,90,180,270,360))+f'</select></label><img src="{id}/hue-000-review.png"><p>Breaking News, fondo separado:</p><img src="{id}/hype-opaque.png">')
        if id=='pop-art-riot':gallery.append(f'<p>Prueba de pulso suave de las tramas de puntos (2,56 s por ciclo):</p><img src="{id}/halftone-pulse-review.gif">')
        gallery.append('</article>')
    (OUT/'controls-review.html').write_text('\n'.join(gallery),encoding='utf-8')

if __name__=="__main__":
    main()
