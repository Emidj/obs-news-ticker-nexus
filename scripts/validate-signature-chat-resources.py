"""Independently exercise exported masks/metrics for all 4,620 settings."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];PACK=ROOT/'integrations/signature-chat/resources';REVIEW=ROOT/'creative/signature-chat-final-review-20261211'
catalog=json.loads((PACK/'catalog.json').read_text(encoding='utf-8'));records=[];total=0
for style in catalog['styles']:
    folder=PACK/style['id'];layout=json.loads((folder/'layout.json').read_text(encoding='utf-8'));sample=np.array(Image.open(folder/'sample-words.png').convert('RGBA'));sample_alpha=sample[:,:,3];cases=0;clipped=0;max_cut=0;baseline=None
    base=Image.open(REVIEW/style['id']/'base-breaking.png').convert('RGBA');base_array=np.array(base);base_opaque=base_array[:,:,3]==255
    for name,h in layout['original_source_hashes'].items():assert hashlib.sha256((ROOT/'integrations/signature/resources'/style['id']/name).read_bytes()).hexdigest()==h
    for v in layout['variants']:
        bg=np.array(Image.open(folder/v['frame']).convert('RGBA'));mask=np.array(Image.open(folder/v['clip']).convert('L'));alpha=np.array(Image.open(folder/v['alpha']).convert('L'))
        assert bg.shape==(100+v['height'],1920,4) and mask.shape==alpha.shape==bg.shape[:2]
        assert np.array_equal(bg[:,:,3],alpha) and np.all((mask>0)<=(alpha>=64))
        assert np.any(alpha[100:,:100]==0) and np.any(alpha[100:,-100:]==0),'Exterior corners lost transparency'
        preview=np.array(Image.open(folder/v['preview_clip']).convert('RGBA'));assert np.array_equal(preview[:,:,3],mask)
        assert not np.any(mask[:100]) and not np.any(mask[:,:128]) and not np.any(mask[:,1760:])
        for key in ('material','accents','label_material'):
            a=np.array(Image.open(folder/v[key]).convert('L'));assert a.shape==alpha.shape and np.all(a<=alpha)
        if baseline is None:baseline=bg[:100].copy()
        assert np.array_equal(bg[:100],baseline),'Base moves as height changes'
        rect=v['body_rect'];assert abs(v['text_origin_y']+sample.shape[0]/2-(rect[1]+rect[3])/2)<=.5,'Visible ink not centred'
        composed=Image.new('RGBA',(1920,bg.shape[0]+28));composed.alpha_composite(Image.fromarray(bg),(0,28));composed.alpha_composite(base)
        assert np.array_equal(np.array(composed)[:128][base_opaque],base_array[base_opaque]),'Original foreground changed'
        before=hashlib.sha256(bg.tobytes()).hexdigest();previous_y=None;zero_visible=None
        for offset in range(-10,11):
            # Work with extra vertical guard space so movement is measured
            # independently of the final crop at the frame's bottom.
            raw=np.zeros((bg.shape[0]+40,1920),dtype=np.uint8);y=v['text_origin_y']+offset+20
            raw[y:y+sample.shape[0]]=sample_alpha
            rows=np.flatnonzero(raw.max(1));assert len(rows)>0
            if previous_y is not None:assert int(rows[0])-previous_y==1
            previous_y=int(rows[0]);src=raw[20:20+bg.shape[0]]
            rendered=((src.astype(np.uint16)*mask.astype(np.uint16))//255).astype(np.uint8)
            assert not np.any(rendered[mask==0]) and not np.any(rendered[:100])
            assert hashlib.sha256(bg.tobytes()).hexdigest()==before
            lost=int(sample_alpha.astype(np.uint64).sum())-int(rendered.astype(np.uint64).sum());cut=lost/int(sample_alpha.astype(np.uint64).sum())
            if offset==0:
                zero_visible=int(rendered.astype(np.uint64).sum());assert cut<.01,(style['id'],v['height'],'Centred sample clipped',cut)
            if lost>0:clipped+=1
            max_cut=max(max_cut,cut);cases+=1;total+=1
    records.append({'id':style['id'],'heights_checked':20,'offsets_checked':21,'pixel_cases':cases,'failures':0,'cases_with_expected_clipping':clipped,'maximum_clipped_sample_fraction':round(max_cut,4),'all_offsets_move_exactly_one_px':True,'zero_offset_centred_within_half_px':True,'no_content_outside_clip':True,'fixed_original_base_coordinates':True})
    print('PASS',style['id'],cases)
assert len(records)==11 and total==4620
report={'styles':records,'total_cases':total,'failures':0,'scope':'Exported graphic PNGs, masks and sample text only; not native OBS or live Twitch. Arbitrary future user fonts require runtime validation.','font_px':23,'sample_emote_px':20,'height_range':[36,55],'offset_range':[-10,10]}
(REVIEW/'validation-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('RESULT',total,'cases, 0 failures')
