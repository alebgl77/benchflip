"""Optional byte-pinned verification from original public files, with no network access."""
from pathlib import Path
import argparse, hashlib, json
from audit import check,BLOB,counts,validate
from solve import load

def blob(path, expected):
    raw=Path(path).read_bytes()
    actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    check(actual==expected, 'different upstream Git blob: '+str(path))
    return raw

def swe(path):
    src=json.loads(blob(path,BLOB))
    for name in ['Verified','Multilingual']:
        snapshot=load(name)
        validate(snapshot)
        board=next(x for x in src['leaderboards'] if x['name']==name)
        systems=[r for r in board['results'] if r.get('agent')=='mini-SWE-agent' and
                 r.get('mini-swe-agent_version')==snapshot['version'] and r['date']==snapshot['date'] and
                 r.get('per_instance_details')]
        expected=[dict(name=r['name'],folder=r['folder'],score=r['resolved']) for r in systems]
        check(snapshot['systems']==expected,'cohort drift')
        for i,r in enumerate(systems):
            check('System: Attempts - 1' in r['tags'],'attempts')
            check(set(r['per_instance_details'])==set(snapshot['tickets']),'task mismatch')
            for t,p in snapshot['tickets'].items():
                check(r['per_instance_details'][t]['resolved'] is bool(int(p[i])),'cell mismatch')
        print(name,len(systems)*len(snapshot['tickets']),'boolean results match')

def repeat(folder):
    d=load('repeats')
    grouped={}
    for i,(name,sha) in enumerate(d['files'].items()):
        for line in blob(Path(folder)/name,sha).splitlines():
            r=json.loads(line)
            check(not r['is_missing'] and r['k'] in range(10),'bad outcome')
            rows=grouped.setdefault((r['item_id'],r['domain']),[{} for _ in range(4)])
            check(r['k'] not in rows[i],'duplicate trial')
            rows[i][r['k']]=int(r['is_correct'])
    check(len(grouped)==2000,'item count')
    items=[]
    for (id_,domain),rows in sorted(grouped.items()):
        check(all(len(row)==10 for row in rows),'missing trial')
        first=[sum(row[k] for k in range(5)) for row in rows]
        if set(first)=={0,5}:
            items.append([id_,domain,''.join(str(x//5) for x in first),
                          ''.join(str(sum(row[k] for k in range(5,10))) for row in rows)])
    check(items==d['items'],'repetitions mismatch')
    print('80,000 original responses checked')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('leaderboards_json',type=Path)
    p.add_argument('--repeat-folder',type=Path)
    a=p.parse_args()
    swe(a.leaderboards_json)
    if a.repeat_folder: repeat(a.repeat_folder)
