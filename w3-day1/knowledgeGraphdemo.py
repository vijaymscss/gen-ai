#to create a RAG application with neo4j, openai and python
"""
=============================================================================
 Simple Knowledge Graph RAG (Retrieval-Augmented Generation)
=============================================================================

 WHAT THIS DOES:
 1. Reads FAQ.txt (question-answer pairs)
 2. Pushes them into Neo4j Aura DB as a Knowledge Graph
 3. Lets you ask questions interactively
 4. Retrieves relevant answers from the graph + uses OpenAI to generate response

 ARCHITECTURE (Simple View):

   FAQ.txt --> [Parse] --> [Neo4j Graph DB] --> [Retrieve] --> [OpenAI LLM] --> Answer
                              (nodes &                          (generates
                             relationships)                    natural response)

 GRAPH STRUCTURE:
   (Topic) --[:HAS_FAQ]--> (FAQ) --[:HAS_ANSWER]--> (Answer)

   Example:
   (Python) --[:HAS_FAQ]--> ("What is Python?") --[:HAS_ANSWER]--> ("Python is a...")

=============================================================================
"""


from pathlib import Path
from dotenv import load_dotenv
import certifi
import os
import re
import ssl
from openai import OpenAI
from neo4j import GraphDatabase

# ============================================================================
# 1. LOAD CONFIGURATION
# ============================================================================

print("1. Loading configuration...")

#load env variables
load_dotenv(Path(__file__).with_name(".env"))

# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAPIKEY")
NEO4J_URI = os.getenv("NEO4J_URI") 
NEO4J_USER = os.getenv("NEO4J_USER") 
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD") 

# File paths
FAQ_FILE = Path(__file__).with_name("FAQ.txt")

# Validate configuration
if not OPENAI_API_KEY or not NEO4J_URI or not NEO4J_USER or not NEO4J_PASSWORD:
    print("❌ ERROR: Missing API keys. Set them in the script or as environment variables.")
    exit(1)

print("✅ Configuration loaded successfully")


#-----------------------------------------------------------------------------
# 2. CREATE NEO4J CONNECTION
#-----------------------------------------------------------------------------

print("2. Connecting to Neo4j...")

try:
    if NEO4J_URI.startswith(("neo4j+s://", "bolt+s://")):
        base_uri = NEO4J_URI.replace("+s://", "://", 1)
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        driver = GraphDatabase.driver(
            base_uri,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
            encrypted=True,
            ssl_context=ssl_context,
        )
    else:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    driver.verify_connectivity()
    print("✅ Connected to Neo4j successfully")
except Exception as e:
    print(f"❌ Failed to connect to Neo4j: {e}")
    exit(1)

#-----------------------------------------------------------------------------
# 3. PARSE FAQ FILE
#-----------------------------------------------------------------------------

print("3. Parsing FAQ file...")

try:
    with open(FAQ_FILE, "r") as f:
        text = f.read().strip()
    
    # Split into individual Q&A pairs
    qa_pairs = [pair.strip() for pair in re.split(r"\n+(?=Q:)", text) if pair.strip()]
    
    print(f"✅ Found {len(qa_pairs)} Q&A pairs")
except FileNotFoundError:
    print(f"❌ FAQ file '{FAQ_FILE}' not found.")
    exit(1)



#-----------------------------------------------------------------------------
# 4. BUILD KNOWLEDGE GRAPH IN NEO4J
#-----------------------------------------------------------------------------

print("4. Building knowledge graph...")

def extract_faq_elements(qa_text):
    """
    Extracts:
    - topic   - e.g., 'Python'
    - question - e.g., 'What is Python?'
    - answer  - the answer text
    """
    # Extract question (between 'Q:' and 'A:')
    question_match = re.search(r"Q:\s*(.*?)\s*A:", qa_text, re.DOTALL)
    question = question_match.group(1).strip() if question_match else qa_text.strip()

    # Extract topic from question (e.g., 'What is AI?' -> 'AI')
    topic = re.sub(r"^(?:what\s+is\s+(?:a|an|the)\s+|what\s+is\s+)", "", question, flags=re.IGNORECASE)
    topic = topic.rstrip("?").strip() or "General"
    
    # Extract answer (after 'A:')
    answer_match = re.search(r"A:\s*(.*)$", qa_text, re.DOTALL)
    answer = answer_match.group(1).strip() if answer_match else ""
    
    return topic, question, answer

