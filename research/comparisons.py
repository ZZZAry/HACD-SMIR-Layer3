"""Platform comparisons. Optional input counts and ITS panels must be provided by the researcher.
The default checks figure readouts only. No attempt to infer exact counts from rounded shares.
"""
from pathlib import Path
from itertools import combinations
import argparse
import csv
import math
from analyze import read, write, js

def diagnostics(out):
    m=read('reported_macro_topics')
    data=read('reported_pairwise')
    assert len(m)==11 and len(data)==6 and len(read('reported_its'))==18
    rows=[]
    for r in data:
        p,q=r['platform_a'],r['platform_b']
        a=[float(x[p+'_pct']) for x in m]
        b=[float(x[q+'_pct']) for x in m]
        v=js(a,b)
        rows.append((p,q,r['displayed_value'],sum(a),sum(b),v,math.sqrt(v)))
    write(out,'rounded_input_check','a b figure8 figure7_sum_a figure7_sum_b js_bits_from_rounded distance_from_rounded',rows)

def compare(path,out):
    from collections import Counter
    v=Counter()
    with path.open(encoding='utf-8-sig') as h:
        for r in csv.DictReader(h):
            n=int(r['count'])
            if n<0: raise ValueError('Negative count')
            v[r['platform'],r['topic']]+=n
    topics=sorted({t for p,t in v})
    by={p:[v[p,t] for t in topics] for p in sorted({p for p,t in v})}
    write(out,'pairwise','a b js_bits distance',[(p,q,js(by[p],by[q]),math.sqrt(js(by[p],by[q]))) for p,q in combinations(by,2)])
    def pool(platforms):
        a=[sum(by[p][i] for p in platforms if p in by) for i in range(len(topics))]
        if sum(a)<=0: raise ValueError('Supply nonempty groups')
        return [x/sum(a) for x in a]
    zh=pool(['Zhihu','Weibo','Bilibili'])
    en=pool(['Reddit','YouTube','Hacker News'])
    write(out,'lift','topic zh_share en_share zh_over_en',[(t,a,b,a/b if b else '') for t,a,b in zip(topics,zh,en)])

def time_series(path,events,out,window):
    """Optional illustrative specification. This does not recover the paper's original ITS panel."""
    import numpy as np
    import pandas as pd
    import statsmodels.api as sm
    d=pd.read_csv(path)
    d['month']=pd.PeriodIndex(d.month,freq='M')
    if d.duplicated(['platform','month']).any() or d.volume.lt(0).any():
        raise ValueError('Expect one nonnegative count per platform-month')
    est=[];diag=[];leads=[];corr=[]
    for ev in pd.read_csv(events).itertuples():
        label,p=ev.event,ev.platform
        m=pd.Period(ev.month,freq='M')
        y=d.loc[d.platform==p].set_index('month').sort_index().reindex(pd.period_range(m-window,m+window,freq='M'))
        if y.volume.isna().any(): raise ValueError(f'Incomplete months for {p} / {label}')
        x=np.arange(-window,window+1)
        a=(x>=0).astype(float)
        b=np.log1p(y.volume.to_numpy())
        model=sm.OLS(b,np.column_stack((np.ones(len(x)),x,a,x*a))).fit(cov_type='HAC',cov_kwds={'maxlags':3})
        est.append([p,label,str(m),len(x),model.params[2],model.bse[2],*model.conf_int()[2],model.pvalues[2]])
        for j,t in enumerate(x):
            diag.append([p,label,t,model.resid[j],model.fittedvalues[j],model.params[0]+t*model.params[1]])
        # Local deviations relative to a trend estimated with the outer months.
        ks=[i for i in range(-5,6) if i!=-1]
        z=np.column_stack([np.ones(len(x)),x]+[(x==j).astype(float) for j in ks])
        f=sm.OLS(b,z).fit(cov_type='HAC',cov_kwds={'maxlags':3})
        for i,k in enumerate(ks,2):
            leads.append([p,label,k,f.params[i],*f.conf_int()[i]])
        if 'news' in y and not y.news.isna().any():
            for lag in range(-6,7):
                corr.append([p,label,lag,y.news.shift(lag).corr(y.volume)])
    write(out,'its_sensitivity','platform event month n log1p_change se low high p',est)
    write(out,'its_residuals','platform event relative_month residual fitted baseline',diag)
    write(out,'event_deviations','platform event relative_month departure low high',leads)
    write(out,'cross_correlation','platform event news_lead_months correlation',corr)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for k in ('counts','panel','events'):
        parser.add_argument('--'+k,type=Path)
    parser.add_argument('--out',type=Path,default=Path('results'))
    parser.add_argument('--window',type=int,default=12)
    a=parser.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    diagnostics(a.out)
    if a.counts: compare(a.counts,a.out)
    if a.panel or a.events:
        if not (a.panel and a.events and a.window>=8):
            parser.error('Need --panel, --events and a window of at least 8')
        time_series(a.panel,a.events,a.out,a.window)

