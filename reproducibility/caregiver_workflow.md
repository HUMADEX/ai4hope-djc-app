# Phase 2 family caregiver workflow

1. Participants approved on Prolific reviewed consent and registered. The retained 60 participants selected Family caregiver. The historical folder name patients_caregivers also reflects an application role option. The released Phase 2 sample contains family caregivers only.
2. The frontend requested a response from the local retrieval workflow. The caregiver application used a local index and an OpenAI-compatible local generation service. It supported an extended answer and recorded the chosen answer when the participant advanced.
3. The evaluation recorded perceived information or support, feeling supported or more at ease, and ease of understanding. Each item supplied 1–5 anchors and a zero placeholder. Optional feedback was captured privately.
4. The browser displayed the SUS after the ten-interaction threshold. The rating endpoint inserted a row and incremented the counter before returning its new value. The checked implementation has neither a transactional ten-row cap nor duplicate-request detection.
5. The release includes the structured caregiver evaluations and participant-level SUS. The release excludes caregiver questions, answers, retrieved sources, feedback and exact timestamps.

Evidence comes from github_publication/patients_caregivers/main.py, rag.py, database.py and templates/index.html and the primary SQLite and master records.
