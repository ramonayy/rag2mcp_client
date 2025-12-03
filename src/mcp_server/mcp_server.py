import logging
import os
from contextlib import asynccontextmanager

import numpy as np
import torch
from dotenv import load_dotenv
from pgvector import Vector
from sentence_transformers import SentenceTransformer

from src.database.db import database_connect
from src.mcp_server.mcp_state import ragMCP

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

load_dotenv()

@asynccontextmanager
async def lifespan(mcp2rag_server: ragMCP):
    logger.info("mcp server started.")

    embedding_model = SentenceTransformer(os.getenv("EMBEDDING_MODEL"))
    await mcp2rag_server.state.set("embedding_model", embedding_model)
    logger.info("Embedding model loaded.")

    pool_generator = database_connect(True)
    await mcp2rag_server.state.set("pool_generator", pool_generator)
    logger.info("Database Pool initialized.")

    resources = await mcp2rag_server.get_resource_templates()
    logger.info(f"Available resources: {resources}.")

    yield
    logger.info("mcp server stopped.")

mcp2rag_server = ragMCP(
    name="rag2mcp",
    lifespan=lifespan
)

@mcp2rag_server.resource("resource://rag/{search_query}{?ids}", mime_type="text/plain")
async def retrieve(search_query: str, ids: str = "") -> str:
    """Retrieve documentation sections from a database based on a search query.
    Args:
        ids: The document ids to retrieve.
        search_query: The search query.
    """
    id_list = [int(x) for x in ids.split(",")] if ids else []

    logger.info(f"Document ids: {id_list}")

    logger.info(f"Create embedding for {search_query}")
    with torch.no_grad():
        embedder = await mcp2rag_server.state.get("embedding_model")
        sq_embedding= embedder.encode(search_query)
        embedding_array = sq_embedding / np.linalg.norm(sq_embedding)
        vector_str = '[' + ','.join(f'{x:.6f}' for x in embedding_array) + ']'

    pool_generator = await mcp2rag_server.state.get("pool_generator")
    async with pool_generator as pool:
        rows = await pool.fetch(
            'SELECT id, title, content, '
            '1 - (embedding <#> $1) AS cosine_similarity '
            'FROM doc_sections '
            'WHERE doc_sections.id = ANY($2) '
            'ORDER BY embedding <-> $1 '
            'LIMIT 1',
            vector_str,
            id_list
        )
        return '\n\n'.join(
            f'# Document name: {row["title"]} (similarity: {row["cosine_similarity"]:.4f})\n\n{row["content"]}\n'
            for row in rows
        )

if __name__ == "__main__":
    mcp2rag_server.run()