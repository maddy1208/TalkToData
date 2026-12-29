"""Future extensibility interfaces for TalkToData Phase 2.

IMPORTANT STATUS NOTICE:
None of the research components below (LLM inference, LoRA fine-tuning,
RAG schema retrieval, ChromaDB/FAISS vector stores, or Spider/WikiSQL
benchmark evaluation) are implemented in Basic Working Prototype V1.

These abstract base classes define clean contracts so future contributors
can swap in Phase-2 modules without rewriting the Streamlit UI, SQL
validator, or controlled SQLite execution layer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Sequence

from modules.schema_extractor import TableSchema
from modules.text_to_sql import GeneratedQuery


class BaseTextToSQLModel(ABC):
    """Contract for future LLM-based Text-to-SQL generators (e.g., Llama 3, Mistral)."""

    @abstractmethod
    def generate_sql(
        self,
        question: str,
        schemas: Sequence[TableSchema],
        examples: Sequence[Dict[str, str]] | None = None,
    ) -> GeneratedQuery:
        """Return a parameterized GeneratedQuery derived from the schema and question."""


class BaseSchemaRetriever(ABC):
    """Contract for future RAG-based schema retrieval (embeddings + metadata filter)."""

    @abstractmethod
    def index_schemas(self, schemas: Sequence[TableSchema]) -> None:
        """Embed and store schema descriptions for semantic lookup."""

    @abstractmethod
    def retrieve_relevant(self, question: str, top_k: int = 3) -> List[TableSchema]:
        """Return the top-k most relevant tables for a user question."""


class BaseVectorStore(ABC):
    """Contract for future ChromaDB or FAISS vector database integrations."""

    @abstractmethod
    def add_documents(self, ids: List[str], texts: List[str], metadatas: List[Dict[str, Any]]) -> None:
        """Store embedded text chunks and metadata."""

    @abstractmethod
    def similarity_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve semantically similar documents."""


@dataclass
class BenchmarkMetrics:
    """Standard evaluation metrics for Spider and WikiSQL benchmarks."""

    dataset_name: str
    total_examples: int
    execution_accuracy: float
    exact_match_accuracy: float


class BaseBenchmarkEvaluator(ABC):
    """Contract for future Spider / WikiSQL automated evaluation runners."""

    @abstractmethod
    def evaluate(self, model: BaseTextToSQLModel, dataset_path: str) -> BenchmarkMetrics:
        """Compute Execution Accuracy (EX) and Exact-Match Accuracy (EM)."""


class FutureLLMAdapterPlaceholder(BaseTextToSQLModel):
    """Explicit placeholder proving LLM/LoRA is NOT implemented in Baseline V1."""

    def generate_sql(
        self,
        question: str,
        schemas: Sequence[TableSchema],
        examples: Sequence[Dict[str, str]] | None = None,
    ) -> GeneratedQuery:
        raise NotImplementedError(
            "LLM / LoRA SQL generation is planned for Phase 2 and is not implemented "
            "in TalkToData Basic V1. Use TextToSQLConverter (rule-based) instead."
        )
