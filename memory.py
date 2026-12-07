import chromadb
import uuid
import os
from typing import Dict, Any

class DocumentMemory:
    def __init__(self, persist_directory: str = "./chroma_db"):
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        self.collection = self.client.get_or_create_collection(
            name="verified_documents"
        )

    def store_document(self, doc_type: str, extracted_data: Dict[str, Any], text_content: str) -> str:
        doc_id = str(uuid.uuid4())
        
        metadata = {
            "doc_type": doc_type,
            "name": str(extracted_data.get("name", "")),
            "id_number": str(extracted_data.get("id_number", "")),
            "dob": str(extracted_data.get("dob", ""))
        }
        
        self.collection.add(
            documents=[text_content],
            metadatas=[metadata],
            ids=[doc_id]
        )
        return doc_id
        
    def find_similar_documents(self, query_text: str, n_results: int = 1):
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        return results

    def search_by_id(self, id_number: str):
        results = self.collection.get(
            where={"id_number": id_number}
        )
        return results

# Singleton instance
memory_store = DocumentMemory()
