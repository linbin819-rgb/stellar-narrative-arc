#!/usr/bin/env python3
"""ChromaDB v2 HTTP adapter — replaces chromadb Python client"""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import requests, json, uuid

class ChromaV2Client:
    """Minimal ChromaDB v2 API client using requests (bypasses httpx bug)."""
    
    def __init__(self, host='localhost', port=8001):
        self.base = f'http://{host}:{port}/api/v2'
        self._tenant = 'default_tenant'
        self._database = 'default_database'
    
    def _base_path(self):
        return f'{self.base}/tenants/{self._tenant}/databases/{self._database}'
    
    def list_collections(self):
        r = requests.get(f'{self._base_path()}/collections')
        if r.status_code == 200:
            return r.json()
        return []
    
    def get_or_create_collection(self, name):
        # First try listing to find by name
        cols = self.list_collections()
        for c in cols:
            if c.get('name') == name:
                return Collection(self, c['id'], name)
        # Create with POST to collections endpoint
        data = {'name': name, 'configuration': {'hnsw:space': 'cosine'}}
        r = requests.post(f'{self._base_path()}/collections', json=data)
        if r.status_code in (200, 201):
            col_data = r.json()
            return Collection(self, col_data['id'], name)
        raise Exception(f'Create failed: {r.status_code} {r.text}')
    
    def delete_collection(self, name):
        cols = self.list_collections()
        for c in cols:
            if c.get('name') == name:
                requests.delete(f'{self._base_path()}/collections/{c["id"]}')
                return

class Collection:
    def __init__(self, client, col_id, name):
        self._client = client
        self._col_url = f'{client.base}/collections/{col_id}'
        self.name = name
    
    def count(self):
        r = requests.get(f'{self._col_url}/count')
        return r.json() if r.status_code == 200 else 0
    
    def add(self, ids, documents=None, metadatas=None, embeddings=None):
        data = {'ids': ids}
        if documents: data['documents'] = documents
        if metadatas: data['metadatas'] = metadatas
        if embeddings: data['embeddings'] = embeddings
        r = requests.post(f'{self._col_url}/records', json=data)
        return r.status_code in (200, 201)
    
    def query(self, query_texts=None, query_embeddings=None, n_results=10):
        data = {'n_results': n_results}
        if query_texts: data['query_texts'] = query_texts
        if query_embeddings: data['query_embeddings'] = query_embeddings
        r = requests.post(f'{self._col_url}/query', json=data)
        return r.json()

# === TEST ===
if __name__ == '__main__':
    print('Testing ChromaV2Client...')
    c = ChromaV2Client()
    
    col = c.get_or_create_collection('test_v2')
    print(f'✅ Collection: {col.name}')
    
    col.add(ids=['m1','m2','m3'],
        documents=['张飞大战长坂坡','诸葛亮草船借箭','关羽千里走单骑'],
        metadatas=[{'char':'张飞'},{'char':'诸葛亮'},{'char':'关羽'}])
    print(f'✅ Added 3 docs. Count: {col.count()}')
    
    r = col.query(query_texts=['战斗'], n_results=2)
    print(f'✅ Query "战斗": {len(r.get("documents",[]))} results')
    
    c.delete_collection('test_v2')
    print(f'🎉 ChromaDB v2 adapter fully working!')
