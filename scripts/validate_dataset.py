"""Validate the public release schema and study invariants. Reports contain aggregates only."""
import argparse
from collections import Counter
import math
from pathlib import Path
import re
from statistics import mean, median, stdev, quantiles
from common import CARE, EXPERT, FLAGS, ITEMS, TABLES, csv_out, json_out, key, number, read, write

def interaction_id(value):
    return value[:-2] if re.fullmatch(r'[0-9]+\.0', value) else value

def duplicates(values):
    counts = Counter(values)
    return sum(count - 1 for count in counts.values())

def missing(value):
    return {'': 'empty', 'nan': 'nan', 'null': 'null', 'none': 'null'}.get(str(value).strip().lower())

def sus(row):
    values = [number(row[c]) for c in ITEMS]
    if any(v not in range(1,6) for v in values):
        return None
    return 2.5 * sum(v-1 if i%2==0 else 5-v for i,v in enumerate(values))

def describe(rows, field, binary=False, score=False):
    valid, counts = [], Counter()
    for r in rows:
        raw = r[field]
        if missing(raw):
            counts['missing'] += 1
            continue
        v = number(raw)
        if binary:
            val = {'yes':1,'no':0,'true':1,'false':0}.get(raw.strip().lower(), v)
            allowed = val in (0,1)
        else:
            val = v
            allowed = val is not None and (0 <= val <= 100 and val % 2.5 == 0 if score else val in range(1,6))
        if allowed:
            valid.append(val)
        else:
            counts['zero' if v == 0 else 'other_invalid'] += 1
    qs = quantiles(valid, method='inclusive') if len(valid) > 1 else [None]*3
    return dict(variable=field,total=len(rows),valid=len(valid),invalid_zero=counts['zero'],
                missing=counts['missing'],other_invalid=counts['other_invalid'],
                mean=mean(valid) if valid else None,sample_sd=stdev(valid) if len(valid)>1 else None,
                median=median(valid) if valid else None,minimum=min(valid,default=None),maximum=max(valid,default=None),
                q1=qs[0],q3=qs[2],positive=sum(valid) if binary else None,
                positive_percent=100*mean(valid) if binary and valid else None)

