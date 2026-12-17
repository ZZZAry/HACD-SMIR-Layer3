"""Count source records by observed month. No text or identifiers leave memory.
Optional private-input utility. Pass a folder with six CSV files named for platforms.
"""
import csv
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import sys

FIELDS = {'Reddit':'created_utc', 'YouTube':'publish_time', 'Hacker News':'publish_time',
          'Zhihu':'created', 'Weibo':'created_at', 'Bilibili':'ctime'}

def month(p, s):
    try:
        s = s.strip()
        if p in ('Bilibili','Reddit') and re.fullmatch(r'\d+(?:\.\d+)?',s):
            return datetime.fromtimestamp(float(s), timezone.utc).strftime('%Y-%m')
        if p=='Weibo' and not s[:4].isdigit():
            return datetime.strptime(s,'%a %b %d %H:%M:%S %z %Y').strftime('%Y-%m')
        if re.match(r'^(19|20)\d\d[-/]\d{1,2}[-/]', s):
            y,m = re.split('[-/]',s)[:2]
            return datetime(int(y),int(m),1).strftime('%Y-%m')
    except (ValueError,OverflowError,OSError):
        pass
    return 'undated'

def aggregate(paths, out):
    csv.field_size_limit(100_000_000)
    with out.open('w',encoding='utf8',newline='') as h:
        w=csv.writer(h)
        w.writerow(['platform','month','source_rows'])
        for p,k in FIELDS.items():
            with paths[p].open(encoding='utf-8-sig',newline='') as src:
                c=Counter(month(p,r[k] or '') for r in csv.DictReader(line.replace('\0','') for line in src))
            # The source inventory contains a separate retained set of 514,616
            # timed comments. Playback offsets cannot supply a calendar month.
            if p=='Bilibili':
                c['undated_danmaku']=514616
            print(p,sum(c.values()),len(c),sorted(c)[:2],sorted(c)[-3:],c['undated'],flush=True)
            w.writerows((p,m,n) for m,n in sorted(c.items()))
if __name__=='__main__':
    folder=Path(sys.argv[1])
    aggregate({p:folder/(p+'.csv') for p in FIELDS},Path(sys.argv[2]))

