"""Optional rebuild of numeric inputs. Argument is the USGS research package root."""
import json, csv, io, gzip, sys
from pathlib import Path
def extract(root, out):
    keys='condition policy seed episode targets missing known energy useful attempts direct dual relay'.split()
    for site in ['reference','potomac']:
        folder=root/'verified_replay'/site
        rows=json.loads((folder/'replay.json').read_text())['results']
        bounds={ (r['condition'],int(r['seed']),int(r['episode'])):r for r in csv.DictReader((folder/'bound_traces.csv').open()) }
        buf=io.StringIO()
        w=csv.writer(buf,lineterminator='\n')
        w.writerow(keys+['bound'])
        for x in rows:
            b=bounds[x['condition'],x['seed'],x['episode']]
            assert b['start']==x['start'] and b['trace']==x['trace']
            assert abs(x['loss']-x['known']-x['missing'])<1e-8
            w.writerow([x[k] for k in keys]+[b['bound']])
        (out/(site+'.csv.gz')).write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))
if __name__=='__main__': extract(Path(sys.argv[1]),Path(__file__).resolve().parent)
