"""Make compact, print-friendly plots of the public descriptive results.
Usage: python research/figures.py results
"""
from pathlib import Path
from analyze import read,T,L
import sys
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np
from matplotlib.patches import Patch

out=Path(sys.argv[1] if len(sys.argv)>1 else 'results')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'pdf.fonttype':42,
                     'axes.spines.right':False,'axes.spines.top':False})
colors=['#267196','#8458a5','#d86291','#e76853','#dd9531','#a4942d','#459665','#1a948d']
labels={r['code']:r['label_en'] for r in read('classification')}
platforms=[r['platform'] for r in read('platform_bases')]
def save(fig,name):
    fig.savefig(out/(name+'.pdf'),bbox_inches='tight',pad_inches=.25)
    plt.close(fig)

def rings(scheme,keys):
    data=[r for r in read('rings',out) if r['scheme']==scheme]
    fig,ax=plt.subplots(figsize=(12.2,6.4))
    fig.subplots_adjust(left=.02,right=.5,bottom=.1,top=.9)
    fig.text(.04,.95,'Three layers by '+('event topic' if scheme=='STM' else 'legal category'),
             fontsize=17,weight='bold')
    for radius,field in [(1,'outer_links'),(.72,'case_links'),(.44,'cases')]:
        ax.pie([int(r[field]) for r in data],radius=radius,startangle=90,counterclock=False,
               colors=colors,wedgeprops={'width':.28 if radius>.5 else .44,'edgecolor':'white','linewidth':.9})
    ax.set_aspect('equal')
    for x,t in [(.52,'Category'),(.815,'Cases'),(.89,'Case links'),(.98,'Outer links')]:
        fig.text(x,.83,t,ha='left' if x==.52 else 'right',size=10,weight='bold')
    for i,r in enumerate(data):
        y=.76-.077*i
        fig.text(.5,y,'■',color=colors[i],fontsize=14)
        fig.text(.52,y,keys[i]+'  '+labels[keys[i]].replace('Administrative management and regulation','Administrative and regulatory').replace('Intellectual property and competition','IP and competition').replace('Judicial procedure and litigation integrity','Judicial procedure and integrity').replace('Public welfare, healthcare and evaluation rules','Welfare, health and evaluation').replace('Platform recommendations, chat and mental health','Recommendations, chat and mental health').replace('Investment, commercial promotion and regulation','Investment and regulation').replace('AI face-swapping and civil rights disputes','AI face-swapping and civil rights'),size=9)
        for x,k in [(.815,'cases'),(.89,'case_links'),(.98,'outer_links')]:
            fig.text(x,y,format(int(r[k]),','),ha='right')
    fig.text(.52,.11,'Inside out   /   Cases, case–comment links, broader discussion links',color='#415c6a')
    fig.text(.52,.065,'Each ring has its own denominator. Outer categories can overlap.',color='#415c6a')
    save(fig,'rings_'+scheme.lower())

def matrix(data,cols,rows,name,title,percent=False):
    x=np.asarray(data)
    fig,ax=plt.subplots(figsize=(9.5,6),layout='constrained')
    ax.imshow(x,cmap='Blues',aspect='auto',vmin=0)
    ax.set_xticks(range(len(cols)),cols)
    ax.set_yticks(range(len(rows)),rows)
    ax.set_title(title,fontsize=14,loc='left',pad=14)
    for (i,j),v in np.ndenumerate(x):
        ax.text(j,i,f'{v:.1f}%' if percent else str(int(v)),ha='center',va='center',
                color='white' if v>x.max()*.6 else '#132839',size=9)
    ax.tick_params(length=0,pad=8)
    for s in ax.spines.values(): s.set_visible(False)
    save(fig,name)

def main():
    rings('Legal',L)
    rings('STM',T)
    cross=read('case_crosswalk',out)
    matrix([[int(r[t]) for t in T] for r in cross],T,L,'case_crosswalk','Case records by primary legal category and leading topic')
    d={(r['topic'],r['legal']):float(r['pct']) for r in read('figure6',out)}
    matrix([[d[t,l] for l in L] for t in T],L,T,'legal_cues','Legal cues within each topic · earlier 271,474-row retrieval',True)
    p={(r['platform'],r['topic']):float(r['topic_mix_pct']) for r in read('platform_topics',out)}
    fig,ax=plt.subplots(figsize=(11.5,5.2))
    bottom=np.zeros(len(platforms))
    for t,c in zip(T,colors):
        vals=[p[x,t] for x in platforms]
        ax.bar(platforms,vals,bottom=bottom,color=c,width=.7,label=t+'  '+labels[t])
        bottom+=vals
    ax.set_ylim(0,100)
    ax.set_ylabel('Share of platform topic links (%)')
    ax.set_title('Eight event topics within platforms',loc='left',pad=14)
    ax.legend(loc='center left',bbox_to_anchor=(1,0.5),frameon=False,fontsize=9)
    fig.autofmt_xdate(rotation=20)
    save(fig,'platform_composition')
    d=read('group_comparison',out)
    fig,ax=plt.subplots(figsize=(10.5,5.3))
    for i,(g,c) in enumerate(zip(['English-world','Chinese-world'],['#287598','#ce6847'])):
        v=[float(r['figure5_index']) for r in d if r['group']==g]
        ax.barh(np.arange(8)+i*.38,v,height=.35,label=g,color=c)
    ax.set_yticks(np.arange(8)+.19,[labels[t] for t in T])
    ax.invert_yaxis()
    ax.set_xlabel('Index · 100 × group topic links / 701,459')
    ax.legend(frameon=False,loc='lower right')
    save(fig,'group_indices')
    r=[a for a in read('stance',out) if a['scope']=='All' and a['point_id']=='0']
    fig,ax=plt.subplots(figsize=(9,5.6))
    offset=np.zeros(8)
    for j,c in zip(['negative','neutral','positive'],['#c15a3e','#86a0b1','#138070']):
        v=np.array([float(a[j+'_pct']) for a in r])
        ax.barh(T,v,left=offset,label=j.title(),color=c,height=.66)
        for i,x in enumerate(v):
            if x>=6: ax.text(offset[i]+x/2,i,f'{x:.1f}',ha='center',va='center',color='white' if j!='neutral' else '#142537',fontsize=9)
        offset+=v
    ax.invert_yaxis()
    ax.set_xlim(0,100)
    ax.set_xlabel('Share of scored links within each event topic (%)')
    ax.legend(ncol=3,loc='lower left',bbox_to_anchor=(0,1),frameon=False)
    save(fig,'stance')
if __name__=='__main__':
    main()
