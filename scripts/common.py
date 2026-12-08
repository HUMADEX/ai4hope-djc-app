"""Shared release table I/O. Writers create new files exclusively."""
import csv
import hashlib
import json
from pathlib import Path

TABLES = {
    'participants_experts.csv': 'expert participant',
    'participants_users.csv': 'caregiver participant',
    'expert_prompts.csv': 'expert interaction',
    'response_ratings.csv': 'caregiver interaction',
    'source_ratings.csv': 'source slot within expert interaction',
    'expert_sus.csv': 'expert participant',
    'session_logs.csv': 'derived event',
}
EXPERT = 'experts'
CARE = 'patients_caregivers'
ITEMS = [f'sus_q{i}' for i in range(1, 11)]
CAREGIVER_ITEMS = {
    'answer_rating_information_support': ('rating1', 'Information or support needed'),
    'answer_rating_supported_at_ease': ('rating2', 'Felt supported or more at ease'),
    'answer_rating_ease_of_understanding': ('rating3', 'Ease of understanding'),
}
FLAGS = {'answer_rating_bias_flagged', 'answer_rating_misinformation_flagged'}

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)

def csv_out(path, fields, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def write(path, content):
    with path.open('x', encoding='utf-8') as stream:
        stream.write(content)

def json_out(path, data):
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + '\n')

def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()

def outdir(path):
    path.mkdir(mode=0o700, parents=True)
    return path

def key(row, *fields):
    return tuple(row[f] for f in fields)

def number(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None

def require(condition, message):
    if not condition:
        raise ValueError(message)

