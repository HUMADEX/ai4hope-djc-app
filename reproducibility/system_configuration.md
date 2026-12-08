# Historical system settings

| Item | Recovered value | Evidence and certainty |
|---|---|---|
| Phase 1 endpoint and model | Public API chat/completions endpoint and sonar-pro | experts/perplexity_api.py:8–9, environment-overridable code defaults |
| Phase 1 system instruction | Your answer should always be in relation to dementia or palliative care.Provide a detailed answer with sources supporting your claims. | experts/perplexity_api.py:22, fixed in archived helper |
| Phase 1 user prompt | Dementia-care scope and compassionate style followed by answer style, pilot site and question | experts/main.py:125–134, code configuration |
| Phase 1 citations | search_results array, first choice's message content | experts/perplexity_api.py, code configuration |
| Phase 1 HTTP behavior | 30 s HTTPX timeout, one explicit POST, exception fallback message and empty citations | experts/perplexity_api.py:32–48, code configuration |
| Phase 1 sampling and generation limit | Temperature, top-p and maximum output tokens omitted from request | Provider defaults historically unresolved |
| Phase 2 model | mistral-small-3.2-24b-instruct-2506 | Project and public caregiver rag.py, code configuration. Weights revision unverified. |
| Phase 2 token settings | 32,768 context and 2,048 maximum new tokens in the client wrapper | Project rag.py:29–37 and caregiver rag.py:39–41, code configuration. Server limits unverified. |
| Phase 2 embeddings | BAAI/bge-base-en-v1.5, CPU, snapshot a5beb1e3e68b9ab74eb54cfd186867f64f240e1a | Local project rag.py:51–54 and embed_model refs/main. Public snapshot path is environment-configured. Archive sampled vector dimension is 768. |
| Phase 2 retrieval | Study top-k 5, with exact language and optional pilot-site filters in the archived study code | Top-k 5 is confirmed by the implementation author and corroborated by the archived Prolific workflow. A later code snapshot used 15 with explicit compact synthesis. Historical synthesis and server defaults remain unverified. |
| Phase 2 generation prompt | Dementia/palliative-care scope, role-responsive style, preferred output language, brief or extended instructions | Public caregiver rag.py:72–208. Local and public variants differ in domain-check path. |
| Phase 2 sources | Retrieved-node metadata, duplicate references suppressed before returned citation list | Public caregiver rag.py:215–257 |
| Index loading | Local project uses ./index. Public code reads INDEX_PERSIST_DIR. | Project rag.py:56–63 and public caregiver rag.py:32–56. Archived persistence bytes match ./index. |
| Chunking, node parser and metric | No explicit chunk length, overlap, parser override or metric recovered in index-construction code | Framework-default behavior depends on the historical version. Original LlamaIndex, vLLM and serving versions and sampling settings unverified. |
| Response persistence and failure handling | Browser streams answer text and parses separated source payload. Rating POST stores supplied response and ratings, increments separately, and the client shows completion at ten. | Public phase main.py and templates/index.html. Exceptions can cause fallback messages and missing sources. |

Both registration forms expose English, German, Slovenian, Spanish and Portuguese. Portal preferences and caregiver prompt/retrieval language can vary. Examined evaluation controls are shared English-language markup across selector settings. Expert items share numeric 1–5 choices and binary yes/no flags. Caregiver assessment uses the same three caregiver fields and five English anchors across selector settings. Exact translation equivalence, back-translation and instrument validation in translated forms remain undocumented. The data contain four registered language codes per phase. Do not equate application language preferences with validated multilingual evaluation instruments.
