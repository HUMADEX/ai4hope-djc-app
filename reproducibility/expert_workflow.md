# Phase 1 expert workflow

1. Approved experts entered via Prolific, reviewed consent and registered in the expert-study application. Local retained master records map one-to-one to approved participant identifiers.
2. The expert frontend collected a question and response style. The backend composed a dementia-care user prompt incorporating answer style, pilot-site context and the question, then sent system and user messages to Perplexity.
3. The application returned the generated answer and citations from search_results. The form collected relevance, clarity, empathy and actionability, binary misinformation and bias flags, optional flag explanations, and one 1–5 trustworthiness response per citation slot.
4. The rating endpoint stored question, generated response and evaluation data, then incremented the participant counter. Participants were intended to complete ten interactions and the ten-item System Usability Scale (SUS).
5. Approved interactions were flattened into a participant profile table, an interaction table, a source-slot table and a separate expert SUS table. The current public files retain expert question and generated answer text and omit flag explanations.

Evidence comes from github_publication/experts/main.py, perplexity_api.py, database.py and templates/index.html, and the master and release comparisons. See system_configuration.md for runtime uncertainties.
