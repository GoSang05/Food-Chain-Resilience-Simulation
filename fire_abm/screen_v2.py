"""Reproduce the no-fire-only version2 parameter screen. No treatment outcomes used."""
import argparse,json,itertools
from pathlib import Path
from .revise import execute

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 c=json.loads((Path(__file__).parent/'config_v2.json').read_text());rows=[]
 for birth,capture in itertools.product([.005,.01],[.1,.2]):
  for web in [False,True]:
   for seed in [101,202]:
    cfg=c|{'birth_prob':[.04,.04,birth,birth],'capture_prob':capture}
    z=execute(cfg,seed,web,False)[0]
    r={'predator_birth':birth,'capture':capture,'web':web,'seed':seed,'coexist':bool((z[1300:,:4]>0).all()),'end':z[-1,:4].tolist()}
    rows.append(r);print(r,flush=True)
 Path(a.output).write_text(json.dumps(rows,indent=2))
if __name__=='__main__':main()
