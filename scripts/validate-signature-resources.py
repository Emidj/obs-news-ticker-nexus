"""Check delivered Signature graphics independently of the compositor."""
from pathlib import Path
import hashlib
import importlib.util
import json
import zipfile
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'integrations/signature/resources'
spec=importlib.util.spec_from_file_location('graphics',ROOT/'scripts/signature-graphics.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
spec=importlib.util.spec_from_file_location('finalize',ROOT/'scripts/finalize-signature-resources.py')
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)

def main():
    catalog=json.loads((ROOT/'integrations/signature/catalog.json').read_text())
    lock=json.loads((ROOT/'creative/signature-preparation/source-lock.json').read_text())
    for name,digest in lock.items():
        path=ROOT/catalog['source_directory']/name
        assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,('Reference changed',name)
    manifest=json.loads((OUT/'manifest.json').read_text())
    assert manifest['styles']==len(catalog['styles'])==11
    for name,digest in manifest['files'].items():
        assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==digest,('Resource changed',name)
    results=[]
    for style in catalog['styles']:
        id=style['id'];folder=OUT/id
        meta=json.loads((folder/'layout.json').read_text())
        a=Image.open(folder/'main.png');h=Image.open(folder/'hype.png')
        assert a.size==(1920,100) and h.size==(1248,28)
        assert a.mode==h.mode=='RGBA'
        for label,image in (('main',a),('hype',h)):
            alpha=np.asarray(image.getchannel('A'))
            assert (alpha==0).any() and (alpha==255).any() and ((alpha>0)&(alpha<255)).any(),(id,label,'alpha')
        for path in folder.glob('mask-*.png'):
            mask=Image.open(path);is_hype='hype' in path.name
            image=h if is_hype else a
            assert mask.mode=='L' and mask.size==image.size,(id,path.name,'format')
            assert np.all(np.asarray(mask)<=np.asarray(image.getchannel('A'))),(id,path.name,'coverage outside silhouette')
        for path in folder.glob('clip-*.png'):
            m=Image.open(path);assert m.getbbox(),(id,path.name,'empty clip')
        for key,(x,y,r,b) in meta['text_safe_rects'].items():
            assert 0<=x<r<=1920 and 0<=y<b<=100,(id,key,'invalid text bounds')
        measured=json.loads((folder/'text-centering.json').read_text())
        assert measured['max_vertical_error_px']<=.5
        for i,role in enumerate(('header','subtitle')):
            anchor=meta.get('plate_centroid_anchors',{}).get(role)
            if anchor:
                box=meta['text_safe_rects'][role]
                assert abs((box[0]+box[2])/2-anchor[0])<=.5,(id,role,'horizontal plate center')
                if id in {'pop-art-riot','toxic-graffiti'}:
                    assert abs((box[1]+box[3])/2-anchor[1])<=.5,(id,role,'vertical plate center')
        rotations=meta.get('text_rotation_degrees_ccw',{})
        if id=='pop-art-riot':
            assert rotations=={'header':7.0,'subtitle':7.0}
            assert all(x['rotation_degrees_ccw']==7 for x in measured['fields'][:2])
            assert all(x.get('rotation_degrees_ccw',0)==0 for x in measured['fields'][2:])
        if id=='paper-theatre':
            assert 64<=meta['vertical_alignment']['news_center_y']<=68,'Paper news must exclude turquoise ornament'
        for field in measured['fields']:
            a0,b0,c0,d0=field['space'];x0,y0,r0,t0=field['ink_bounds']
            assert abs((y0+t0-b0-d0)/2)<=.5,(id,field['text'],'vertical centering')
        # Reconstruct the prior horizontal bounds independently. This change
        # must not recenter scrolling text horizontally or move any X inset.
        for role in ('upper','news'):
            if role=='upper' and meta.get('music_plate_translation',[0,0])[0]!=0:continue
            plane=Image.open(folder/f'mask-{role}.png').convert('L')
            safe=plane.filter(f.ImageFilter.MinFilter(5))
            xleft=meta['text_safe_rects'][role][0]
            previous=f.largest_rect(safe,xleft,1860,min_height=min(17,safe.getbbox()[3]-safe.getbbox()[1]))
            assert previous[0]==xleft and previous[2]==meta['text_safe_rects'][role][2],(id,role,'X bounds changed')
        upper=meta['text_safe_rects']['upper']
        assert upper[2]-upper[0]>=1000,(id,'now playing / weather / clock span too small')
        hs=meta['hype']['safe_rect']
        assert hs[0]<100 and hs[2]-hs[0]>1000,(id,'Hype plane truncated')
        for key,(x,y,r,b) in meta['hype']['field_rects'].items():
            assert hs[0]<=x<r<=hs[2] and hs[1]<=y<b<=hs[3],(id,key,'Hype field bounds')
        assert meta['hype']['relative_top']+28==meta['hype']['attach_y']
        assert meta['hype']['base_anchor']=='unchanged'
        for image,maskfile in ((a,'mask-accents.png'),(h,'mask-hype-accents.png')):
            mask=Image.open(folder/maskfile)
            assert g.hue_shift(image,mask,0).tobytes()==image.tobytes()==g.hue_shift(image,mask,360).tobytes()
            shifted=np.asarray(g.hue_shift(image,mask,90));outside=np.asarray(mask)==0
            assert np.array_equal(shifted[outside],np.asarray(image)[outside])
            assert np.array_equal(shifted[:,:,3],np.asarray(image)[:,:,3])
        source=ROOT/'creative/signature-assets-v1'/id
        original=Image.open(ROOT/'creative/signature-preparation'/id/'reference.png').convert('RGBA')
        clean=Image.open(source/'source-clean.png').convert('RGBA')
        mask=Image.open(source/'source-restoration-mask.png')
        assert g.prep.protected_changes(original,clean,mask)==0,(id,'ornament altered outside restoration faces')
        animation=json.loads((folder/'animation.json').read_text())
        assert animation['disabled_draw']=='main.png' and not animation['affects_text'] and not animation['moves_layout']
        if animation['kind']=='slow_gear_rotation':
            assert (folder/animation['stationary']).exists()
            assert (folder/animation['foreground']['file']).exists()
            assert len(animation['layers'])==6
            for layer in animation['layers']:assert (folder/layer['file']).exists()
        else:assert Image.open(folder/animation['mask']).getbbox(),(id,'empty animation mask')
        results.append({'id':id,'passed':True,'native_render_tested':False})
    archive=ROOT/'creative/signature-finished/Signature-graphics-resources-v1.zip'
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name,digest in manifest['files'].items():
            assert hashlib.sha256(z.read(name)).hexdigest()==digest
    # Measure real rendered pixels, independently of the reported glyph box,
    # including accents and descenders rather than only all-capital labels.
    for label in ('LIVE','Now Playing','gyp jq','ÁÉÍÓÚ — Bogotá','23°C  Madrid'):
        for height in (18,28,44):
            sample=Image.new('RGBA',(400,70))
            box=[9,7,389,7+height]
            f.text(sample,box,label,'white',size=30,center=False)
            x0,y0,r0,b0=sample.getchannel('A').getbbox()
            assert abs((y0+b0-box[1]-box[3])/2)<=.5,(label,height,'raster vertical center')
    report={'passed':True,'styles':results,'reference_sheets_unchanged':True,
      'resource_hashes_checked':len(manifest['files']),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
      'vertical_centers_checked':True,'raster_center_tolerance_px':.5,
      'horizontal_bounds_preserved_for':['upper','news'],'header_plate_centroids_checked':True,
      'scope':'graphic assets, masks, geometry, archive; not OBS runtime or installer'}
    (ROOT/'validation/signature-resource-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS: 11 styles; 1920x100 main, 1248x28 Hype; alpha, shape masks, text bounds, hue, animation layers, source preservation and ZIP hashes.')

if __name__=='__main__':main()
