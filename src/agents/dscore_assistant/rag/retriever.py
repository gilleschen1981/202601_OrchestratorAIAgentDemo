"""Document Retriever for RAG - retrieves relevant documents for queries."""

import logging
import re
from typing import Optional

from agents.dscore_assistant.rag.document_store import Document, DocumentStore

logger = logging.getLogger(__name__)


class DocumentRetriever:
    """Simple keyword-based document retriever.

    This is a basic implementation using keyword matching.
    For production, consider using:
    - Embedding-based similarity search (with sentence-transformers)
    - BM25 ranking
    - Hybrid search (keyword + semantic)
    """

    def __init__(self, document_store: DocumentStore):
        """Initialize retriever with document store.

        Args:
            document_store: Document store to search
        """
        self._store = document_store

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        category: Optional[str] = None,
    ) -> list[Document]:
        """Retrieve relevant documents for a query.

        Args:
            query: User query
            top_k: Maximum number of documents to return
            category: Optional category filter

        Returns:
            List of relevant documents, ranked by relevance
        """
        documents = self._store.list_documents(category=category)

        if not documents:
            return []

        # Score each document
        scored_docs = []
        for doc in documents:
            score = self._calculate_relevance(query, doc)
            if score > 0:
                scored_docs.append((doc, score))

        # Sort by score descending
        scored_docs.sort(key=lambda x: x[1], reverse=True)

        # Return top_k documents
        results = [doc for doc, _ in scored_docs[:top_k]]

        logger.info(
            f"Retrieved {len(results)} documents for query: {query[:50]}..."
        )

        return results

    def _calculate_relevance(self, query: str, document: Document) -> float:
        """Calculate relevance score between query and document.

        Uses simple keyword matching with TF-like scoring.

        Args:
            query: User query
            document: Document to score

        Returns:
            Relevance score (higher is better)
        """
        # Normalize query and document text
        query_lower = query.lower()
        title_lower = document.title.lower()
        content_lower = document.content.lower()

        # Extract keywords from query (simple tokenization)
        keywords = self._extract_keywords(query_lower)

        if not keywords:
            return 0.0

        score = 0.0

        for keyword in keywords:
            # Title matches are weighted higher
            if keyword in title_lower:
                score += 3.0

            # Count occurrences in content
            content_matches = content_lower.count(keyword)
            score += min(content_matches * 0.5, 2.0)  # Cap at 2.0 per keyword

        # Normalize by number of keywords
        normalized_score = score / len(keywords)

        return normalized_score

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract keywords from text.

        Filters out common stop words and short words.

        Args:
            text: Input text

        Returns:
            List of keywords
        """
        # Chinese and English stop words
        stop_words = {
            "的", "是", "在", "了", "和", "与", "或", "我", "你", "他", "她", "它",
            "这", "那", "有", "为", "以", "到", "把", "被", "让", "给", "从",
            "怎么", "如何", "什么", "哪个", "哪些", "可以", "能够", "需要",
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "have", "has", "had", "do", "does", "did", "will", "would",
            "could", "should", "may", "might", "can", "to", "of", "in",
            "for", "on", "with", "at", "by", "from", "as", "into", "through",
            "how", "what", "which", "who", "where", "when", "why",
        }

        # Simple tokenization for Chinese and English
        # Split on whitespace and common punctuation
        tokens = re.split(r'[\s,，。！？、；：""''（）\[\]{}]+', text)

        # Filter keywords
        keywords = []
        for token in tokens:
            token = token.strip()
            if len(token) >= 2 and token not in stop_words:
                keywords.append(token)

        return keywords

    def format_context(self, documents: list[Document]) -> str:
        """Format retrieved documents as context for LLM.

        Args:
            documents: List of documents

        Returns:
            Formatted context string
        """
        if not documents:
            return "No relevant documents found."

        context_parts = ["The following are relevant reference documents:\n"]

        for i, doc in enumerate(documents, 1):
            context_parts.append(f"### Document {i}: {doc.title}")
            context_parts.append(f"Category: {doc.category}")
            context_parts.append(doc.content)
            context_parts.append("")  # Empty line between documents

        return "\n".join(context_parts)
