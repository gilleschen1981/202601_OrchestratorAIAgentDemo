"""Document management endpoints for RAG."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from agents.dscore_assistant.rag import DocumentStore, Document
from agents.dscore_assistant.api.dependencies import get_document_store

router = APIRouter(prefix="/documents", tags=["Documents"])


class DocumentCreate(BaseModel):
    """Request model for creating a document."""

    id: str
    title: str
    content: str
    category: str = "general"
    metadata: dict = {}


class DocumentResponse(BaseModel):
    """Response model for a document."""

    id: str
    title: str
    content: str
    category: str
    metadata: dict


class DocumentListResponse(BaseModel):
    """Response model for document list."""

    documents: list[DocumentResponse]
    total: int


@router.post("", response_model=DocumentResponse)
async def add_document(
    doc: DocumentCreate,
    store: DocumentStore = Depends(get_document_store),
) -> DocumentResponse:
    """Add a document to the knowledge base.

    Args:
        doc: Document to add
        store: Document store instance

    Returns:
        Created document
    """
    document = Document(
        id=doc.id,
        title=doc.title,
        content=doc.content,
        category=doc.category,
        metadata=doc.metadata,
    )
    store.add_document(document)
    return DocumentResponse(
        id=document.id,
        title=document.title,
        content=document.content,
        category=document.category,
        metadata=document.metadata,
    )


@router.post("/batch", response_model=DocumentListResponse)
async def add_documents_batch(
    docs: list[DocumentCreate],
    store: DocumentStore = Depends(get_document_store),
) -> DocumentListResponse:
    """Add multiple documents to the knowledge base.

    Args:
        docs: List of documents to add
        store: Document store instance

    Returns:
        List of created documents
    """
    documents = [
        Document(
            id=doc.id,
            title=doc.title,
            content=doc.content,
            category=doc.category,
            metadata=doc.metadata,
        )
        for doc in docs
    ]
    store.add_documents(documents)
    return DocumentListResponse(
        documents=[
            DocumentResponse(
                id=d.id,
                title=d.title,
                content=d.content,
                category=d.category,
                metadata=d.metadata,
            )
            for d in documents
        ],
        total=len(documents),
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    category: Optional[str] = None,
    store: DocumentStore = Depends(get_document_store),
) -> DocumentListResponse:
    """List all documents in the knowledge base.

    Args:
        category: Optional category filter
        store: Document store instance

    Returns:
        List of documents
    """
    documents = store.list_documents(category=category)
    return DocumentListResponse(
        documents=[
            DocumentResponse(
                id=d.id,
                title=d.title,
                content=d.content,
                category=d.category,
                metadata=d.metadata,
            )
            for d in documents
        ],
        total=len(documents),
    )


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    store: DocumentStore = Depends(get_document_store),
) -> DocumentResponse:
    """Get a document by ID.

    Args:
        doc_id: Document ID
        store: Document store instance

    Returns:
        Document
    """
    document = store.get_document(doc_id)
    if not document:
        raise HTTPException(status_code=404, detail=f"Document not found: {doc_id}")
    return DocumentResponse(
        id=document.id,
        title=document.title,
        content=document.content,
        category=document.category,
        metadata=document.metadata,
    )


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: str,
    store: DocumentStore = Depends(get_document_store),
) -> dict:
    """Delete a document by ID.

    Args:
        doc_id: Document ID
        store: Document store instance

    Returns:
        Success message
    """
    if not store.delete_document(doc_id):
        raise HTTPException(status_code=404, detail=f"Document not found: {doc_id}")
    return {"message": f"Document {doc_id} deleted"}


@router.delete("")
async def clear_documents(
    store: DocumentStore = Depends(get_document_store),
) -> dict:
    """Clear all documents from the knowledge base.

    Args:
        store: Document store instance

    Returns:
        Success message
    """
    store.clear()
    return {"message": "All documents cleared"}


@router.post("/reload-mock")
async def reload_mock_documents(
    store: DocumentStore = Depends(get_document_store),
) -> dict:
    """Reload mock documents (for testing).

    Args:
        store: Document store instance

    Returns:
        Success message
    """
    store.reload_mock_documents()
    documents = store.list_documents()
    return {"message": "Mock documents reloaded", "count": len(documents)}
