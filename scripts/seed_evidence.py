"""Reconstruct archived seed files without executing the crawl or fetching URLs."""
import argparse
from collections import defaultdict
from pathlib import Path
from common import json_out, read
from source_curation import source_rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('flat','experts','public-ratings','seed-dir','out'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    profiles={r['user_id']:r['language'] for r in read(a.experts)[1]}
    grouped=defaultdict(dict)
    for r in read(a.flat)[1]:
        if int(r['rating'])>=3:
            grouped[profiles.get(r['user_id'])][r['source']]=None
    per_language={}
    actual=set()
    for lang in ('de','en','es','pt'):
        saved=(a.seed_dir/f'{lang}_urls.txt').read_text().splitlines()
        computed=list(grouped[lang])
        actual.update(saved)
        per_language[lang]=dict(seed_lines=len(saved),computed_lines=len(computed),exact_order_equal=saved==computed)
    manifest,_=source_rows(read(a.public_ratings)[1],actual,set(),set(),set())
    eligible={row['source_ref'] for row in manifest if row['n_qualifying_ratings']}
    json_out(a.out,dict(languages=per_language,exact_eligible_set_equal_to_seed_union=eligible==actual,
        distinct_seed_references=len(actual),eligible_only=len(eligible-actual),seed_only=len(actual-eligible)))

if __name__=='__main__':
    main()

