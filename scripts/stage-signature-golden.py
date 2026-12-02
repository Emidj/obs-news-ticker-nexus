"""Prepare expected premultiplied bytes from reviewed resources, never captures."""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('style');args=parser.parse_args()
source=root/'integrations/signature/resources'/args.style/'main.png'
p=np.asarray(Image.open(source).convert('RGBA')).copy()
p[:,:,:3]=np.rint(p[:,:,:3].astype(float)*p[:,:,3:4]/255).astype(np.uint8)
(root/'validation'/f'signature-golden-{args.style}.rgba').write_bytes(p.tobytes())
