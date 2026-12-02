"""Build review-only native-size Signature resources from original artwork.

Image generation supplies restoration material. This asset compositor retains
the source reference outside explicit restoration surfaces. Outputs are NOT
registered in OBS or bundled in the installer until visual QA is complete.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("signature_prep", ROOT/"scripts/prepare-signature.py")
prep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)


def candidate_strip(image):
    pixels = np.asarray(image.convert("RGB"))
    rows = np.flatnonzero((pixels.max(axis=2) > 8).mean(axis=1) > .65)
    assert len(rows), "No restoration strip found"
    return image.crop((0, int(rows[0]), image.width, int(rows[-1])+1)), [0, int(rows[0]), image.width, int(rows[-1])+1]


def fit_native(image, split, left, right, upper=50, lower=50, width=1920, style_id="", mask_mode=False):
    """Uniform scale, then reconstruct missing width without stretching.

    All existing pixels retain their uniformly scaled geometry. Two short
    quiet material samples extend the center by mirrored repetition. This is
    a review draft: per-style seam/material finishing remains mandatory.
    """
    scale = (upper+lower)/image.height
    scaled=image.resize((round(image.width*scale),upper+lower),Image.Resampling.LANCZOS)
    assert scaled.width<=width, "Reference needs a separate narrow-width layout"
    missing=width-scaled.width
    badge_end={"royal-velvet":480,"las-vegas":500,"toxic-graffiti":495,"holographic-origami":500,"retro-laser":510}.get(style_id,left)
    guard=48 if style_id in {"las-vegas","retro-laser"} else 8
    cut1=max(round(max(left,badge_end)*scale)+guard,round(scaled.width*.36))
    cut2=min(round(right*scale)-8,round(scaled.width*.70))
    quiet_source={"royal-velvet":510,"las-vegas":540,"toxic-graffiti":540,"holographic-origami":540,"retro-laser":560}
    if style_id in quiet_source:cut1=round(quiet_source[style_id]*scale)
    assert 8<cut1<cut2<scaled.width-8
    additions=[missing//2,missing-missing//2]
    result=Image.new("RGBA",(width,upper+lower));position=0
    for source_start,source_end,extra in [(0,cut1,additions[0]),(cut1,cut2,additions[1]),(cut2,scaled.width,0)]:
        part=scaled.crop((source_start,0,source_end,scaled.height))
        result.paste(part,(position,0));position+=part.width
        if extra:
            sample=np.asarray(scaled.crop((source_end-8,0,source_end,scaled.height)))
            material_id=style_id.removeprefix("hype-")
            if material_id in {"royal-velvet","las-vegas","retro-laser","woven-signal","toxic-graffiti"}:
                # Restore periodic details and material grain without widening
                # bulbs, grid cells, velvet grain or individual stitches.
                tile_width=24
                tile=np.asarray(scaled.crop((source_end-tile_width,0,source_end,scaled.height)))
                if material_id=="toxic-graffiti":
                    # Restrict synthesis to the quiet 24 px sample. A wider
                    # sample can accidentally include the pink music badge
                    # or the small Hype crown and repeat it across the band.
                    rng=np.random.default_rng(source_end)
                    pieces=[]
                    for _ in range((extra+23)//24):
                        patch=np.roll(tile,int(rng.integers(0,24)),axis=1)
                        pieces.append(patch[:,::-1] if rng.integers(0,2) else patch)
                    extension=np.concatenate(pieces,axis=1)[:,:extra]
                else:
                    extension=np.tile(tile,(1,(extra+tile.shape[1]-1)//tile.shape[1],1))[:,:extra]
            else:
                # Reconstruct a continuous material profile, rather than
                # repeating sloped ornament edges into a saw-tooth pattern.
                profile=sample.mean(axis=1,keepdims=True)
                extension=np.repeat(profile,extra,axis=1)
                rng=np.random.default_rng(sum(style_id.encode())+source_end)
                grain=0 if mask_mode else rng.normal(0,.65,(scaled.height,extra,1))
                extension[:,:,:3]=np.clip(extension[:,:,:3]+grain,0,255)
                extension=extension.astype(np.uint8)
            patch=Image.fromarray(extension)
            result.paste(patch,(position,0));position+=extra
    assert position==width
    return result


def main():
    catalog = prep.load_catalog()
    output = ROOT/catalog["output_directory"]
    results, cards = [], []
    for style in catalog["styles"]:
        folder = output/style["id"]
        candidate_path = folder/"restoration-candidate.png"
        assert candidate_path.exists(), style["id"]
        reference = Image.open(folder/"reference.png").convert("RGBA")
        candidate, crop = candidate_strip(Image.open(candidate_path).convert("RGBA"))
        material = candidate.resize(reference.size, Image.Resampling.LANCZOS)
        separator_boxes=style.get("separator_cleanup_boxes",[])
        if separator_boxes:
            clean_path=folder/"separator-clean-candidate.png"
            assert clean_path.exists(),f"Missing separator restoration for {style['id']}"
            clean,_=candidate_strip(Image.open(clean_path).convert("RGBA"))
            clean=clean.resize(reference.size,Image.Resampling.LANCZOS)
            separator_mask=Image.new("L",reference.size,0)
            painter=ImageDraw.Draw(separator_mask)
            for a,b,c,d in separator_boxes:painter.rectangle((a,b,c-1,d-1),fill=255)
            separator_mask.save(folder/"separator-cleanup-mask.png")
            feather=ImageChops.multiply(separator_mask,separator_mask.filter(ImageFilter.GaussianBlur(.6)))
            material=Image.composite(clean,material,feather)
        allowed = Image.open(folder/"restoration-surfaces.png").convert("L")
        # Feather inside allowed surfaces only: the protected ornament pixels
        # are always copied unchanged from the original, including their alpha.
        blend = ImageChops.multiply(allowed,allowed.filter(ImageFilter.GaussianBlur(1)))
        restored = Image.composite(material,reference,blend)
        changed = prep.protected_changes(reference,restored,allowed)
        assert changed == 0
        restored.save(folder/"restored-review.png")
        x0,y0,_,_=style["crop"]
        surfaces={key:[a-x0,b-y0,c-x0,d-y0] for key,(a,b,c,d) in style["surfaces"].items()}
        split=round((surfaces["upper"][3]+surfaces["news"][1])/2)
        split=max(1,min(reference.height-1,split))
        left=max(surfaces["header"][2],surfaces["subtitle"][2])+24
        right=max(left+1,reference.width-90)
        native=fit_native(restored,split,left,right,style_id=style["id"])
        assert native.size == (1920,100)
        native.save(folder/"skin-1920x100-review.png")
        item={"id":style["id"],"number":style["number"],"name":style["name"],
              "reference_size":list(reference.size),"restoration_crop":crop,
              "candidate_sha256":hashlib.sha256(candidate_path.read_bytes()).hexdigest(),
              "protected_pixels_changed":changed,"review_output_size":[1920,100],
              "upper_height":50,"lower_height":50,"split_source":split,
              "horizontal_guides":[left,right],"native_layout_status":"uniform_scale_plus_reconstructed_center_review_only",
              "horizontal_stretch":False,
              "baked_separator_cleanup_boxes":separator_boxes,
              "production_ready":False,"pending":["text_and_icon_remnant_review","precise_restoration_masks","transparent_silhouette","editable_color_masks","per_style_scaling_and_Hype_skin","native_render_comparison"]}
        (folder/"restoration-review-status.json").write_text(json.dumps(item,indent=2)+"\n")
        results.append(item)
        card=Image.new("RGB",(1944,140),(23,26,31));draw=ImageDraw.Draw(card)
        draw.text((12,8),f'{style["number"]:02d} {style["name"]} | 1920 x 100 | RESTORATION REVIEW ONLY',fill="white")
        card.paste(native,(12,32),native)
        cards.append(card)
    sheet=Image.new("RGB",(1944,len(cards)*140),(23,26,31))
    for i,card in enumerate(cards):sheet.paste(card,(0,i*140))
    sheet.save(output/"clean-candidates-1920-review.png")
    report={"schema":"nexus.signature.restoration-review.v1","category":"Signature","production_ready":False,"styles":results}
    (output/"restoration-review-report.json").write_text(json.dumps(report,indent=2)+"\n")
    html=['<!doctype html><meta charset="utf-8"><title>Signature — limpieza y dimensiones</title>',
          '<style>body{background:#171a1f;color:#eee;font:16px Arial;margin:24px}img{max-width:100%}article{padding:16px 0;border-bottom:1px solid #555}p{max-width:1000px;line-height:1.5}label{display:block;color:#ffcb60}</style>',
          '<h1>Signature · limpieza de los 11 estilos</h1>',
          '<p>Todos los archivos de revisión miden 1920 × 100 px: dos bandas de 50 px. En la integración se conservarán las alturas existentes de cada fuente. Los adornos fuera de las superficies de restauración proceden de los originales. Estas superficies y el escalado todavía son borradores, no estilos terminados.</p>',
          '<p>Los separadores verticales de datos se han retirado de los fondos afectados. Los separadores necesarios se dibujarán mediante el motor según las posiciones reales de cada apartado. Las referencias originales se conservan intactas, por eso siguen mostrando sus textos y separadores.</p>']
    for item in results:
        id=item['id']
        html.append(f'<article><h2>{item["number"]} · {item["name"]}</h2><label>Referencia original</label><img src="{id}/reference.png"><label>Candidato de restauración con adorno original protegido</label><img src="{id}/restored-review.png"><label>1920 × 100: escala proporcional y reconstrucción del centro SIN estiramiento; acabado todavía provisional</label><img src="{id}/skin-1920x100-review.png"><p>Píxeles modificados fuera de las superficies permitidas: {item["protected_pixels_changed"]}. Pendientes: comprobar restos de letras e iconos, transparencia, máscaras de color, geometría por estilo y Breaking News.</p></article>')
    html.append('<h2>Referencia nueva de Breaking News</h2><img src="breaking-news-proposals.png">')
    (output/"restoration-review.html").write_text("\n".join(html),encoding="utf-8")
    print("PASS 11 restoration candidates; original pixels outside permitted surfaces unchanged")
    print("PASS 11 review resources at exactly 1920x100 (50+50)")
    print("REVIEW ONLY: masks, geometry, remaining glyphs, alpha and Hype not yet certified")


def selftest():
    image=Image.new("RGBA",(200,100),(12,18,24,255))
    draw=ImageDraw.Draw(image)
    draw.ellipse((6,20,26,40),fill=(255,0,0,255))
    draw.ellipse((174,20,194,40),fill=(0,0,255,255))
    for width in (1370,1920,2560):
        fitted=fit_native(image,50,45,165,width=width)
        pixels=np.asarray(fitted)
        for channel in (0,2):
            ys,xs=np.where((pixels[:,:,channel]==255)&(pixels[:,:,1]==0))
            assert xs.max()-xs.min()+1==21 and ys.max()-ys.min()+1==21
        assert fitted.size==(width,100)
    print("PASS proportional endcap geometry at 1370/1920/2560: circles remain 21x21, no horizontal stretch")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest",action="store_true")
    args=parser.parse_args()
    selftest() if args.selftest else main()
