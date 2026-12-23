import os; os.environ["EMBED_MODEL"]="large.tflite"
import sys; sys.path.insert(0,"scripts")
import numpy as np
from embed import read_bin, fetch
from sinov import embedder
d,e=read_bin("baza/vectors-l.bin"); run=embedder("large.tflite"); S=[]
for k,u,v in [x for x in e if not x[1].endswith("#q")][::110][:40]:
    _,a=fetch(u)
    if a is not None:
        o=np.frombuffer(v,np.int8).astype(np.float32)/127; S.append(float(run(a)@o/np.linalg.norm(o)))
print(f"MODEL 0.10.21 eski vektorlar bilan moslik: {len(S)} rasm, o'rtacha {np.mean(S):.4f}, eng past {min(S):.4f}")