def analyze(dataset, corrected):
    files = {f:read(dataset/f) for f in TABLES}
    participants = {phase:files[name][1] for phase,name in ((EXPERT,'participants_experts.csv'),(CARE,'participants_users.csv'))}
    interactions = {phase:files[name][1] for phase,name in ((EXPERT,'expert_prompts.csv'),(CARE,'response_ratings.csv'))}
    participants_by_phase = {p:{r['user_id']:r for r in rows} for p,rows in participants.items()}
    interactions_by_phase = {p:{r['interaction_id']:r for r in rows} for p,rows in interactions.items()}
    check_rows, miss, stats, sus_summary = [], [], [], {}
    report = {}
    def check(scope, name, observed, expected=0, level='FAIL'):
        check_rows.append(dict(scope=scope,check=name,observed=observed,expected=expected,
                               status='PASS' if observed==expected else level))
    for file,(columns, rows) in files.items():
        check(file,'exact duplicate rows',duplicates(key(r,*columns) for r in rows))
        check(file,'malformed rows',sum(None in r or None in r.values() for r in rows))
        for c in columns:
            tally = Counter(missing(r[c]) for r in rows)
            stats_field = c.startswith('answer_rating_') and c != 'answer_rating_role' or c in (*ITEMS,'tech_savviness','source_rating','sus_score')
            summary = describe(rows,c,c in FLAGS,c=='sus_score') if stats_field else {}
            if stats_field:
                stats.append(dict(file=file,**summary))
                check(file,f'{c} invalid zero',summary['invalid_zero'],level='REVIEW')
                check(file,f'{c} other invalid',summary['other_invalid'])
            structural = sum(missing(r[c]) is not None and
                             ((file=='session_logs.csv' and c=='interaction_id' and r['event_type']!='interaction')
                              or (file=='participants_users.csv' and c=='occupation'))
                             for r in rows)
            miss.append(dict(file=file,variable=c,total=len(rows),empty=tally['empty'],
                             literal_null=tally['null'],literal_nan=tally['nan'],
                             structurally_not_applicable=structural,invalid_zero=summary.get('invalid_zero',0)))
    for phase in participants:
        p = participants[phase]
        i = interactions[phase]
        pd = participants_by_phase[phase]
        counts = Counter(r['user_id'] for r in i)
        for label, rows, col in [('participant',p,'user_id'),('interaction',i,'interaction_id')]:
            check(phase,f'{label} duplicate ID',duplicates(r[col] for r in rows if r[col]))
            check(phase,f'{label} missing ID',sum(not r[col].strip() for r in rows))
            check(phase,f'{label} study group mismatch',sum(r['study_group']!=phase for r in rows))
        check(phase,'participant count',len(p),60)
        check(phase,'interaction count',len(i),600 if phase==EXPERT or corrected else 601)
        check(phase,'interaction with unknown participant',sum(r['user_id'] not in pd for r in i))
        check(phase,'participant query counter mismatch',sum(number(r['queries_completed'])!=counts[r['user_id']] for r in p))
        check(phase,'participants outside ten interactions',sum(counts[r['user_id']]!=10 for r in p),
              0 if corrected or phase==EXPERT else 1)
        if phase==EXPERT:
            check(phase,'repeated exact question and answer within participant',
                  duplicates(key(r,'user_id','question','answer') for r in i),level='REVIEW')
        found = Counter()
        for row in p:
            score = sus(row)
            found['complete_valid_items'] += score is not None
            found['entirely_missing_items_and_score'] += all(missing(row[c]) is not None for c in (*ITEMS,'sus_score'))
            found['score_disagreement'] += score != number(row['sus_score'])
        found['incomplete_or_invalid_with_values'] = len(p) - found['complete_valid_items'] - found['entirely_missing_items_and_score']
        for field in ('score_disagreement','incomplete_or_invalid_with_values'):
            check(phase,field,found[field])
        check(phase,'valid SUS denominator',found['complete_valid_items'],59 if phase==EXPERT else 60)
        sus_summary[phase] = dict(found)
    check('participants','phase participant-ID overlap',
          len(participants_by_phase[EXPERT].keys() & participants_by_phase[CARE].keys()))
    check('interactions','phase interaction-ID overlap',
          len(interactions_by_phase[EXPERT].keys() & interactions_by_phase[CARE].keys()))
    check(EXPERT,'valid technology-savviness denominator',sum(number(r['tech_savviness']) in range(1,6)
          for r in participants[EXPERT]),59)
    eus = files['expert_sus.csv'][1]
    ec = participants_by_phase[EXPERT]
    check('expert_sus','row count',len(eus),60)
    check('expert_sus','duplicate participant key',duplicates(r['user_id'] for r in eus))
    check('expert_sus','participant or score/item mismatch',sum(r['user_id'] not in ec or
          key(r,*ITEMS,'sus_score')!=key(ec[r['user_id']],*ITEMS,'sus_score') for r in eus))
    sources = files['source_ratings.csv'][1]
    ix = interactions_by_phase[EXPERT]
    check('source_ratings','row count',len(sources),5125)
    check('source_ratings','duplicate interaction and source slot',duplicates(key(r,'interaction_id','source_idx') for r in sources))
    check('source_ratings','missing source slot',sum(not r['source_idx'] for r in sources))
    check('source_ratings','noninteger/negative source slot',sum(bool(r['source_idx']) and
          (number(r['source_idx']) is None or not number(r['source_idx']).is_integer() or number(r['source_idx'])<0) for r in sources))
    check('source_ratings','empty source reference',sum(not r['source_ref'].strip() for r in sources),level='REVIEW')
    check('source_ratings','unlinked or mismatched participant/interaction/question',sum(
          r['study_group']!=EXPERT or r['user_id'] not in ec or r['interaction_id'] not in ix
          or key(r,'user_id','question')!=key(ix[r['interaction_id']],'user_id','question') for r in sources))
    if sources and 'source_id' in sources[0]:
        relations = {(r['source_id'],r['source_ref']) for r in sources}
        check('source_ratings','source ID/reference is not one-to-one',
              max(duplicates(x[0] for x in relations),duplicates(x[1] for x in relations)))
    events = files['session_logs.csv'][1]
    check('session_logs','row count',len(events),1439 if corrected else 1440)
    check('session_logs','phase and study group mismatch',sum(r['phase']!=r['study_group'] for r in events))
    event_keys, expected_keys = [], set()
    actual_sessions = set()
    for r in events:
        event_keys.append((*key(r,'phase','user_id','event_type'),interaction_id(r['interaction_id'])))
        actual_sessions.add(key(r,'phase','user_id','session_id'))
    for phase in participants:
        expected_keys.update((phase,r['user_id'],'registration','') for r in participants[phase])
        expected_keys.update((phase,r['user_id'],'sus_submitted','') for r in participants[phase] if sus(r) is not None)
        expected_keys.update((phase,r['user_id'],'interaction',r['interaction_id']) for r in interactions[phase])
    check('session_logs','duplicate expected event key',duplicates(event_keys))
    check('session_logs','orphan or malformed event',len(set(event_keys)-expected_keys))
    check('session_logs','missing expected event',len(expected_keys-set(event_keys)))
    check('session_logs','missing session grouping ID',sum(not x[2] for x in actual_sessions))
    check('session_logs','participant with multiple grouping IDs',duplicates(x[:2] for x in actual_sessions))
    check('session_logs','grouping ID used by multiple participants',duplicates(x[2] for x in actual_sessions))
    if (dataset/'codebook.csv').exists():
        _, codebook = read(dataset/'codebook.csv')
        expected = {(f,c) for f,(cols,_) in files.items() for c in cols}
        if 'collected_or_derived' in (codebook[0] if codebook else {}) and (dataset/'source_curation.csv').exists():
            expected.update(('source_curation.csv',c) for c in read(dataset/'source_curation.csv')[0])
        actual = [key(r,'file_name','column_name') for r in codebook]
        check('codebook','missing schema entries',len(expected-set(actual)),level='FAIL' if corrected else 'REVIEW')
        check('codebook','extra schema entries',len(set(actual)-expected),level='FAIL' if corrected else 'REVIEW')
        check('codebook','duplicate schema entries',duplicates(actual))
    report.update(counts={f:len(rows) for f,(_,rows) in files.items()}, checks=check_rows,
        source_identity='Source slot key is interaction_id plus source_idx. Source references may repeat.',
        caregiver_duplicate_check='Requires private questions, answers and submission evidence.',
        event_counts=[dict(phase=p,event_type=e,count=n) for (p,e),n in sorted(Counter(key(r,'phase','event_type') for r in events).items())],
        session_groupings=len(actual_sessions),sus=sus_summary, rating_statistics=stats,
        query_distribution={p:dict(Counter(Counter(r['user_id'] for r in rows).values())) for p,rows in interactions.items()})
    return report, miss

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--corrected', action='store_true')
    a = parser.parse_args()
    report, miss = analyze(a.dataset,a.corrected)
    a.out.mkdir(mode=0o700,parents=True)
    json_out(a.out/'validation_report.json',report)
    for name,rows in [('missingness_report',miss),('identifier_integrity_report',report['checks']),('rating_statistics',report['rating_statistics'])]:
        csv_out(a.out/f'{name}.csv',rows[0],rows)
    checks=report['checks']
    lines=['# Structural validation','',f"{sum(r['status']=='FAIL' for r in checks)} failed checks and {sum(r['status']=='REVIEW' for r in checks)} review findings.",'',
        '| Table | Rows |','|---|---:|',*(f'| {k} | {n} |' for k,n in report['counts'].items()),'',
        '## Findings requiring review','',
        *(f"- {r['scope']} — {r['check']}, observed {r['observed']}, reference {r['expected']}." for r in checks if r['status']!='PASS'),'',
        '## SUS scoring','',
        *(f"- {p} has {x['complete_valid_items']} complete valid questionnaires and {x['entirely_missing_items_and_score']} entirely missing." for p,x in report['sus'].items()),'',
        '## Derived events','',
        *(f"- {x['phase']} / {x['event_type']} has {x['count']} rows." for x in report['event_counts']),'',
        'Session identifiers group events by participant. The export contains no timing fields. Legacy numeric event IDs may end in .0 and are compared as integral keys.',
        'CSV empty cells represent serialized blanks. The file format does not preserve a distinction between an original null and an empty string. Literal null and NaN tokens are counted separately.',
        'The private investigation tests repeated caregiver submissions using the original text, ratings, feedback and timestamps.',
        'These checks assess dataset structure and recorded values.']
    write(a.out/'validation_report.md','\n'.join(lines)+'\n')
    return int(any(r['status']=='FAIL' for r in checks))

if __name__ == '__main__':
    raise SystemExit(main())

