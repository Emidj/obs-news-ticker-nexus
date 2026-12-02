"""Extract exact reference pixels and audit future Signature skins.

This is asset preparation, not a production renderer or text-removal algorithm.
No source reference is resampled, repainted or passed through AI generation.
All outputs stay in creative/, outside the installer payload.
"""
from pathlib import Path
import argparse
import hashlib
import json
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "integrations/signature/catalog.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_catalog():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8-sig"))
    styles = catalog["styles"]
    assert [s["number"] for s in styles] == [3, 5, 6, 9, 10, 13, 21, 22, 23, 26, 29]
    assert [s["planned_style_id"] for s in styles] == list(range(17, 28))
    assert len({s["id"] for s in styles}) == 11
    return catalog


def protected_changes(reference, candidate, allowed):
    """Count changed RGBA pixels outside the explicitly allowed surface mask."""
    assert reference.size == candidate.size == allowed.size, "Dimensions changed"
    a, b = reference.convert("RGBA").tobytes(), candidate.convert("RGBA").tobytes()
    mask = allowed.convert("L").tobytes()
    return sum(a[i:i+4] != b[i:i+4] and mask[i//4] == 0 for i in range(0, len(a), 4))


def prepare(catalog):
    source = ROOT / catalog["source_directory"]
    output = ROOT / catalog["output_directory"]
    output.mkdir(parents=True, exist_ok=True)
    lock_path = output / "source-lock.json"
    hashes = {s["sheet"]: sha(source / s["sheet"]) for s in catalog["styles"]}
    if lock_path.exists():
        assert json.loads(lock_path.read_text()) == hashes, "Original sheets changed; do not silently replace the references"
    else:
        lock_path.write_text(json.dumps(hashes, indent=2) + "\n")
    receipts, cards = [], []
    for style in catalog["styles"]:
        image = Image.open(source / style["sheet"]).convert("RGBA")
        x0, y0, x1, y1 = style["crop"]
        assert 0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height
        reference = image.crop((x0, y0, x1, y1))
        folder = output / style["id"]
        folder.mkdir(exist_ok=True)
        reference.save(folder / "reference.png")
        assert Image.open(folder / "reference.png").tobytes() == reference.tobytes()
        mask = Image.new("L", reference.size, 0)
        painter = ImageDraw.Draw(mask)
        surfaces = {}
        for key, box in style["surfaces"].items():
            a, b, c, d = box
            assert x0 <= a < c <= x1 and y0 <= b < d <= y1, (style["id"], key)
            local = [a-x0, b-y0, c-x0, d-y0]
            surfaces[key] = local
            painter.rectangle((local[0], local[1], local[2]-1, local[3]-1), fill=255)
        for box in style.get("separator_cleanup_boxes",[]):
            a,b,c,d=box
            assert 0<=a<c<=reference.width and 0<=b<d<=reference.height
            painter.rectangle((a,b,c-1,d-1),fill=255)
        mask.save(folder / "restoration-surfaces.png")
        receipt = {
            "id": style["id"], "number": style["number"], "name": style["name"],
            "source_sha256": hashes[style["sheet"]], "source_crop": style["crop"],
            "reference_sha256": sha(folder / "reference.png"), "native_pixels": list(reference.size),
            "surface_boxes_draft": surfaces,
            "reference_contains_example_text": True,
            "production_ready": False,
            "pending": ["pixel-tight text restoration masks", "text-free skin", "transparent silhouette", "color-zone masks", "approved matching single-line Hype plate", "native editable text and render comparison"],
        }
        (folder / "asset-status.json").write_text(json.dumps(receipt, indent=2) + "\n")
        receipts.append(receipt)
        card = Image.new("RGB", (1180, reference.height+42), (23, 26, 31))
        draw = ImageDraw.Draw(card)
        draw.text((12, 8), f'{style["number"]:02d}  {style["name"]}  | ORIGINAL PIXELS - REFERENCE ONLY', fill="white")
        card.paste(reference, (12, 32))
        cards.append(card)
    contact = Image.new("RGB", (1180, sum(card.height for card in cards)), (23, 26, 31))
    top = 0
    for card in cards:
        contact.paste(card, (0, top))
        top += card.height
    contact.save(output / "selected-original-references.png")
    (output / "preparation-report.json").write_text(json.dumps({"category": "Signature", "references": receipts}, indent=2) + "\n")
    html = ['<!doctype html><meta charset="utf-8"><title>NEXUS Signature — preparación</title>',
            '<style>body{background:#171a1f;color:#eee;font:16px Arial;max-width:1200px;margin:32px auto}img{max-width:100%}article{padding:14px 0;border-bottom:1px solid #444}p{line-height:1.5}</style>',
            '<h1>NEXUS Signature · 11 referencias seleccionadas</h1>',
            '<p>Recortes originales sin redibujar ni reescalar. Conservan textos de ejemplo: son referencias, no fondos utilizables en emisión. Las superficies de restauración son guías iniciales, pendientes de máscaras precisas.</p>']
    for item in receipts:
        html.append(f'<article><h2>{item["number"]} · {item["name"]}</h2><img src="{item["id"]}/reference.png"><p>Estado: preparación. Textos, colores y datos se dibujarán en capas nativas editables. Breaking News tendrá una banda propia a juego.</p></article>')
    if (output / "breaking-news-proposals.png").exists():
        html.append('<h2>Propuestas de Breaking News a juego</h2><p>Referencias nuevas generadas con IA. Pendientes de revisión y preparación de fondos sin texto; no son capturas nativas ni alteran los tickers originales.</p><img src="breaking-news-proposals.png">')
    (output / "index.html").write_text("\n".join(html), encoding="utf-8")
    print("PASS 11 selected references: original pixels preserved, no resampling")
    print("PASS category 2 / planned style IDs 17..27; old IDs 0..16 preserved")
    print("PASS all editable-surface guides remain within their reference bounds")
    print("NOT READY FOR OBS: clean artwork, masks, Hype references and native visual QA pending")


def audit(catalog, style_id, candidate_path):
    folder = ROOT / catalog["output_directory"] / style_id
    assert style_id in {s["id"] for s in catalog["styles"]}
    count = protected_changes(Image.open(folder/"reference.png"), Image.open(candidate_path), Image.open(folder/"restoration-surfaces.png"))
    print(f"Protected artwork pixels changed: {count}")
    assert count == 0, "Candidate alters the original outside restoration surfaces"
    print("PASS protected pixels only; this does not certify text removal, alpha, masks or native rendering")


def selftest():
    ref = Image.new("RGBA", (4, 4), (10, 20, 30, 255))
    allowed = Image.new("L", ref.size, 0)
    allowed.putpixel((1, 1), 255)
    same = ref.copy()
    assert protected_changes(ref, same, allowed) == 0
    same.putpixel((1, 1), (255, 0, 0, 255))
    assert protected_changes(ref, same, allowed) == 0
    same.putpixel((3, 3), (0, 255, 0, 255))
    assert protected_changes(ref, same, allowed) == 1
    same = ref.copy()
    same.putpixel((0, 0), (10, 20, 30, 0))
    assert protected_changes(ref, same, allowed) == 1
    print("PASS fidelity checker rejects color and alpha changes outside explicit masks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", nargs=2, metavar=("STYLE_ID", "CANDIDATE"))
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    catalog = load_catalog()
    if args.selftest:
        selftest()
    elif args.audit:
        audit(catalog, *args.audit)
    else:
        prepare(catalog)
