"""Recompute headline metrics and corrected sign tests from published seed totals."""
import csv,math,itertools
from pathlib import Path
def read(n):
    with open(Path('data',n+'.csv'),newline='') as f:return list(csv.DictReader(f))
def same(x,y):
    if not math.isclose(float(x),float(y),rel_tol=1e-8,abs_tol=1e-10):raise ValueError((x,y))
def check():
    src=read('by_seed')
    assert len(src)==468 and len(read('main'))==26
    for site in ('potomac','reference'):
        rows=[r for r in read('main') if r['site']==site];assert len(rows)==13
        loss={}
        for r in rows:
            name=r['policy']
            part=[a for a in src if a['site']==site and a['policy']==name]
            loss[name]={int(a['seed']):float(a['loss']) for a in part}
            assert len(part)==18 and sorted(loss[name])==list(range(701,719))
            def total(key):return sum(float(a[key]) for a in part)
            for k in ['episodes','arrivals','delivered','due','missed','targets','received_windows']:same(total(k),r[k])
            same(total('delivered')/total('arrivals'),r['pdr'])
            same(total('delivered')/total('episodes')/5,r['packets_hr'])
            same(total('missed')/total('due'),r['deadline_miss'])
            same(sum(float(a['loss'])*float(a['targets']) for a in part)/total('targets'),r['loss'])
            same(total('useful_per_window')/total('mean_energy'),r['useful_per_unit'])
            same(sum(float(r[k]) for k in ['pdr','pending_rate','expired_rate','drop_rate']),1)
        pairs=read('pairs_'+site)
        assert len(pairs)==78
        assert {frozenset([r['left'],r['right']]) for r in pairs}=={frozenset(z) for z in itertools.combinations(loss,2)}
        for j,r in enumerate(sorted(pairs,key=lambda a:float(a['p']))):
            x=loss[r['left']];y=loss[r['right']]
            w=sum(x[k]<y[k]-1e-12 for k in x);l=sum(x[k]>y[k]+1e-12 for k in x);n=w+l
            same(w,r['win']);same(l,r['lose']);same(18-n,r['tie'])
            p=min(1,2*sum(math.comb(n,k) for k in range(min(w,l)+1))/2**n)
            same(r['p'],p)
            adj=min(1,max(adj if j else 0,(78-j)*p));same(r['holm'],adj)
        print(site,'13 policies, 78 sign tests verified')
    for row in read('resilience'):same(row['retained_fraction'],float(row['pdr'])/float(row['pdr_at_0']))
    assert [len(read(n)) for n in ('outage','budget','sensors','checkpoints','compute','sensitivity')]==[65,30,36,81,13,9]
    points=read('budget')
    for a in points:
        def dominates(r):
            dx=float(r['mean_energy'])-float(a['mean_energy']);dy=float(r['loss'])-float(a['loss'])
            return (dx< -1e-10 and dy<=1e-10) or (dy< -1e-10 and dx<=1e-10)
        assert (a['pareto']=='True')== (not any(dominates(r) for r in points))
    print('All 30 Pareto classifications and 13 retention ratios verified')
if __name__=='__main__':check()
