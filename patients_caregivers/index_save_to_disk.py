"""Reconstruction entry point for approved inputs and a fresh output directory."""
import argparse
import os
from pathlib import Path
import pandas as pd
from llama_index.core import StorageContext, VectorStoreIndex, Document, Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from docx import Document as DocxDocument
import fitz  # PyMuPDF
from tqdm import tqdm

# --- STEP 1: Configure local embedding model (BGE) ---
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--education-base", required=True, type=Path)
parser.add_argument("--embed-model-path", required=True, type=Path)
parser.add_argument("--index-output", required=True, type=Path)
parser.add_argument("--global-parquet", type=Path)
args = parser.parse_args()
EDUCATION_BASE = args.education_base.resolve()
INDEX_PERSIST_DIR = args.index_output.resolve()
EMBED_MODEL_PATH = args.embed_model_path.resolve()
EMBED_DEVICE = "cpu"
if INDEX_PERSIST_DIR.exists():
    parser.error("Choose an index output directory that does not exist.")

Settings.embed_model = HuggingFaceEmbedding(
    model_name=EMBED_MODEL_PATH,
    device=EMBED_DEVICE
)

# --- Pilot site to language mapping ---
SITE_LANGUAGE_MAP = {
    "INTRAS": "es",
    "UCC": "en",
    "UKB": "de",
    "UKCM": "sl",
    "UP": "pt",
    "UoL": "en"
}

# ---- STEP 2: Load documents from pilot site folders ----
print(f"Loading education materials from {EDUCATION_BASE}...")
all_documents = []

if not os.path.exists(EDUCATION_BASE):
    print(f"⚠ Warning: {EDUCATION_BASE} not found. Proceeding with empty list.")
    SITE_LANGUAGE_MAP = {}
else:
    # Only process folders that exist
    SITE_LANGUAGE_MAP = {
        "INTRAS": "es",
        "UCC": "en",
        "UKB": "de",
        "UKCM": "sl",
        "UP": "pt",
        "UoL": "en"
    }

for pilot_site in SITE_LANGUAGE_MAP.keys():
    site_folder = os.path.join(EDUCATION_BASE, pilot_site)
    language = SITE_LANGUAGE_MAP[pilot_site]
    
    if not os.path.exists(site_folder):
        print(f"⚠ Folder not found: {site_folder}, skipping...")
        continue
    
    print(f"\n=== Processing {pilot_site} ({language}) ===")
    
    # Check for parquet file in this pilot site folder
    parquet_path = os.path.join(site_folder, "metadata_fixed.parquet")
    if os.path.exists(parquet_path):
        print(f"  Found parquet file: {parquet_path}")
        try:
            df = pd.read_parquet(parquet_path)
            df = df[
                df["plain_text"].notnull() & 
                (df["plain_text"].str.strip() != "") & 
                df["title"].notnull()
            ]
            for _, row in tqdm(df.iterrows(), total=len(df), desc=f"  {pilot_site} parquet"):
                all_documents.append(
                    Document(
                        text=row["plain_text"],
                        metadata={
                            "title": row.get("title", ""),
                            "url": row.get("url", "N/A"),
                            "warc_date": row.get("warc_date"),
                            "record_id": row.get("record_id"),
                            "doc_type": "web",
                            "language": language,
                            "pilot_site": pilot_site
                        }
                    )
                )
            print(f"  ✓ Loaded {len(df)} web documents from parquet")
        except Exception as e:
            print(f"  ⚠ Failed to process parquet: {e}")
    
    for filename in tqdm(os.listdir(site_folder), desc=f"{pilot_site} files"):
        filepath = os.path.join(site_folder, filename)
        
        # Skip directories and parquet files (already processed)
        if os.path.isdir(filepath) or filename.lower().endswith(".parquet"):
            continue
        
        if filename.lower().endswith(".pdf"):
            try:
                with fitz.open(filepath) as pdf_doc:
                    text = "\n".join(page.get_text() for page in pdf_doc)
                    if text.strip():
                        all_documents.append(
                            Document(
                                text=text,
                                metadata={
                                    "title": filename,
                                    "source": filepath,
                                    "doc_type": "pdf",
                                    "language": language,
                                    "pilot_site": pilot_site
                                }
                            )
                        )
            except Exception as e:
                print(f"Failed to process PDF {filename}: {e}")
        
        elif filename.lower().endswith(".docx"):
            try:
                docx_doc = DocxDocument(filepath)
                text = "\n".join(p.text for p in docx_doc.paragraphs if p.text.strip())
                if text:
                    all_documents.append(
                        Document(
                            text=text,
                            metadata={
                                "title": filename,
                                "source": filepath,
                                "doc_type": "docx",
                                "language": language,
                                "pilot_site": pilot_site
                            }
                        )
                    )
            except Exception as e:
                print(f"Failed to process DOCX {filename}: {e}")

# ---- STEP 3: OPTIONAL - Load global web documents from data/metadata_fixed.parquet ----
# (This is for web documents not associated with any specific pilot site)
global_parquet_path = args.global_parquet
if global_parquet_path is not None and global_parquet_path.is_file():
    print("\n=== Loading global web documents from data/metadata_fixed.parquet ===")
    df = pd.read_parquet(global_parquet_path)
    df = df[
        df["plain_text"].notnull() & 
        (df["plain_text"].str.strip() != "") & 
        df["title"].notnull()
    ]
    
    for _, row in tqdm(df.iterrows(), total=len(df), desc="Global web docs"):
        all_documents.append(
            Document(
                text=row["plain_text"],
                metadata={
                    "title": row.get("title", ""),
                    "url": row.get("url", "N/A"),
                    "warc_date": row.get("warc_date"),
                    "record_id": row.get("record_id"),
                    "doc_type": "web",
                    "language": "en",  # Default or detect from URL
                    "pilot_site": "global_web"
                }
            )
        )
    print(f"✓ Loaded {len(df)} global web documents")
else:
    print(f"⚠ {global_parquet_path} not found, skipping global web documents...")

# --- STEP 4: Build from approved inputs ---
print(f"\n=== Building unified index with {len(all_documents)} documents ===")
index = VectorStoreIndex.from_documents(all_documents)

# --- STEP 5: Save to disk ---
print(f"Saving index to {INDEX_PERSIST_DIR} ...")
INDEX_PERSIST_DIR.mkdir(parents=False, exist_ok=False)
index.storage_context.persist(persist_dir=str(INDEX_PERSIST_DIR))
print("✓ Done! Index saved with language and pilot_site metadata.")
