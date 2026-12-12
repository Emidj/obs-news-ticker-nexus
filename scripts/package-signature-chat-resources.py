"""Package only after the independent graphic checks pass."""
from pathlib import Path
import json,hashlib,shutil,zipfile
ROOT=Path(__file__).resolve().parents[1];PACK=ROOT/'integrations/signature-chat/resources';REVIEW=ROOT/'creative/signature-chat-final-review-20261211'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=json.loads((REVIEW/'validation-report.json').read_text(encoding='utf-8'))
assert report['total_cases']==4620 and report['failures']==0
assert report['font_px']==23 and report['sample_emote_px']==20
unchanged=0
for style in json.loads((PACK/'catalog.json').read_text())['styles']:
    id=style['id'];layout=json.loads((PACK/id/'layout.json').read_text(encoding='utf-8'))
    for file,h in layout['original_source_hashes'].items():assert sha(ROOT/'integrations/signature/resources'/id/file)==h
    if id!='toxic-graffiti':
        from PIL import Image
        old=Image.open(ROOT/'creative/signature-chat-cutouts-20261211'/id/'chat-layer-40.png').convert('RGBA').crop((0,28,1920,168))
        new=Image.open(PACK/id/'chat-40.png').convert('RGBA');assert old.tobytes()==new.tobytes();unchanged+=1
report['ten_accepted_default_frames_pixel_identical']=unchanged==10
report['ticker_dll_unchanged']=sha(ROOT/'dist/obs-news-ticker-nexus/bin/64bit/obs-news-ticker-nexus.dll')=='adcbc6db4bf302f215152f01a34c2456927f43c9cf4cd8c142d6357705a84ce8'
report['installer_unchanged']=sha(ROOT/'dist/OBS-News-Ticker-NEXUS-1.1.4-Windows-x64-Setup.exe')=='b332eef9b8d09c7f1cebbca17f088721c45a2fd71c6d65c5b339964323846e10'
assert report['ticker_dll_unchanged'] and report['installer_unchanged']
assert (ROOT/'VERSION').read_text().strip()=='1.1.4'
for path in (REVIEW/'validation-report.json',PACK/'validation-report.json'):path.write_text(json.dumps(report,indent=2),encoding='utf-8')
files={str(p.relative_to(PACK)).replace('\\','/'):sha(p) for p in sorted(PACK.rglob('*')) if p.is_file() and p.name!='manifest.json' and p.suffix!='.zip'}
manifest={'schema':'nexus.signature.chat.graphics.manifest.v1','status':'ready_for_visual_review_not_integrated','styles':11,'native_width':1920,'height_range':[36,55],'default_height':40,'offset_range':[-10,10],'default_offset':0,'height_variants':220,'pixel_cases':4620,'files':files}
(PACK/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
shutil.copytree(PACK,REVIEW/'resources',dirs_exist_ok=True)
shutil.copy2(ROOT/'docs/signature-chat-graphic-resources.md',REVIEW/'README.md')
def archive(root,path):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file() and p.suffix!='.zip':z.write(p,p.relative_to(root))
archive(PACK,REVIEW/'Signature-Chat-Graphics-v1.zip')
archive(REVIEW,REVIEW/'Signature-Chat-Review-v1.zip')
# Independently check every resource in the actual final archive.
with zipfile.ZipFile(REVIEW/'Signature-Chat-Graphics-v1.zip') as z:
    for name,h in files.items():assert hashlib.sha256(z.read(name)).hexdigest()==h
summary={'resource_files':len(files),'graphics_zip_sha256':sha(REVIEW/'Signature-Chat-Graphics-v1.zip'),'review_zip_sha256':sha(REVIEW/'Signature-Chat-Review-v1.zip'),'archive_hashes_verified':True,'originals_unchanged':True,'ten_frames_unchanged':True,'pixel_cases':4620}
(REVIEW/'package-report.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
