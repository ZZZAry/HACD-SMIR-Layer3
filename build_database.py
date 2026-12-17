"""Rebuild the Layer 3 public SQLite database from the four static map files.
Python 3.9+, standard library only. No private files or network access required.
"""
from base64 import b64decode
from collections import Counter
from pathlib import Path
import gzip
import json
import math
import sqlite3
import struct
import tempfile

ROOT = Path(__file__).resolve().parent
STANCES = (None, 'Positive', 'Negative', 'Neutral')
KINDS = ('Comment', 'Timed comment', 'Featured comment')


def read(name, key):
    data = (ROOT / name).read_text(encoding='utf-8').strip()
    prefix = 'window.' + key + '='
    if not data.startswith(prefix) or not data.endswith(';'):
        raise ValueError('Unexpected data wrapper in ' + name)
    return json.loads(data[len(prefix):-1])


def rid(i):
    return f'R{i+1:06d}'


def build(db):
    meta = read('metadata.js', 'releaseMetadata')
    encoded = read('records.js', 'fullMapIndex')
    data = {k: b64decode(encoded[k], validate=True) for k in
            ('platform', 'ref', 'recordType', 'point', 'stance', 'offset', 'evidence')}
    positions = b64decode(read('positions.js', 'fullMapPositions'), validate=True)
    graph = read('threads.js', 'layer3Threads')
    n = meta['num']
    offsets = struct.unpack(f'<{n+1}I', data['offset'])
    assert not offsets[0] and all(a < b for a, b in zip(offsets, offsets[1:]))
    assert n == len(data['platform']) == len(data['ref']) == len(data['recordType']) == graph['size']
    assert len(positions) == 16*n
    assert len(data['point']) == len(data['stance']) == len(data['evidence']) == offsets[-1]
    assert set(data['ref']) == {0, 1}
    assert sum(data['ref']) == 3345
    assert n == 259226 and offsets[-1] == 345373
    assert len(meta['topics']) == 8 and sum(not x[2] for x in meta['labels']) == 135

    db.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE topics(topic_id TEXT PRIMARY KEY, topic TEXT NOT NULL);
        CREATE TABLE points(point_id INTEGER PRIMARY KEY, topic_id TEXT NOT NULL REFERENCES topics,
                            point TEXT NOT NULL, is_named INTEGER NOT NULL CHECK(is_named IN (0,1)));
        CREATE TABLE sources(source_id TEXT PRIMARY KEY, platform TEXT NOT NULL, source_type TEXT NOT NULL);
        CREATE TABLE records(record_id TEXT PRIMARY KEY, platform TEXT NOT NULL,
                             record_type TEXT NOT NULL, x REAL NOT NULL, y REAL NOT NULL,
                             is_reference INTEGER NOT NULL CHECK(is_reference IN (0,1)),
                             source_id TEXT REFERENCES sources,
                             parent_id TEXT REFERENCES records DEFERRABLE INITIALLY DEFERRED,
                             external_parent INTEGER NOT NULL CHECK(external_parent IN (0,1)));
        CREATE TABLE links(record_id TEXT NOT NULL REFERENCES records,
                           point_id INTEGER NOT NULL REFERENCES points,
                           stance TEXT CHECK(stance IN ('Positive','Negative','Neutral')),
                           evidence TEXT NOT NULL, PRIMARY KEY(record_id,point_id)) WITHOUT ROWID;
        CREATE TABLE sample_ranks(record_id TEXT PRIMARY KEY REFERENCES records,
                                  platform_rank INTEGER NOT NULL, metric TEXT NOT NULL);
        CREATE TABLE sample_reviews(record_id TEXT NOT NULL REFERENCES records, stance TEXT NOT NULL);
        CREATE VIEW annotations AS
        SELECT r.record_id,r.platform,r.record_type,t.topic_id,t.topic,p.point_id,
               p.point,p.is_named,l.stance,l.evidence
        FROM records r JOIN links l USING(record_id)
        JOIN points p USING(point_id) JOIN topics t USING(topic_id);
    """)
    platforms = meta['platforms']
    db.executemany('INSERT INTO topics VALUES (?,?)',
                   [(f'T{k+1}', title) for k, title in enumerate(meta['topics'])])
    db.executemany('INSERT INTO points VALUES (?,?,?,?)',
                   [(j+1, f'T{k+1}', name, int(not other))
                    for j, (k,name,other) in enumerate(meta['labels'])])
    groups = [None]*n
    for p, key, kind, ids in graph['threads']:
        db.execute('INSERT INTO sources VALUES (?,?,?)', (key,platforms[p],kind))
        for i in ids:
            assert groups[i] is None and p == data['platform'][i]
            groups[i] = key

    def records():
        for i,(x,y) in enumerate(struct.iter_unpack('<dd', positions)):
            assert math.isfinite(x) and math.isfinite(y)
            parent = graph['parents'].get(str(i))
            external = int(str(i) in graph['parents'] and parent is None)
            if parent is not None:
                assert 0 <= parent < n and data['platform'][parent] == data['platform'][i]
            yield (rid(i), platforms[data['platform'][i]], KINDS[data['recordType'][i]],
                   x,y,data['ref'][i],groups[i],None if parent is None else rid(parent),external)

    db.executemany('INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?)',records())
    counts = Counter()
    def links():
        for i, p in enumerate(data['platform']):
            for a in range(offsets[i],offsets[i+1]):
                j, s = data['point'][a], data['stance'][a]
                counts[p,j,s] += 1
                yield (rid(i), j+1, STANCES[s], meta['evidence'][data['evidence'][a]])

    db.executemany('INSERT INTO links VALUES (?,?,?,?)',links())
    # Reproduce every platform × point total and its three stance counts.
    assert len({(row[1], row[2]) for row in meta['stat']}) == len(platforms)*len(meta['labels'])
    for t,p,j,total,_,_,_,pos,neg,neu in meta['stat']:
        assert t == meta['labels'][j][0]
        actual = [counts[p,j,s] for s in range(4)]
        assert sum(actual) == total and actual[1:] == [pos,neg,neu], (p,j,actual,total,pos,neg,neu)
    for p, items in enumerate(graph['top']):
        assert len(items) == 10
        for rank, i in enumerate(items,1):
            assert p == data['platform'][i]
            db.execute('INSERT INTO sample_ranks VALUES (?,?,?)', (rid(i),rank,graph['metrics'][p]))
    for i, rows in graph['reviews'].items():
        for r in rows:
            assert r['stance'] in STANCES[1:]
            db.execute('INSERT INTO sample_reviews VALUES (?,?)', (rid(int(i)),r['stance']))
    db.commit()
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    print('Verified all',len(meta['stat']),'platform/label combinations, including residual labels.')
    for r in db.execute("""SELECT platform, COUNT(DISTINCT record_id), COUNT(*), COUNT(stance)
                           FROM annotations GROUP BY platform ORDER BY platform"""):
        print(*r)
    print('Overview records with stance:',db.execute("""SELECT count(*) FROM
        (SELECT record_id FROM links WHERE stance IS NOT NULL UNION SELECT record_id FROM sample_reviews)
        """).fetchone()[0])


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'layer3.sqlite'
        conn = sqlite3.connect(str(path))
        try:
            build(conn)
        finally:
            conn.close()
        out = ROOT/'layer3.sqlite.gz'
        out.write_bytes(gzip.compress(path.read_bytes(),compresslevel=6,mtime=0))
        print('Saved',out.name,out.stat().st_size,'bytes')
