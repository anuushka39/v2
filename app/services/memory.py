
import asyncio
import logging
from pathlib import Path

import chromadb
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings
from app.repositories.messages import MessageRepository


logger = logging.getLogger(__name__)

CHROMA_DIR = Path(__file__).resolve().parents[2] / "data" / "chroma"

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768

INDEX_BATCH_SIZE = 64
MEMORY_CHUNK_SIZE = 1000
MEMORY_CHUNK_OVERLAP = 150

DEFAULT_MEMORY_RESULTS = 4


class MemoryService:

    _client = None
    _document_embeddings = None
    _query_embeddings = None

    _stores = {}
    _locks = {}

    _splitter = RecursiveCharacterTextSplitter(
        chunk_size=MEMORY_CHUNK_SIZE,
        chunk_overlap=MEMORY_CHUNK_OVERLAP,
    )

    @classmethod
    def _get_lock(cls, user_id: int):
        if user_id not in cls._locks:
            cls._locks[user_id] = asyncio.Lock()

        return cls._locks[user_id]

    @classmethod
    def _get_client(cls):
        if cls._client is None:
            CHROMA_DIR.mkdir(parents=True, exist_ok=True)

            cls._client = chromadb.PersistentClient(
                path=str(CHROMA_DIR)
            )

        return cls._client

    @classmethod
    def _get_embeddings(cls):
        if cls._document_embeddings is None:
            cls._document_embeddings = GoogleGenerativeAIEmbeddings(
                model=EMBEDDING_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=EMBEDDING_DIMENSIONS,
            )

        if cls._query_embeddings is None:
            cls._query_embeddings = GoogleGenerativeAIEmbeddings(
                model=EMBEDDING_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=EMBEDDING_DIMENSIONS,
            )

        return cls._document_embeddings, cls._query_embeddings

    @classmethod
    def _get_store(cls, user_id: int):
        if user_id in cls._stores:
            return cls._stores[user_id]

        client = cls._get_client()

        collection_name = f"vitamind_user_{user_id}"

        collection = client.get_or_create_collection(
            name=collection_name,
            metadata={
                "last_indexed_message_id": 0,
                "schema_version": 1,
            },
        )

        # Chroma stores vectors and opaque message references.
        # It does not store plaintext conversation content.
        vectorstore = Chroma(
            client=client,
            collection_name=collection_name,
            embedding_function=None,
        )

        cls._stores[user_id] = (collection, vectorstore)

        return collection, vectorstore

    @classmethod
    async def _index_messages(cls, collection, user_id: int, messages: list):

        document_embeddings, _ = cls._get_embeddings()

        chunk_texts = []
        chunk_ids = []
        metadatas = []
        stored_documents = []

        for message in messages:

            if not message.content or not message.content.strip():
                continue

            # Preserve role information in the embedding input.
            text = f"User: {message.content}"

            chunks = cls._splitter.split_text(text)

            for chunk_index, chunk in enumerate(chunks):

                chunk_id = f"{message.id}_{chunk_index}"

                chunk_texts.append(chunk)
                chunk_ids.append(chunk_id)

                # Store only an opaque reference, never plaintext.
                stored_documents.append(
                    f"conversation_message:{message.id}"
                )

                metadatas.append({
                    "user_id": user_id,
                    "message_id": message.id,
                    "role": message.role,
                    "chunk_index": chunk_index,
                })

        if not chunk_texts:
            return

        # Google embedding requests are batched to avoid oversized calls.
        for start in range(0, len(chunk_texts), INDEX_BATCH_SIZE):

            end = start + INDEX_BATCH_SIZE

            batch_texts = chunk_texts[start:end]

            vectors = await document_embeddings.aembed_documents(
                batch_texts
            )

            await asyncio.to_thread(
                collection.upsert,
                ids=chunk_ids[start:end],
                embeddings=vectors,
                documents=stored_documents[start:end],
                metadatas=metadatas[start:end],
            )

    @classmethod
    async def sync_user_messages(
        cls,
        db,
        user_id: int,
    ) -> None:
        """
        Index historical messages on first use and subsequently
        index only messages newer than the last successful index.
        """

        async with cls._get_lock(user_id):

            collection, _ = await asyncio.to_thread(
                cls._get_store,
                user_id,
            )

            metadata = collection.metadata or {}

            last_indexed_id = int(
                metadata.get("last_indexed_message_id", 0)
            )

            while True:

                messages = await MessageRepository.get_for_memory(
                    db=db,
                    user_id=user_id,
                    after_id=last_indexed_id,
                    limit=INDEX_BATCH_SIZE,
                )

                if not messages:
                    break

                await cls._index_messages(
                    collection,
                    user_id,
                    messages,
                )

                # Advance the checkpoint only after successful indexing.
                last_indexed_id = messages[-1].id

                updated_metadata = {
                    **metadata,
                    "last_indexed_message_id": last_indexed_id,
                }

                await asyncio.to_thread(
                    collection.modify,
                    metadata=updated_metadata,
                )

                metadata = updated_metadata

    @classmethod
    async def search(
        cls,
        user_id: int,
        query: str,
        k: int = DEFAULT_MEMORY_RESULTS,
    ) -> list[int]:

        if not query or not query.strip():
            return []

        async with cls._get_lock(user_id):

            collection, vectorstore = await asyncio.to_thread(
                cls._get_store,
                user_id,
            )

            if collection.count() == 0:
                return []

            _, query_embeddings = cls._get_embeddings()

            query_vector = await query_embeddings.aembed_query(
                query
            )

            # Retrieve extra chunks because several chunks may belong
            # to the same original conversation message.
            results = await asyncio.to_thread(
                vectorstore.similarity_search_by_vector_with_relevance_scores,
                query_vector,
                k=k * 3,
                filter={"user_id": user_id},
            )

            message_ids = []
            seen = set()

            for document, distance in results:

                message_id = document.metadata.get("message_id")

                if message_id is None or message_id in seen:
                    continue

                seen.add(message_id)
                message_ids.append(int(message_id))

                if len(message_ids) >= k:
                    break

            return message_ids
