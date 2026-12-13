# Employee Policy RAG Application — Architecture Guide

## 1. Complete Architecture Overview

This application implements a **Retrieval-Augmented Generation (RAG)** pipeline for querying company HR policy documents. Instead of re-processing PDFs on every run, it separates **indexing** (one-time) from **querying** (fast runtime).

```mermaid
flowchart LR
    A["PDF / TXT Policy Docs<br/>(src/data/)"] --> B["Text Preprocessing & Chunking<br/>(embedding_generator.py)"]
    B --> C["Embedding Generation<br/>(all-MiniLM-L6-v2)"]
    C --> D["Persisted Vector Store<br/>(ChromaDB: data/indexes/chroma)"]
    E["User Question"] --> F["Retriever<br/>(retriever.py)"]
    D --> F
    F --> G["RAG Chain / Prompt<br/>(rag_chain.py)"]
    G --> H["LLM Client<br/>(llm_client.py)"]
    H --> I["Grounded Answer"]
```

### Two-Phase Lifecycle
1. **Indexing Phase (First run or `--reindex`)**:
   - Loads extracted `.txt` policy files from `src/data/extractedData/`.
   - Cleans and normalizes text, splits it into overlapping chunks with metadata, generates 384-dim embeddings, and upserts them into ChromaDB on disk (`data/indexes/chroma`).
2. **Query Phase (Subsequent runs)**:
   - Loads the existing persisted ChromaDB collection directly from disk.
   - Embeds the user's question, retrieves the top-$k$ most similar chunks, and passes them as context to the LLM to generate a grounded answer (or prints the matching excerpts if no LLM API key is set).

---

## 2. Core Concept of Each File

| File | Core Concept |
| :--- | :--- |
| `src/ingestion/text_extractor.py` | **Ingestion**: Extracts raw text from source PDFs into `.txt` files under `src/data/extractedData/`. |
| `src/embeddings/embedding_generator.py` | **Preprocessing, Chunking & Embedding**:<br>- `preprocess_text()`: Unicode `NFKC` normalization, control-character removal, and whitespace cleanup.<br>- `chunk_documents()`: Splits text with `RecursiveCharacterTextSplitter` while preserving `source`/`filename` metadata and adding `chunk_index`.<br>- `get_embedding_model()` & `generate_embeddings()`: Uses `HuggingFaceEmbeddings` (`sentence-transformers/all-MiniLM-L6-v2`) to convert chunks into vectors. |
| `src/vectorstore/vector_store.py` | **Vector Persistence**:<br>- `create_vector_store()`: Generates deterministic SHA-256 IDs (`source + chunk_index`) and upserts chunks + precomputed embeddings into ChromaDB.<br>- `load_vector_store()`: Reopens the persisted ChromaDB collection from disk without re-embedding. |
| `src/retrieval/retriever.py` | **Semantic Search**:<br>- `get_retriever()`: Wraps ChromaDB as a LangChain `VectorStoreRetriever` using similarity search (`k=4` by default).<br>- `retrieve_documents()`: Executes a similarity query and returns the top-$k$ `Document` chunks. |
| `src/llm/llm_client.py` | **LLM Integration**:<br>- `get_llm()`: Loads `OPENAI_API_KEY` (`ChatOpenAI`) or `GOOGLE_API_KEY` (`ChatGoogleGenerativeAI`) from `.env`, returning `None` if unconfigured.<br>- `invokeAPI()`: Direct OpenAI chat-completion call wrapped with LangSmith tracing using `OPENAPIKEY`. |
| `src/chains/rag_chain.py` | **LCEL RAG Orchestration**:<br>- `format_docs()`: Formats retrieved chunks with `[Source: filename]` headers.<br>- `build_rag_chain()`: Chains `retriever | format_docs`, `ChatPromptTemplate`, `llm`, and `StrOutputParser` so answers are strictly grounded in retrieved context. |

---

## 3. How `app.py` Works

`app.py` is the CLI and interactive entry point that ties the entire pipeline together:

1. **Argument Parsing (`main`)**:
   - `--query "..."`: Ask a single question and exit.
   - `--reindex`: Force-rebuild the ChromaDB index from `src/data/extractedData/`.
   - `--k <int>`: Number of chunks to retrieve per query (default: `4`).
2. **Smart Index Loading (`get_or_create_vector_store`)**:
   - Checks if `data/indexes/chroma` already exists and has records (unless `--reindex` is passed).
   - If present, calls `load_vector_store()` for instant startup.
   - Otherwise, runs `load_and_process_directory()` + `create_vector_store()` to build and persist the index.
3. **Answering Queries (`answer_query`)**:
   - If an LLM is available (`get_llm()` returns a model), builds the LCEL chain via `build_rag_chain(retriever, llm)` and prints the generated answer.
   - If no LLM API key is configured, falls back to retrieval-only mode via `retrieve_documents()` and prints the top-$k$ matching policy excerpts.
4. **Interactive Loop**:
   - When `--query` is omitted, enters a `Question:` prompt loop until the user types `exit`, `quit`, or presses `Ctrl+C`/`Ctrl+D`.
