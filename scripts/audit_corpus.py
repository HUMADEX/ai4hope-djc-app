"""Inspect corpus and frozen JSON stores and derive a metadata-only Parquet."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import zipfile
import pyarrow.parquet as pq
from common import csv_out, json_out, require, sha

KEEP = ['id','record_id','title','url','mime_type','language','source_language','source_variant']
SECRET = re.compile(r'(?i)(?:api[_-]?key|access[_-]?token|password|signature|session[_-]?id)\s*=')

def safe_url(v):
    if not v:
        return True
    try:
        p = urlsplit(v)
        host = (p.hostname or '').lower()
        return (p.scheme in ('http','https') and '.' in host and not p.username and not p.password
                and host not in ('localhost','127.0.0.1') and not host.endswith(('.internal','.local'))
                and not SECRET.search(v))
    except ValueError:
        return False

def parquets(paths):
    for p in paths:
        f=pq.ParquetFile(p)
        table=f.read(columns=['url','title','plain_text'])
        urls=table['url'].to_pylist()
        titles=table['title'].to_pylist()
        content=table['plain_text'].to_pylist()
        yield dict(path=str(p), rows=len(urls), distinct_urls=len(set(filter(None,urls))),
                   valid_title_and_text=sum(bool(t and t.strip() and x and x.strip()) for t,x in zip(titles,content)),
                   duplicate_nonempty_text=sum(bool(x) for x in content)-len(set(filter(None,content))),
                   fields=f.schema_arrow.names)

def load_z(z, suffix):
    return json.loads(z.read(next(n for n in z.namelist() if n.endswith('/'+suffix))))

def audit_index(path, local):
    with zipfile.ZipFile(path) as z:
        members=[dict(name=i.filename,size=i.file_size) for i in z.infolist()]
        stores=load_z(z,'index_store.json')['index_store/data']
        index_ids=set()
        for ix in stores.values():
            state=ix['__data__']
            index_ids.update((json.loads(state) if isinstance(state,str) else state)['nodes_dict'])
        doc=load_z(z,'docstore.json')
        sources=set()
        file_refs=set()
        languages,types,pilots=Counter(),Counter(),Counter()
        text_nodes=internal_paths=0
        for node in doc['docstore/data'].values():
            data=node['__data__']
            if isinstance(data,str):
                data=json.loads(data)
            metadata=data.get('metadata',{})
            text_nodes+=bool(data.get('text'))
            sources.update(v for v in metadata.values() if isinstance(v,str) and safe_url(v) and v)
            file_values=[v for k,v in metadata.items() if isinstance(v,str) and ('path' in k.lower() or 'file' in k.lower() or k == 'source')]
            file_refs.update(file_values)
            internal_paths+=any(v.startswith(('/','file:')) for v in file_values)
            languages[str(metadata.get('language','unknown'))]+=1
            types[str(metadata.get('doc_type','unknown'))]+=1
            pilots[str(metadata.get('pilot_site','unknown'))]+=1
        document_groups=Counter()
        for ref in doc.get('docstore/ref_doc_info',{}).values():
            if ref['node_ids']:
                d=doc['docstore/data'][ref['node_ids'][0]]['__data__']
                meta=(json.loads(d) if isinstance(d,str) else d)['metadata']
                document_groups[(meta.get('doc_type'),meta.get('pilot_site'),meta.get('language'))]+=1
        with z.open(next(n for n in z.namelist() if n.endswith('/default__vector_store.json'))) as f:
            first=f.read(80000)
        vector=re.search(rb'"embedding_dict"\s*:\s*\{\s*"[^"]+"\s*:\s*(\[[^]]+\])',first)
        sample_dimension=len(json.loads(vector[1])) if vector else None
        local_matches={}
        import hashlib
        for entry in members:
            f=local/Path(entry['name']).name
            if f.is_file() and entry['size']==f.stat().st_size:
                h=hashlib.sha256()
                with z.open(entry['name']) as s:
                    for block in iter(lambda:s.read(1024*1024),b''):
                        h.update(block)
                local_matches[f.name]=h.hexdigest()==sha(f)
    return dict(members=members,index_node_ids=len(index_ids),docstore_nodes=len(doc['docstore/data']),
        index_docstore_id_overlap=len(index_ids & doc['docstore/data'].keys()),
        reference_document_ids=len(doc.get('docstore/ref_doc_info',{})),text_nodes=text_nodes,
        nodes_with_internal_file_paths=internal_paths,distinct_local_file_references=len(file_refs),
        assigned_node_language=dict(languages),node_document_type=dict(types),node_pilot_site=dict(pilots),
        distinct_index_urls=len(sources),sample_vector_dimensions=sample_dimension,
        reference_documents_by_type_site_language=[dict(doc_type=t,pilot_site=s,language=l,documents=n)
            for (t,s,l),n in sorted(document_groups.items())],
        local_index_byte_matches=local_matches),sources

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('release','archive','metadata-out','report-out','index-urls'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    src=a.release/'sources.parquet'
    f=pq.ParquetFile(src)
    raw=f.read(columns=KEEP)
    filtered={}
    for c in KEEP:
        values=raw[c].to_pylist()
        if c=='url':
            flags=[bool(v) and not safe_url(v) for v in values]
        elif c=='title':
            flags=[bool(v) and (len(v)>500 or bool(SECRET.search(v)) or v.startswith(('/home/','file:'))) for v in values]
        elif c in ('id','record_id'):
            flags=[bool(v) and (bool(SECRET.search(v)) or str(v).startswith(('/','file:'))) for v in values]
            require(not any(flags),'Potentially sensitive source identifier')
        else:
            flags=[bool(v) and (len(v)>120 or bool(SECRET.search(v)) or v.startswith(('/','file:'))) for v in values]
        if any(flags):
            from pyarrow import array
            raw=raw.set_column(raw.schema.get_field_index(c),c,array([None if hide else v for v,hide in zip(values,flags)],type=raw[c].type))
        filtered[c]=sum(flags)
    raw=raw.replace_schema_metadata(None)
    with a.metadata_out.open('xb') as file:
        pq.write_table(raw,file)
    verified=pq.read_table(a.metadata_out)
    require(verified.equals(raw) and verified.num_rows==f.metadata.num_rows and verified.column_names==KEEP,
            'Metadata round trip or schema failed')
    require(verified.select(['id','record_id']).equals(f.read(columns=['id','record_id']).replace_schema_metadata(None)),
            'Source identity preservation failed')
    inventory=list(parquets([src,*sorted(a.archive.glob('data/*.parquet')),
                                  *sorted(a.archive.glob('crawl_urls*/data/*.parquet'))]))
    index,urls=audit_index(a.release/'index.zip',a.archive/'index')
    with a.index_urls.open('x') as out:
        out.writelines(u+'\n' for u in sorted(urls))
    audit=dict(parquets=inventory,metadata_fields=KEEP,metadata_rows=verified.num_rows,
        suppressed_values=filtered,metadata_source_language=dict(Counter(verified['source_language'].to_pylist())),
        metadata_sha256=sha(a.metadata_out),public_source_matches_local=sha(src)==sha(a.archive/'data/sources.parquet'),index=index)
    json_out(a.report_out,audit)

if __name__=='__main__':
    main()

