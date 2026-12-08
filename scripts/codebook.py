"""Generate one codebook entry for every column in the release tables."""
import argparse
from pathlib import Path
from common import CAREGIVER_ITEMS, FLAGS, ITEMS, TABLES, csv_out, read

DESCRIPTIONS = {
    'user_id':'Release participant pseudonym', 'study_group':'Study workflow label',
    'phase':'Export study phase', 'interaction_id':'Identifier of a recorded interaction',
    'session_id':'Participant-level grouping key for derived events', 'event_type':'Export-derived event category',
    'source_idx':'Zero-based source slot within an expert interaction', 'source_ref':'Reported citation URL or other source reference',
    'source_title':'Reported citation title', 'source_rating':'Expert trustworthiness rating of the cited source',
    'question':'Expert question submitted to the application', 'answer':'Perplexity-generated response recorded by the application',
    'answer_style':'Response style label', 'language':'Study language associated with the record',
    'relationship':'Self-reported study role or relationship', 'age_group':'Self-reported age band',
    'gender':'Self-reported gender', 'stage':'Stage field recorded during registration',
    'diagnosis':'Diagnosis category recorded during registration', 'device':'Self-reported device',
    'tech_comfort':'Self-reported comfort with technology', 'tech_savviness':'Self-rated proficiency with technology',
    'has_support':'Self-reported support status', 'experience':'Self-reported experience band',
    'occupation':'Self-reported occupation for experts', 'queries_completed':'Recorded completed interaction count, corrected for one duplicate',
    'sus_score':'Standard SUS score derived from ten questionnaire items',
    'answer_rating_role':'Role label recorded for the caregiver response assessment',
    **{c:f'System Usability Scale item {i}' for i,c in enumerate(ITEMS,1)},
    **{c:v[1] for c,v in CAREGIVER_ITEMS.items()},
    **{f'answer_rating_{i}':f'Expert rating of response {i}' for i in ('relevance','clarity','empathy','actionability')},
    'answer_rating_bias_flagged':'Expert flag for demographic bias',
    'answer_rating_misinformation_flagged':'Expert flag for misleading or dangerous information',
}

def entries(file, columns):
    for c in columns:
        if c in ITEMS or c in ('source_rating','tech_savviness') or (c.startswith('answer_rating_') and c not in FLAGS and c!='answer_rating_role'):
            dtype, allowed, scale = 'integer (may serialize with decimal suffix)','1–5','ordinal 1–5'
            blank = 'Empty = unavailable. A recorded zero is outside the 1–5 scale and excluded from summaries.'
        else:
            dtype, allowed, scale, blank = 'string','recorded text or category','','Empty = unavailable'
        if c in FLAGS:
            allowed, scale = 'no; yes','binary (no=0, yes=1)'
        if c == 'sus_score':
            dtype,allowed,scale = 'decimal','0–100 in 2.5-point steps','SUS 0–100'
            blank = 'Empty when score unavailable. Zero is a valid SUS score.'
        if c in ('source_idx','queries_completed'):
            dtype,allowed = 'integer','nonnegative integer'
        if c=='event_type':
            allowed = 'registration; interaction; sus_submitted'
        if c in ('study_group','phase'):
            allowed = 'experts; patients_caregivers'
        if c=='interaction_id' and file=='session_logs.csv':
            blank = 'Empty for registration and SUS events. Numeric legacy IDs may end in .0.'
        if c=='occupation' and file=='participants_users.csv':
            blank = 'Structurally unavailable for this phase.'
        ids = {'user_id':'Participant key within phase', 'interaction_id':'Interaction key within phase',
               'session_id':'Groups events for one participant', 'source_idx':'Part of the source-slot key'}
        joins = {'user_id':'Join to the phase-specific participant table by user_id',
                 'interaction_id':'Join to the phase-specific interaction table by interaction_id',
                 'source_idx':'Pair with interaction_id in source_ratings.csv',
                 'session_id':'Use within session_logs.csv to group one participant’s events'}
        derived = c in ('user_id','interaction_id','session_id','phase','event_type','sus_score','queries_completed','study_group','source_idx')
        yield dict(file_name=file,column_name=c,definition=DESCRIPTIONS[c],
                   dtype=dtype,allowed_values=allowed,rating_scale=scale,missing_convention=blank,
                   identifier_semantics=ids.get(c,''),unit_of_observation=TABLES[file],
                   relationships=joins.get(c,''),collected_or_derived='derived/exported' if derived else 'recorded')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dataset',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    rows=[row for f in TABLES for row in entries(f,read(a.dataset/f)[0])]
    curation=a.dataset/'source_curation.csv'
    if curation.exists():
        from source_curation import manifest_codebook
        rows.extend(manifest_codebook(read(curation)[0]))
    csv_out(a.out,rows[0],rows)

if __name__=='__main__':
    main()

