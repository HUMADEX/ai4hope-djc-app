# Corpus construction

The February seed notebook selected individual trustworthiness scores of 3 or higher, joined approved expert profile language and emitted distinct exact references per language in first-seen order. Reproduction matched the four lists for English, German, Spanish and Portuguese, including cross-language overlap. No URL rewriting, fragment removal, mean criterion or distinct-rater minimum appears in the seed code. Root all_urls.txt is a different pipeline input whose exact relationship to the February lists is unverified.

The archived shell pipeline corrects filenames, uses GNU wget recursion at depth two with WARC output, preprocesses with the OpenWebSearch.eu image opencode.it4i.eu:5050/openwebsearcheu-public/preprocessing-pipeline, and runs a metadata-link correction before indexing. Archived February notebooks and scripts represent language-specific extraction and updates. Replaying the historical shell script can move inputs and delete index artifacts.

Index construction code extracts PDF text with PyMuPDF and DOCX paragraphs with python-docx, filters web content on nonempty text and available titles, attaches source and language metadata, makes LlamaIndex Document objects and persists a VectorStoreIndex. Pilot assignment in code is INTRAS → es, UCC → en, UKB → de, UKCM → sl, UP → pt and UoL → en. The optional global Parquet branch sets English as a fallback. The archived document store evidences all six pilot labels and does not establish that the global branch ran.

Recursive crawl contents and partner documents have independent provenance. The seed threshold applies to rated references. See source_curation/corpus_provenance_report.md for archive counts and exact-reference coverage.
