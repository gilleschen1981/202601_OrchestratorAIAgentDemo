"""Document Store for RAG - stores and manages documents."""

import logging
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class Document:
    """Represents a document in the store."""

    id: str
    title: str
    content: str
    category: str = "general"
    metadata: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert document to dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "category": self.category,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
        }


class DocumentStore:
    """In-memory document store with mock documents.

    This is a simple implementation for POC. In production, consider using:
    - Vector database (Pinecone, Weaviate, Chroma, etc.)
    - Elasticsearch
    - PostgreSQL with pgvector
    """

    def __init__(self):
        """Initialize document store with mock documents."""
        self._documents: dict[str, Document] = {}
        self._load_mock_documents()

    def _load_mock_documents(self):
        """Load mock documents for testing."""
        mock_docs = [
            Document(
                id="doc_patient_search",
                title="Patient Search Guide",
                category="patient_management",
                content="""# Patient Search Feature

## Overview
The DSCore platform provides powerful patient search functionality to help you quickly find the patient information you need.

## Search Methods
1. **Name Search**: Enter patient name (supports fuzzy matching)
2. **Phone Search**: Enter patient phone number
3. **Medical Record Number Search**: Enter patient's unique medical record number

## Steps
1. Click "Patient Management" on the main interface
2. Enter keywords in the search box
3. System automatically displays matching results
4. Click on a patient card to view details

## FAQ
Q: What if I can't find a patient?
A: Please check if the input is correct and try using different search criteria. If it's a new patient, you need to create a patient file first.
""",
            ),
            Document(
                id="doc_order_workflow",
                title="Order Workflow",
                category="order_management",
                content="""# Order Management Workflow

## Order Status Description
- **Draft**: Order created, waiting for information completion
- **Pending Review**: Submitted, waiting for lab review
- **In Design**: Lab is working on restoration design
- **Pending Confirmation**: Design completed, waiting for doctor confirmation
- **In Production**: Design confirmed, in production
- **Shipped**: Restoration has been shipped
- **Completed**: Order completed

## Order Creation Process
1. Select patient (create if not exists)
2. Select restoration type (Crown/Bridge/Implant/Orthodontics, etc.)
3. Upload digital impression (intraoral scan file)
4. Fill in prescription information
5. Select dental lab
6. Submit order

## Notes
- Ensure intraoral scan files are complete and clear
- Prescription information must be complete
- Recommend uploading patient intraoral photos to assist design
""",
            ),
            Document(
                id="doc_digital_impression",
                title="Digital Impression Upload Guide",
                category="digital_workflow",
                content="""# Digital Impression Upload

## Supported File Formats
- STL (Standard Tessellation Language)
- PLY (Polygon File Format)
- OBJ (3D Object File)
- DCM (DICOM format, for CBCT)

## Upload Steps
1. Click "Upload Impression" on the order page
2. Select file type
3. Drag and drop or select files to upload
4. Wait for file processing to complete
5. Preview and save after confirmation

## File Requirements
- Single file should not exceed 100MB
- Recommend high-precision scanning (≤50 microns)
- Ensure occlusal relationship is complete
- Recommend uploading opposing arch scan as well

## Scanning Tips
- Keep the oral cavity dry
- Start scanning from the occlusal surface
- Ensure preparation margins are clear
- Scanning results are better when gingiva is healthy
""",
            ),
            Document(
                id="doc_cbct_integration",
                title="CBCT Image Integration",
                category="imaging",
                content="""# CBCT Image Integration

## Feature Description
DSCore supports CBCT image upload and viewing for implant planning and complex case analysis.

## Supported CBCT Devices
- KaVo CBCT
- Planmeca
- Sirona
- Other DICOM-compliant devices

## Upload Process
1. Export DICOM files from CBCT device
2. Select "Image Management" in DSCore
3. Click "Upload CBCT"
4. Select DICOM folder
5. Wait for upload and processing

## Registration with Intraoral Scan Data
1. Upload CBCT data
2. Upload corresponding intraoral scan data
3. System performs automatic registration
4. Manual fine-tuning (if needed)
5. Confirm registration result

## Implant Planning
After registration is complete, you can:
- Plan implant positions
- Analyze bone volume
- Design surgical guides
""",
            ),
            Document(
                id="doc_case_design",
                title="Case Design Review",
                category="design",
                content="""# Case Design Review

## Design Process
1. Lab receives order
2. Performs CAD design
3. Uploads design proposal
4. Doctor reviews

## Review Points
- **Marginal Fit**: Check if restoration margins fit properly
- **Occlusal Relationship**: Check occlusal contact points
- **Proximal Contact**: Check interproximal contacts
- **Contour**: Check if restoration contour is natural
- **Color Match**: Confirm shade matching result

## Review Operations
1. Open design preview
2. Rotate to view from all angles
3. Use measurement tools to check
4. Add modification comments (if needed)
5. Confirm or reject design

## Common Modification Requests
- Adjust occlusal surface morphology
- Modify proximal contact point position
- Adjust margin position
- Modify cervical margin contour
""",
            ),
        ]

        for doc in mock_docs:
            self._documents[doc.id] = doc

        logger.info(f"Loaded {len(mock_docs)} mock documents")

    def add_document(self, document: Document) -> Document:
        """Add a document to the store.

        Args:
            document: Document to add

        Returns:
            Added document
        """
        self._documents[document.id] = document
        logger.info(f"Added document: {document.id} - {document.title}")
        return document

    def add_documents(self, documents: list[Document]) -> list[Document]:
        """Add multiple documents to the store.

        Args:
            documents: List of documents to add

        Returns:
            List of added documents
        """
        for doc in documents:
            self._documents[doc.id] = doc
        logger.info(f"Added {len(documents)} documents")
        return documents

    def get_document(self, doc_id: str) -> Optional[Document]:
        """Get a document by ID.

        Args:
            doc_id: Document ID

        Returns:
            Document if found, None otherwise
        """
        return self._documents.get(doc_id)

    def delete_document(self, doc_id: str) -> bool:
        """Delete a document by ID.

        Args:
            doc_id: Document ID

        Returns:
            True if deleted, False if not found
        """
        if doc_id in self._documents:
            del self._documents[doc_id]
            logger.info(f"Deleted document: {doc_id}")
            return True
        return False

    def list_documents(self, category: Optional[str] = None) -> list[Document]:
        """List all documents, optionally filtered by category.

        Args:
            category: Optional category filter

        Returns:
            List of documents
        """
        docs = list(self._documents.values())
        if category:
            docs = [d for d in docs if d.category == category]
        return docs

    def clear(self):
        """Clear all documents."""
        self._documents.clear()
        logger.info("Cleared all documents")

    def reload_mock_documents(self):
        """Reload mock documents (useful for testing)."""
        self.clear()
        self._load_mock_documents()
