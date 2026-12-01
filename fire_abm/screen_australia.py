"""No-fire-only parameter screen; choose first complete coexistence condition."""
import argparse,itertools,json
from pathlib import Path
from .australia import execute

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 c=json.loads((Path(__file__).parent/'config_australia.json').read_text());rows=[]
 for gain,capture in itertools.product([4,8,12],[.05,.1]):
  for web in [False,True]:
   for seed in [301,602]:
    cfg=c|{'food_gain':[gain]*4+[30]*3,'capture_prob':capture}
    z=execute(cfg,seed,web,False)[0]
    r={'herb_gain':gain,'capture':capture,'web':web,'seed':seed,'coexist':bool((z[1300:,:7]>0).all()),'end':z[-1,:7].tolist()}
    rows.append(r);print(r,flush=True)
 out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(rows,indent=2))
if __name__=='__main__':main()
