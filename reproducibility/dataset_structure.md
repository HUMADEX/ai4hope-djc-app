# Dataset structure

The release comprises 60 expert participants and 60 family caregiver participants. The expert tables record 600 prompts and generated answers, the associated response evaluations, 5,125 citation-slot trustworthiness ratings and participant SUS. The caregiver tables provide participant profiles, 600 structured interaction ratings and participant SUS. People living with dementia are outside the released study sample.

Use the phase with participant and interaction keys. Join source ratings to expert prompts by interaction ID and identify individual citation slots by interaction ID and source_idx. Join exact source references to the source-curation manifest. Legacy numeric interaction keys in the event file can include a serialization suffix .0. The optional fresh-ID export uses opaque hexadecimal strings.

session_logs.csv spans both phases. It contains 120 registration, 1,200 interaction and 119 SUS-submitted events. A session key groups a participant's derived records. It provides no timestamps, observed browser sessions, session durations or reliable event chronology.

Caregiver questions, answers, retrieved sources and qualitative feedback are absent. The structured data support analyses of perceived usefulness, support, ease of understanding and usability at participant and interaction levels. Historical answer-level accuracy, hallucinations, omissions, grounding, question complexity and exact response reproduction require evidence outside the release.
