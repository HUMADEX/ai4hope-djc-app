"""Count WARC records and distinct target URIs without retaining bodies or URLs."""
import argparse
from collections import Counter
import gzip
from pathlib import Path
from common import json_out

def inspect(path):
    counts=Counter()
    targets=set()
    non_2xx=0
    with gzip.open(path,'rb') as stream:
        while True:
            line=stream.readline()
            if not line:
                break
            if not line.strip():
                continue
            if not line.startswith(b'WARC/'):
                raise ValueError(f'Unexpected WARC header boundary in {path.name}')
            header={}
            for line in stream:
                if not line.strip():
                    break
                k, sep, val=line.partition(b':')
                if sep:
                    header[k.lower()]=val.strip()
            kind=header.get(b'warc-type',b'unknown').decode('ascii','replace')
            counts[kind]+=1
            remaining=int(header[b'content-length'])
            if kind=='response':
                sample=stream.read(min(remaining,512))
                remaining-=len(sample)
                status=sample.split(b'\n',1)[0].split()[:2]
                if len(status)==2 and status[0].startswith(b'HTTP/') and not status[1].startswith(b'2'):
                    non_2xx+=1
                target=header.get(b'warc-target-uri')
                if target:
                    targets.add(target)
            while remaining:
                size=len(stream.read(min(remaining,1048576)))
                if not size:
                    raise ValueError(f'Truncated WARC content in {path.name}')
                remaining-=size
    return dict(name=path.name,counts=dict(counts),unique_response_target_uris=len(targets),
                non_2xx_response_records=non_2xx),targets

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--warcs',type=Path,nargs='+',required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    outputs=[]
    distinct=set()
    for path in a.warcs:
        row,targets=inspect(path)
        outputs.append(row)
        distinct.update(targets)
    json_out(a.out,dict(files=outputs,unique_response_targets_across_files=len(distinct)))

if __name__=='__main__':
    main()

