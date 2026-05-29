"""Mosaic AI Vector Search — mutual fund prospectus embeddings (Step 2)."""

from vector_search.config import VectorSearchConfig
from vector_search.prospectus_vector_search import (
    ProspectusVectorSearchProvisioner,
    ProvisionResult,
)

__all__ = [
    "VectorSearchConfig",
    "ProspectusVectorSearchProvisioner",
    "ProvisionResult",
]
