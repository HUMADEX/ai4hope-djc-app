# AI4HOPE Dementia Companion study applications

The expert study application is under experts/. The family caregiver study application is under patients_caregivers/. The latter directory name is historical. Phase 2 release records are exclusively family caregivers.

This candidate stages two source workflows from local checkout b6326e0c22059f4ec37c51493650b742eaf49a28. It includes a documented corpus reconstruction entry point using explicit approved inputs and a fresh output directory. Original study completion values and internal service endpoint defaults were replaced. The staged caregiver study route uses the author-confirmed historical retrieval depth of five. The separate education endpoint in this code snapshot retains its own settings. The staged source remains a documented reconstruction. Original third-party document and media assets and full retrieval data require separate approval.

For a new local demonstration, use the relevant application as the working directory. Create local logs/ and static/ directories before starting. Install the packages in requirements.txt into an isolated environment. Set SESSION_SECRET_KEY with a locally generated secret and leave research study completion placeholders in place unless separately configured for an approved new study.

- The expert workflow uses PERPLEXITY_API_KEY, with optional PERPLEXITY_MODEL and PERPLEXITY_API_URL.
- The caregiver workflow uses VLLM_API_BASE, VLLM_API_KEY as applicable, EMBED_MODEL_PATH, EMBED_DEVICE and INDEX_PERSIST_DIR. Use a privately approved index and a locally approved model endpoint.
- From the corresponding app directory, an authorized local operator can start an isolated instance with python -m uvicorn main:app. The applications write SQLite and logs in their working directories. Use a newly prepared directory and never start a demonstration against the historical archive.
- Read validation/README.md for reports and code execution instructions. No application services were started during package validation.

See reproducibility/ for workflows and settings, and file_change_plan.csv for staging and exclusion decisions. [Study application repository](https://github.com/HUMADEX/ai4hope-djc-app)

## Funding

Funded by the European Union (AI4HOPE, 101136769). Views and opinions expressed are however those of the author(s) only and do not necessarily reflect those of the European Union or the Health and Digital Executive Agency. Neither the European Union nor the granting authority can be held responsible for them.

This work was funded by UK Research and Innovation (UKRI) under the UK government's Horizon Europe funding guarantee [Grant No. 101136769].

## Contact

- izidor.mlakar@um.si
- rigon.sallauka@um.si


## Dataset citation

 Zenodo version [DOI](https://doi.org/10.5281/zenodo.24981151). The Hugging Face companion is proposed as metadata-only. [Hugging Face dataset repository](https://huggingface.co/datasets/HUMADEX/dementia_education_chatbot_sources)
