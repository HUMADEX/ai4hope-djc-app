"""Reproduce the individual-rating eligibility rule and exact-reference comparisons."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean
from common import csv_out, json_out, number, read, require
from validate_dataset import missing

DEFINITIONS = {
 'source_id':'SHA-256 of exact nonempty source reference with source- prefix',
 'source_ref':'Exact reference in source_ratings.csv used for analytical grouping',
 'source_title':'Most frequent nonempty citation title, with alphabetical tie break',
 'n_rating_records':'All rating records for this exact reference',
 'n_valid_ratings':'Number of ratings in the integers 1–5',
 'n_invalid_ratings':'Number of missing or out-of-scale observations',
 'n_distinct_raters':'Distinct experts with any record for this reference',
 'n_distinct_valid_raters':'Distinct experts with a valid rating for this reference',
 'min_valid_rating':'Minimum valid rating','max_valid_rating':'Maximum valid rating',
 'mean_valid_rating':'Mean of valid scores, descriptive only',
 'n_qualifying_ratings':'Number of individual scores of 3, 4 or 5',
 'eligible_by_rating_rule':'At least one valid individual score of 3 or higher',
 'present_in_historical_seed_list':'Exact match to archived February seed references',
 'crawl_status':'Extraction evidence only, when exact URL matched to a February Parquet row',
 'present_in_corpus':'Exact match in released sources.parquet URL column',
 'present_in_index':'Exact match to URL-valued metadata in the archived index document store',
 'inclusion_evidence':'Evidence used for this row',
 'exclusion_reason':'Verified exclusion reason if known',
}

def manifest_codebook(columns):
    for c in columns:
        dtype='integer' if c.startswith('n_') else 'decimal' if c in ('min_valid_rating','max_valid_rating','mean_valid_rating') else 'string'
        allowed='true; false' if c=='eligible_by_rating_rule' else 'yes; unknown' if c.startswith('present_in_') else ''
        yield dict(file_name='source_curation.csv',column_name=c,definition=DEFINITIONS[c],dtype=dtype,
          allowed_values=allowed,rating_scale='',missing_convention='Empty = unavailable or no valid observations',
          identifier_semantics='Deterministic source-reference key' if c=='source_id' else '',unit_of_observation='exact source reference',
          relationships='Join to source_ratings.csv by exact source_ref' if c=='source_ref' else '',collected_or_derived='derived/exported')

def source_rows(rows,seeds,extracted,corpus,index):
    by_ref=defaultdict(list)
    totals=Counter()
    for r in rows:
        v=number(r['source_rating'])
        status='missing' if missing(r['source_rating']) else 'valid' if v in range(1,6) else 'zero' if v==0 else 'other_invalid'
        totals[status]+=1
        if r['source_ref'].strip():
            by_ref[r['source_ref']].append((r,v,status))
    manifest=[]
    for ref, rs in sorted(by_ref.items()):
        valid=[v for _,v,s in rs if s=='valid']
        valid_raters={r['user_id'] for r,_,s in rs if s=='valid' and r['user_id']}
        raters={r['user_id'] for r,_,_ in rs if r['user_id']}
        titles=Counter(r['source_title'] for r,_,_ in rs if r['source_title'].strip())
        title=min(titles,key=lambda t:(-titles[t],t)) if titles else ''
        qualifies=sum(v>=3 for v in valid)
        evidence=[n for n,actual in [('February seed',seeds),('February extraction',extracted),
                                   ('released Parquet',corpus),('archived index node metadata',index)] if ref in actual]
        manifest.append(dict(source_id='source-'+sha256(ref.encode()).hexdigest(),source_ref=ref,source_title=title,
            n_rating_records=len(rs),n_valid_ratings=len(valid),n_invalid_ratings=len(rs)-len(valid),
            n_distinct_raters=len(raters),n_distinct_valid_raters=len(valid_raters),min_valid_rating=min(valid,default=None),
            max_valid_rating=max(valid,default=None),mean_valid_rating=mean(valid) if valid else None,
            n_qualifying_ratings=qualifies,eligible_by_rating_rule=str(qualifies>0).lower(),
            present_in_historical_seed_list='yes' if ref in seeds else 'unknown',
            crawl_status='extracted URL observed' if ref in extracted else 'unknown',
            present_in_corpus='yes' if ref in corpus else 'unknown',present_in_index='yes' if ref in index else 'unknown',
            inclusion_evidence='; '.join(evidence),exclusion_reason=''))
    return manifest,totals

def main():
    import pyarrow.parquet as pq
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ratings',type=Path,required=True)
    p.add_argument('--seeds',type=Path,nargs='+',required=True)
    p.add_argument('--extracted',type=Path,nargs='+',required=True)
    p.add_argument('--corpus',type=Path,required=True)
    p.add_argument('--index-urls',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    def urlset(paths):
        return {u for f in paths for u in pq.ParquetFile(f).read(columns=['url'])['url'].to_pylist() if u}
    seed_by_file={f.name:f.read_text().splitlines() for f in a.seeds}
    seed_set={x for lines in seed_by_file.values() for x in lines if x.strip()}
    _,r=read(a.ratings)
    manifest,status=source_rows(r,seed_set,urlset(a.extracted),urlset([a.corpus]),set(a.index_urls.read_text().splitlines()))
    df=[]
    for field in ('n_rating_records','n_valid_ratings','n_distinct_raters','n_distinct_valid_raters'):
        df.extend(dict(metric=field,value=k,sources=n) for k,n in sorted(Counter(x[field] for x in manifest).items()))
    df.extend(dict(metric='exact valid rating value',value=k,sources=n) for k,n in
              sorted(Counter(int(number(x['source_rating'])) for x in r if number(x['source_rating']) in range(1,6)).items()))
    csv_out(a.out/'source_curation.csv',manifest[0],manifest)
    csv_out(a.out/'rating_distribution.csv',df[0],df)
    without_valid=sum(x['n_valid_ratings']==0 for x in manifest)
    one_valid=sum(x['n_distinct_valid_raters']==1 for x in manifest)
    one_any=sum(x['n_distinct_raters']==1 for x in manifest)
    result=dict(rating_records=len(r),rating_status={k:status[k] for k in ('valid','zero','missing','other_invalid')},
        distinct_nonempty_refs=len(manifest),with_valid_ratings=len(manifest)-without_valid,without_valid_ratings=without_valid,
        one_rater_any_record=one_any,one_rater_any_fraction=one_any/len(manifest),
        one_valid_rater=one_valid,one_valid_rater_fraction_among_valid=one_valid/(len(manifest)-without_valid),
        eligible=sum(x['n_qualifying_ratings']>0 for x in manifest),
        hypothetical_mean_at_least_three=sum(x['mean_valid_rating'] is not None and x['mean_valid_rating']>=3 for x in manifest),
        seed_lines={f:len(xs) for f,xs in seed_by_file.items()},distinct_seed_refs=len(seed_set),
        exact_matches={k:sum(x[k]=='yes' for x in manifest) for k in
            ('present_in_historical_seed_list','present_in_corpus','present_in_index')},
        refs_with_extraction_evidence=sum(x['crawl_status']!='unknown' for x in manifest),
        eligibility_with_seed_evidence=sum(x['n_qualifying_ratings']>0 and x['present_in_historical_seed_list']=='yes' for x in manifest))
    require(len(manifest)==len({x['source_id'] for x in manifest}), 'Duplicate source IDs')
    json_out(a.out/'source_statistics.json',result)

if __name__=='__main__':
    main()