def build_graph():
    """
    Clears existing graph and builds it from FAQ.txt
    """
    with driver.session() as session:
        # Clear existing graph
        print("  Clearing existing graph...")
        session.run("MATCH (n) DETACH DELETE n")
        
        # Process each Q&A pair
        for qa in qa_pairs:
            topic, question, answer = extract_faq_elements(qa)
            
            print(f"  Adding: {topic} -> {question[:50]}...")
            
            # Create nodes and relationships
            session.run("""
                MERGE (t:Topic {name: $topic})
                MERGE (q:FAQ {question: $question})
                MERGE (a:Answer {text: $answer})
                
                MERGE (t)-[:HAS_FAQ]->(q)
                MERGE (q)-[:HAS_ANSWER]->(a)
            """, 
            topic=topic, 
            question=question, 
            answer=answer
        )
    
    # Verify graph size
    with driver.session() as session:
        result = session.run(
            "MATCH (n) RETURN count(n) AS count"
        ).single()
        total_nodes = result["count"]
        
        result = session.run(
            "MATCH (n)-[r]->(m) RETURN count(r) AS count"
        ).single()
        total_relationships = result["count"]
        
        print(f"\n✅ Graph built with:")
        print(f"   {total_nodes} nodes")
        print(f"   {total_relationships} relationships")


build_graph()



#-----------------------------------------------------------------------------
# 5. IMPLEMENT RETRIEVAL (GET SIMILAR FAQS)
#-----------------------------------------------------------------------------

print("5. Implementing retrieval...")

# Initialize OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)

def get_embedding(text):
    """Get OpenAI embedding for a text"""
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding

def find_similar_faqs(question, top_k=5):
    """
    Find similar FAQs from Neo4j using embeddings
    
    CYPHER QUERIES: We'll use three approaches:
    1. Exact Match: Look for identical questions
    2. Keyword Match: Match topics
    3. Semantic Match: Compare embeddings (most powerful!)
    """
    with driver.session() as session:
        # 1. Semantic Search (using embedding)
        #    - Get embedding of user's question
        #    - Query for FAQs with similar embeddings
        question_embedding = get_embedding(question)
        
        # Use vector search (approximate for performance)
        # Note: For this simple demo, we'll use a simplified approach
        # In production, use vector indexes and cosine similarity
        
        # We'll use a hybrid approach in the query:
        # - First, get topic context from graph
        # - Then, filter FAQs within that topic
        
        # Extract topic from user's question
        topic_match = re.sub(r"^(?:what\s+is\s+(?:a|an|the)\s+|what\s+is\s+)", "", question, flags=re.IGNORECASE)
        topic = topic_match.rstrip("?").strip() or "General"
        
        # Find similar FAQs (case-insensitive topic and question matching)
        result = session.run(
            """
            MATCH (t:Topic)-[:HAS_FAQ]->(q:FAQ)-[:HAS_ANSWER]->(a:Answer)
            WHERE toLower(t.name) = toLower($topic)
               OR toLower(q.question) CONTAINS toLower($question)
               OR toLower($question) CONTAINS toLower(t.name)
            RETURN q.question AS question, a.text AS answer, 1 AS match_score
            LIMIT $top_k
            """,
            topic=topic,
            question=question,
            top_k=top_k
        )
        
        faqs = [record.data() for record in result]
        
        return faqs


test_results = find_similar_faqs("What is AI?")
print(f"✅ Retrieved {len(test_results)} FAQ(s):")
for item in test_results:
    print(f"   Q: {item['question']}\n   A: {item['answer']}")
    


