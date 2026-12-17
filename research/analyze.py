"""Reproduce descriptive tables from the public release. Python 3.9+.
Run python research/analyze.py from a repository checkout.
"""
import argparse
import csv
import gzip
import math
import shutil
import sqlite3
import statistics
import tempfile
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
T = [f'T{i}' for i in range(1,9)]
L = [f'L{i}' for i in range(1,9)]

def read(name, directory=ROOT):
    with (directory/(name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write(out, name, fields, rows):
    with (out/(name+'.csv')).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(fields.split())
        w.writerows(rows)

def pct(n, d):
    return round(100*n/d, 6) if d else ''

def js(a, b):
    """Jensen-Shannon divergence, bits. Distance is its square root."""
    def dist(vec):
        return [x/sum(vec) for x in vec]
    p,q = dist(a), dist(b)
    return sum(v*math.log2(2*v/(x+y))/2 for x,y in zip(p,q) for v in (x,y) if v)

def summarize(out, data):
    bases = {r['platform']:r for r in read('platform_bases')}
    cases = {r['case_key']:r for r in read('cases')}
    edges = read('case_comment_links')
    labels = read('case_discussion_points')
    weights = read('stm_weights')
    assert len(cases)==len(weights)==1297 and len(edges)==1809
    assert len({r['comment_key'] for r in edges})==1719
    assert len({r['case_key'] for r in edges})==101
    assert len({r['link_key'] for r in edges})==1809
    assert len(labels)==2481 and {r['link_key'] for r in labels}=={r['link_key'] for r in edges}
    assert Counter(r['review_tier'] for r in edges)=={'manual_review':297,'thread_candidate':1332,'broad_candidate':180}
    assert len({r['case_key'] for r in weights})==1297
    assert all(cases[e['case_key']][k]==e[k] for e in edges for k in ('legal_primary','stm_primary'))
    assert sum(int(r['source_rows']) for r in bases.values())==2094788
    assert len(read('policy_index'))==21 and len(read('governance_index'))==553
    totals=Counter()
    for r in read('monthly_source_counts'):
        totals[r['platform']]+=int(r['source_rows'])
    assert totals=={p:int(b['source_rows']) for p,b in bases.items()}
    assert len(read('classification'))==16
    assert sum(bool(c['legal_secondary']) for c in cases.values())==40
    maxima=[]
    for w in weights:
        a=[float(w[t]) for t in T]
        assert all(0<=x<=1 for x in a) and abs(sum(a)-1)<1e-9
        assert T[a.index(max(a))]==cases[w['case_key']]['stm_primary']
        maxima.append(max(a))
    counts=[(u,sum(x<u for x in maxima)) for u in (.5,.6,.8)]
    assert [n for _,n in counts]==[168,277,554]
    write(out,'weight_thresholds','threshold count_below',counts)
    bags=read('stm_counts')
    assert {r['case_key'] for r in bags}==set(cases)
    assert len({r['token'] for r in bags})==1388 and all(int(r['frequency'])>0 for r in bags)
    model = read('stm_model_comparison')
    scores=[0.]*len(model)
    for col in ['mean_coherence','mean_exclusivity']:
        v=[float(r[col]) for r in model]
        scores=[s+(x-statistics.mean(v))/statistics.stdev(v) for x,s in zip(v,scores)]
    assert all(abs(x-float(r['combined_score']))<1e-8 for r,x in zip(model,scores))
    write(out,'model_comparison','K combined_score selected_for_rings',
          [(r['K'],x,int(r['K']=='8')) for r,x in zip(model,scores)])
    cross=Counter((r['legal_primary'],r['stm_primary']) for r in cases.values())
    write(out,'case_crosswalk','legal '+ ' '.join(T),[[l]+[cross[l,t] for t in T] for l in L])
    write(out,'legal_coding','legal primary primary_and_secondary primary_only secondary',
          [(l,sum(r['legal_primary']==l for r in cases.values()),
              sum(r['legal_primary']==l and bool(r['legal_secondary']) for r in cases.values()),
              sum(r['legal_primary']==l and not r['legal_secondary'] for r in cases.values()),
              sum(r['legal_secondary']==l for r in cases.values())) for l in L])
    eidx={r['link_key']:r for r in edges}
    point_counts=Counter((eidx[r['link_key']]['stm_primary'],r['point'],r['tone'],r['stance']) for r in labels)
    write(out,'case_point_breakdown','topic point tone stance annotations',
          [(*k,v) for k,v in sorted(point_counts.items())])
    reviewed=Counter(r['case_key'] for r in edges if r['review_tier']=='manual_review')
    all_links=Counter(r['case_key'] for r in edges)
    write(out,'case_coverage','case_key links reviewed',
          [(k,all_links[k],reviewed[k]) for k in cases])
    outer=Counter()
    for r in read('legal_by_platform'):
        outer[r['platform'],r['legal_category']]+=int(r['legal_links'])
    assert sum(outer.values())==1642171
    assert data.execute('pragma integrity_check').fetchone()==('ok',)
    assert not data.execute('pragma foreign_key_check').fetchall()
    assert data.execute('select count(*) from records').fetchone()[0]==259226
    assert data.execute('select count(*), count(stance) from links').fetchone()==(345373,156523)
    assert data.execute('select count(*) from points where is_named=1').fetchone()[0]==135
    assert not data.execute('select 1 from annotations group by record_id,topic_id having count(*)>1 limit 1').fetchone()
    pl=dict(data.execute('select platform,count(*) from records group by platform'))
    topic=Counter()
    detail=defaultdict(Counter)
    for p,t,j,name,named,s,n in data.execute('''select platform,topic_id,point_id,point,is_named,stance,count(*)
        from annotations group by platform,topic_id,point_id,point,is_named,stance'''):
        topic[p,t]+=n
        for group in (p,bases[p]['platform_group'],'All'):
            for point in [(j,name,named),(0,'All points',None)]:
                detail[(group,t,*point)][s]+=n
    for p,b in bases.items():
        assert pl[p]==int(b['candidates'])
        assert sum(topic[p,t] for t in T)==int(b['topic_links'])
        assert sum(outer[p,l] for l in L)==int(b['legal_links'])
    rings=[]
    for scheme,codes,field,values in [('Legal',L,'legal_primary',outer),('STM',T,'stm_primary',topic)]:
        for k in codes:
            n=sum(r[field]==k for r in cases.values())
            freq=Counter(e['case_key'] for e in edges if e[field]==k)
            m=sum(freq.values())
            z=sum(values[p,k] for p in bases)
            rings.append([scheme,k,n,pct(n,len(cases)),len(freq),pct(len(freq),n),m,pct(m,len(edges)),
                          pct(max(freq.values(),default=0),m),z,pct(z,sum(values.values()))])
    write(out,'rings','scheme code cases cases_pct linked_cases coverage_pct case_links links_pct top_case_pct outer_links outer_pct',rings)
    write(out,'platform_topics','platform topic links topic_mix_pct per_source_pct',
          [(p,t,topic[p,t],pct(topic[p,t],int(b['topic_links'])),pct(topic[p,t],int(b['source_rows']))) for p,b in bases.items() for t in T])
    write(out,'platform_legal','platform legal links per_source_pct',
          [(p,k,outer[p,k],pct(outer[p,k],int(b['source_rows']))) for p,b in bases.items() for k in L])
    shares=[]
    for (g,t,j,name,named),v in sorted(detail.items()):
        n=sum(v.values())
        base=sum(detail[g,t,0,'All points',None].values())
        scored=n-v[None]
        scores=[v[k] for k in ('Positive','Negative','Neutral')]
        shares.append([g,t,j,name,named,n,pct(n,base),scored,*scores,*[pct(x,scored) for x in scores]])
    write(out,'stance','scope topic point_id point named links share_pct scored positive negative neutral positive_pct negative_pct neutral_pct',shares)
    groups=['English-world','Chinese-world']
    group_rows=[]
    for g in groups:
        members=[p for p in bases if bases[p]['platform_group']==g]
        base=sum(int(bases[p]['source_rows']) for p in members)
        for t in T:
            n=sum(topic[p,t] for p in members)
            group_rows.append([g,t,n,base,pct(n,base),701459,pct(n,701459)])
    write(out,'group_comparison','group topic links group_base within_group_pct reference_base figure5_index',group_rows)
    cues=read('legal_cues_snapshot')
    assert len({(r['topic_id'],r['legal_category']) for r in cues})==64
    write(out,'figure6','topic legal matched topic_rows pct',
          [(r['topic_id'],r['legal_category'],r['cue_matches'],r['topic_rows'],pct(int(r['cue_matches']),int(r['topic_rows']))) for r in cues])
    write(out,'institutional_inventory','index region count',
          [(k,g,n) for k in ('policy_index','governance_index') for g,n in sorted(Counter(r['region'] for r in read(k)).items())])
    vectors = {p:[topic[p,t] for t in T] for p in bases}
    write(out,'exploratory_stm8_js','platform_a platform_b divergence_bits distance',
          [(a,b,js(vectors[a],vectors[b]),math.sqrt(js(vectors[a],vectors[b]))) for a,b in combinations(bases,2)])
    print('Checked 1,297 cases, 1,809 case links, 259,226 records, 345,373 topic links and 574 institutional entries.')
    print('Results in',out)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=Path('results'))
    ap.add_argument('--db',type=Path,default=ROOT.parent/'layer3.sqlite.gz')
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        path=args.db.resolve()
        if path.suffix=='.gz':
            path=Path(folder)/'input.sqlite'
            with gzip.open(args.db,'rb') as src, path.open('wb') as dest:
                shutil.copyfileobj(src,dest)
        db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
        try:
            summarize(args.out,db)
        finally:
            db.close()

if __name__=='__main__':
    main()

