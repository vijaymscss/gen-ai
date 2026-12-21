# Tamil Nadu Government Schemes Chatbot – Completed

Built a terminal-based Graph RAG chatbot that answers questions about Tamil Nadu government schemes using data scraped from [tn.gov.in](https://www.tn.gov.in/scheme_list.php?dep_id=Mg==), FastEmbed, OpenAI and a Neo4j Aura graph database.

The system collects 53 government schemes, extracts structured information, builds a knowledge graph, creates vector embeddings, and combines semantic retrieval with graph traversal to generate context-grounded answers.

## Step 1: Document loading and web scraping

**Files:** `scraper/listing_scraper.py`, `scraper/detail_scraper.py`

- Requests and BeautifulSoup fetch the scheme listing page and individual scheme detail pages.
- Extracts scheme names, departments, districts, beneficiaries, benefits, eligibility, application process and other available information.
- Saves the extracted records as JSON in `data/processed/schemes.json`.
- Collected 53 schemes successfully, with no failed detail pages.

## Step 2: Structured entity extraction

**File:** `graph/entity_extractor.py`

- Extracts structured entities from the scraped JSON.
- Identifies Scheme, Department, District, Beneficiary and Benefit entities.
- Creates relationships between these entities.
- Saves the extracted entities and relationships in `graph_entities.json`.

## Step 3: LLM-based information extraction

**File:** `graph/llm_extractor.py`

- Uses an OpenAI model (`gpt-4o-mini`) to extract information that is difficult to identify using traditional parsing.
- Extracts eligibility conditions, beneficiary preferences, allocation provisions and application authorities.
- Preserves the supporting text as evidence.
- Saves the results in `llm_extractions.json`.

## Step 4: Graph payload generation and relationship mapping

**File:** `graph/merge_extractions.py`

- Combines structured entities and LLM-extracted information into a unified graph payload.
- Converts extracted information into graph nodes and relationships.
- Relationship types include `BELONGS_TO`, `AVAILABLE_IN`, `TARGETS`, `PROVIDES`, `HAS_ELIGIBILITY`, `HAS_PREFERENCE`, `HAS_ALLOCATION` and `HAS_APPLICATION_AUTHORITY`.
- Generates `graph_payload.json` for Neo4j ingestion.

## Step 5: Neo4j graph database ingestion

**Files:** `graph/schema.py`, `graph/ingest.py`

- Creates Neo4j uniqueness constraints and indexes.
- Stores schemes and related entities as graph nodes.
- Uses Cypher `UNWIND` to process multiple records in batches.
- Uses `MERGE` to avoid duplicate nodes and relationships when ingestion scripts are rerun.
- Connects to Neo4j Aura using the Python Neo4j driver.

## Step 6: Text chunking and embedding generation

**File:** `rag/embeddings.py`

- Uses LangChain `RecursiveCharacterTextSplitter` to split scheme information into manageable chunks.
- Configures a chunk size of 500 characters and an overlap of 100 characters.
- Uses FastEmbed with `BAAI/bge-small-en-v1.5` to generate 384-dimensional vector embeddings.
- Stores the generated chunks and embeddings in `scheme_chunks.json`.

## Step 7: Vector storage in Neo4j

**File:** `graph/vector_ingest.py`

- Stores text chunks as `SchemeChunk` nodes in Neo4j.
- Connects each chunk to its corresponding Scheme node using `HAS_CHUNK`.
- Creates a Neo4j vector index on the embedding property.
- Enables semantic similarity search directly within Neo4j.

## Step 8: Semantic vector retrieval

**File:** `rag/retriever.py`

- Converts the user's question into a vector using the same FastEmbed model.
- Searches the Neo4j vector index for semantically similar scheme chunks.
- Retrieves the top matching chunks along with scheme IDs, names, source URLs and similarity scores.

## Step 9: Knowledge graph retrieval

**File:** `rag/graph_retriever.py`

- Takes the schemes identified by vector retrieval.
- Traverses their connected graph nodes using Cypher.
- Retrieves related departments, districts, beneficiaries, benefits, eligibility conditions, preferences, allocations and application authorities.
- Combines semantic search results with structured graph information.

## Step 10: Context building and answer generation

**File:** `rag/generator.py`

- Converts retrieved graph information into a structured context.
- Passes the user question and retrieved context to the OpenAI model.
- Uses system instructions to restrict answers to the retrieved information.
- Distinguishes mandatory eligibility from beneficiary preferences and allocation provisions.
- Includes relevant government scheme source URLs.

## Step 11: End-to-end terminal chatbot

**File:** `rag/main.py`

- Integrates graph retrieval and answer generation into a single application.
- Accepts questions through the terminal.
- Displays the generated answer, retrieved schemes and source URLs.
- Supports multiple questions in an interactive session.

Run the chatbot:

```bash
python -m rag.main
```

## Technology stack

| Component | Technology |
|---|---|
| Web scraping | Requests, BeautifulSoup |
| Data processing | Python, JSON |
| LLM extraction | OpenAI GPT-4o-mini |
| Text splitting | LangChain |
| Embeddings | FastEmbed |
| Embedding model | BAAI/bge-small-en-v1.5 |
| Graph database | Neo4j Aura |
| Vector database/index | Neo4j Vector Index |
| Graph queries | Cypher |
| Answer generation | OpenAI |

## Architecture summary

```text
TN Government Website
        |
        v
Web Scraping
        |
        v
Structured Data Extraction
        |
        v
LLM Information Extraction
        |
        v
Graph Payload Generation
        |
        v
Neo4j Knowledge Graph
        |
        +--------------------+
        |                    |
        v                    v
  Graph Entities       Text Embeddings
        |                    |
        |              Neo4j Vector Index
        |                    |
        +---------+----------+
                  |
                  v
              User Query
                  |
                  v
          Semantic Retrieval
                  |
                  v
           Graph Traversal
                  |
                  v
           Context Building
                  |
                  v
          OpenAI Answer Generation
                  |
                  v
          Terminal Chatbot Response
```

## Current status and next steps

The pipeline components have been implemented. The following items still need verification or further development:

- End-to-end answer quality testing.
- Exact district filtering using structured graph queries.
- Retrieval evaluation with a representative set of questions.
- Validation of LLM-extracted entities and their supporting evidence.

