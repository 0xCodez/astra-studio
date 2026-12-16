"""Frame cadence and exposure tests on the decoded delivery file, not its source."""
from pathlib import Path
import hashlib, json, subprocess, numpy as np
delivery=Path(__file__).resolve().parents[3]/'renders/great-hall-ny/delivery'
sample=(270,480)
ffmpeg=['ffmpeg','-loglevel','error','-xerror','-i',str(delivery/'master.mp4'),'-an',
        '-vf','scale=480:270:flags=area:out_range=full,format=gray','-f','rawvideo','-']
decoder=subprocess.Popen(ffmpeg,stdout=subprocess.PIPE)
lumas,changes,edges,digests,white=[],[],[],set(),[]
previous=None
while True:
    raw=decoder.stdout.read(np.prod(sample))
    if not raw: break
    image=np.frombuffer(raw,np.uint8).reshape(sample)
    digests.add(hashlib.md5(raw).digest())
    if previous is not None:
        changes.append(float(np.abs(image.astype(np.int16)-previous).mean()))
    lumas.append(float(np.mean(image)))
    edges.append([float(side.mean()) for side in [image[0],image[-1],image[:,0],image[:,-1]]])
    white.append(float((image>=254).mean()))
    previous=image
assert decoder.wait()==0
assert len(digests)==len(lumas)==1728
def distribution(row):
    return {name:round(float(np.percentile(row,percentile)),5) for name,percentile in
             [('min',0),('p01',1),('median',50),('p99',99),('max',100)]}
report=dict(sample='480x270 full-range luma',unique=len(digests),duration=len(lumas)/48,
            frameDifference=distribution(changes),luma=distribution(lumas),edgeMeansMin=np.min(edges,axis=0).tolist(),
            nearWhiteFraction=distribution(white),largestStepAtFrame=int(np.argmax(changes))+1)
(delivery/'screening.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
