
from crewai import Agent, LLM
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Initialize LLM
llm = LLM(
    model="openai/gpt-4o-mini",
    api_key=os.getenv("OPENAI_API_KEY")
)

# Create a single AI Agent
agent = Agent(
    role="Friendly AI Assistant",
    goal="Greet the user and introduce yourself",
    backstory="You are a friendly AI assistant.",
    llm=llm,
    # verbose=True
)

# Execute the agent directly
response = agent.kickoff(
    "Say Hello World and introduce yourself in two sentences."
)

print("\n========== OUTPUT ==========")
print(response)
