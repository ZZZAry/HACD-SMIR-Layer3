"""Offline reference implementation of the paper's semantic-map methods.
Input NPZ arrays are supplied locally by the researcher. No outbound requests.
No original embeddings, anchor text, macro labels or comment text are distributed.
"""
import argparse
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, label
from scipy.stats import gaussian_kde
from sklearn.manifold import TSNE, trustworthiness
from sklearn.metrics import silhouette_score
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from sklearn.preprocessing import normalize

SEED=20260819

def grid(xy, n):
    a,b=xy.min(0),xy.max(0)
    x,y=np.meshgrid(*[np.linspace(u,v,n) for u,v in zip(a,b)])
    return np.column_stack([x.ravel(),y.ravel()])

def case_map(x,d,n):
    topic,legal=d['topic'],d['legal']
    xy=TSNE(n_components=2,init='pca',perplexity=30,metric='cosine',
            learning_rate='auto',random_state=SEED).fit_transform(x)
    # Reconstructed smoothing and connected-component rule. Preserve any region
    # with an observed anchor of that class. Empty enclaves use the runner-up.
    fit=KNeighborsClassifier(n_neighbors=20,weights='distance').fit(xy,topic)
    g=grid(xy,n)
    z=fit.predict_proba(g).reshape(n,n,-1)
    z=gaussian_filter(z,sigma=(1,1,0))
    areas=z.argmax(2)
    pos=np.rint((xy-xy.min(0))/np.ptp(xy,axis=0)*(n-1)).astype(int)
    for i,t in enumerate(fit.classes_):
        ids,_=label(areas==i)
        gx,gy=pos[topic==t].T
        unsupported=(ids>0) & ~np.isin(ids,ids[gy,gx])
        z[unsupported,i]=-1
    print('Trustworthiness, cosine k=12',trustworthiness(x,xy,n_neighbors=12,metric='cosine'))
    for key,labels in [('STM',topic),('legal',legal)]:
        print(key,'embedding silhouette',silhouette_score(x,labels,metric='cosine'))
    return dict(xy=xy,region=fit.classes_[z.argmax(2)],topic=topic,legal=legal)

def joint_map(x,d,n):
    import umap
    import hdbscan
    v=umap.UMAP(n_neighbors=30,n_components=10,min_dist=0.,metric='cosine',
                random_state=SEED,n_jobs=1).fit_transform(x)
    cluster=hdbscan.HDBSCAN(min_cluster_size=100,min_samples=15,metric='euclidean',
                            cluster_selection_epsilon=.05).fit_predict(v.astype(float))
    xy=umap.UMAP(n_neighbors=25,n_components=2,min_dist=.1,metric='cosine',
                 random_state=SEED,n_jobs=1).fit_transform(v)
    known=d['macro']>0
    tags=d['macro'].copy()
    if not known.all():
        knn=KNeighborsClassifier(n_neighbors=15,metric='cosine').fit(x[known],tags[known])
        tags[~known]=knn.predict(x[~known])
    g=grid(xy,n)
    classes=np.unique(tags)
    density=np.stack([gaussian_kde(xy[tags==k].T)(g.T) for k in classes])
    return dict(xy=xy,cluster=cluster,macro=tags,propagated=~known,group=d['group'],
                region=classes[density.argmax(0)].reshape(n,n))

def interpolate(x,d):
    # Positive cosine weighting is one implementation choice. The archived
    # positions for the live map are already supplied in the Layer 3 database.
    sel=d['reference'].astype(bool)
    xy=np.zeros((len(x),2))
    xy[sel]=d['reference_xy']
    model=NearestNeighbors(n_neighbors=8,metric='cosine').fit(x[sel])
    rest=np.flatnonzero(~sel)
    for j in range(0,len(rest),1024):
        ids=rest[j:j+1024]
        dist,idx=model.kneighbors(x[ids])
        w=np.clip(1-dist,1e-10,None)
        xy[ids]=np.einsum('ij,ijk->ik',w/w.sum(axis=1,keepdims=True),d['reference_xy'][idx])
    return dict(xy=xy)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['cases','joint','interpolate'])
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--grid',type=int)
    args=parser.parse_args()
    d=np.load(args.input,allow_pickle=False)
    x=normalize(d['vectors'].astype('float32'))
    if args.mode=='cases': result=case_map(x,d,args.grid or 700)
    elif args.mode=='joint': result=joint_map(x,d,args.grid or 400)
    else: result=interpolate(x,d)
    np.savez_compressed(args.output,**result)
if __name__=='__main__': main()
