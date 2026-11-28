import sys
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sx import parse, find, find1
def load(path):
    t = parse(open(path, encoding='utf-8').read())
    comps = {}
    for c in find(find1(t, 'components'), 'comp'):
        ref = find1(c, 'ref')[1]
        comps[ref] = dict(value=find1(c, 'value')[1], fp=find1(c, 'footprint')[1] if find1(c,'footprint') else '',
                          tstamp=find1(c, 'tstamps')[1] if find1(c,'tstamps') else '',
                          props={find1(p,'name')[1]: (find1(p,'value')[1] if find1(p,'value') else '') for p in find(c,'property')})
    nets = {}
    for n in find(find1(t, 'nets'), 'net'):
        name = find1(n, 'name')[1]
        nets[name] = [(find1(x, 'ref')[1], find1(x, 'pin')[1]) for x in find(n, 'node')]
    return comps, nets
if __name__ == '__main__':
    c, n = load(sys.argv[1])
    print(len(c), len(n))
    fps = {}
    for r, v in c.items(): fps.setdefault(v['fp'], []).append(r)
    for f, rs in sorted(fps.items()): print(f, rs)
    print(list(c.values())[0])
