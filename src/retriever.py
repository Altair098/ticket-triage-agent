"""
Knowledge base retrieval using TF-IDF cosine similarity.

TF-IDF is used instead of a neural embedding model because this environment
has no access to model hosts (e.g. Hugging Face) at build time. In a
production deployment this module would be swapped for a sentence-embedding
model or a managed vector store without changing the interface below.
"""

import glob
import os

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class KnowledgeBaseRetriever:
    def __init__(self, kb_dir):
        self.kb_dir = kb_dir
        self.doc_names = []
        self.doc_texts = []
        self._load_documents()
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.doc_matrix = self.vectorizer.fit_transform(self.doc_texts)

    def _load_documents(self):
        paths = sorted(glob.glob(os.path.join(self.kb_dir, "*.md")))
        for path in paths:
            with open(path, "r", encoding="utf-8") as f:
                self.doc_names.append(os.path.basename(path))
                self.doc_texts.append(f.read())

    def retrieve(self, query, top_k=2):
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.doc_matrix)[0]
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        results = []
        for idx in ranked[:top_k]:
            results.append({
                "doc_name": self.doc_names[idx],
                "text": self.doc_texts[idx],
                "score": float(scores[idx]),
            })
        return results
