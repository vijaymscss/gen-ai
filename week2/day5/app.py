
import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv


load_dotenv()

# Read API key from environment variable
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is not set.")

# Initialize ChatOpenAI
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)

# Define prompt with strict output format
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a professional nutritionist.

        Suggest exactly 5 healthy breakfast ideas.

        Output requirements:
        - Use numbered format (1 to 5).
        - One idea per line.
        - No introduction or preamble.
        - No additional explanations.
        - Each idea must be healthy and nutritious.
        """
    ),
    ("human", "Give me 5 healthy breakfast ideas.")
])

# Create LangChain chain
chain = prompt | llm

# Run the model twice
for run in range(1, 3):
    response = chain.invoke({})

    print(f"\nRun {run}:")
    print(response.content)
