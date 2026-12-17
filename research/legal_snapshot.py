"""Recalculate the early heatmap from a privately held six-platform snapshot.
Accepts UTF-8 CSV. Writes counts only. Inputs are never transmitted.
"""
import csv
import json
import sys
import re
from collections import Counter
from pathlib import Path
from analyze import read,write,ROOT,L,T

def main():
    source=Path(sys.argv[1])
    out=Path(sys.argv[2])
    out.mkdir(parents=True,exist_ok=True)
    csv.field_size_limit(100_000_000)
    lookup={r['label_zh']:r['code'] for r in read('classification') if r['scheme']=='STM'}
    rules=json.loads((ROOT/'screening_rules.json').read_text(encoding='utf8'))
    patterns={k:re.compile(rules[k][0],re.I) for k in L}
    total,hit=Counter(),Counter()
    with source.open(encoding='utf-8-sig',newline='') as stream:
        for r in csv.DictReader(stream):
            if '命中STM主题' in r:
                topics={lookup[t] for t in r['命中STM主题'].split(' | ') if t in lookup}
                text=r['评论原文']+'\n'+r['父帖或视频标题']
            else:
                topics=set(r['topics'].split('|'))
                text=r['body']+'\n'+r['context']
            if not topics.issubset(T): raise ValueError('Unknown topic')
            matches=[k for k in L if patterns[k].search(text)]
            total.update(topics)
            hit.update((t,k) for t in topics for k in matches)
    vals=[[t,k,hit[t,k],total[t]] for t in T for k in L]
    write(out,'recomputed_cues','topic_id legal_category cue_matches topic_rows',vals)
    expected=read('legal_cues_snapshot')
    print('Matches archived totals:',read('recomputed_cues',out)==expected)
if __name__=='__main__': main()
