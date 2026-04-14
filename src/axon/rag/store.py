from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from pathlib import Path
from axon.utils.logger import logger
import hashlib
import json
from pathlib import Path


class VectorStore:

    def __init__(
        self,
        collection_name: str,
        embedding: Embeddings,
        persist_dir: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        self.store = Chroma(
            collection_name=collection_name,
            embedding_function=embedding,
            persist_directory=persist_dir,
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        self._ingested_hashes: set[str] = set()
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = Path(persist_dir) / "ingest_manifest.json"
        self.manifest = self._load_manifest()

    def _load_manifest(self) -> dict:
        if not self.manifest_path.exists():
            return {}
        try:
            return json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except Exception:
            logger.warning("[rag] manifest is invalid, rebuilding from empty")
            return {}

    def _save_manifest(self):
        self.manifest_path.write_text(
            json.dumps(self.manifest, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def get_retriever(self, k: int = 4):
        return self.store.as_retriever(search_kwargs={"k": k})

    def ingest_file(self, path: Path):
        content = path.read_text(encoding="utf-8")
        file_hash = hashlib.md5(content.encode("utf-8")).hexdigest()
        source = str(path.resolve())

        old = self.manifest.get(source)
        if old and old.get("hash") == file_hash:
            logger.info(f"[rag] skip unchanged: {path.name}")
            return

        docs = [Document(page_content=content, metadata={"source": source})]
        chunks = self.splitter.split_documents(docs)

        if not chunks:
            logger.info(f"[rag] no chunks produced: {path.name}")
            return

        # 如果这个文件之前 ingest 过，而且内容变了，先删旧内容
        if old:
            try:
                self.store.delete(where={"source": source})
                logger.info(f"[rag] removed old chunks for: {path.name}")
            except Exception as e:
                logger.warning(
                    f"[rag] failed to delete old chunks for {path.name}: {e}")

        self.store.add_documents(chunks)

        self.manifest[source] = {
            "hash": file_hash,
            "chunks": len(chunks),
        }
        self._save_manifest()

        logger.info(f"[rag] ingested {path.name} ({len(chunks)} chunks)")

    def ingest_directory(
            self,
            directory: Path,
            extensions: tuple = (".txt", ".md", ".py"),
    ):
        for f in sorted(directory.rglob("*")):
            if f.is_file() and f.suffix in extensions:
                try:
                    self.ingest_file(f)
                except Exception as e:
                    logger.error(f"[rag] failed to ingest {f}: {e}")
