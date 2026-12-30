from crewai import Agent,Task,LLM, Crew
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()


#initiate LLM
llm = LLM(
    model = "openai/gpt-4o-mini",
    api_key=os.getenv("OPENAI_API_KEY")
)

#get the city from the user
city = input("Enter the city name: ")

#Create agent
agent = Agent(
    role="You are a travel planner",
    goal=f"Give me the best 3 places to visit in {city}",
    backstory="You are an expert in planning trips and you know all the best places to visit and the best time to visit them. You are also an expert in planning budgets and itineraries.",
    llm=llm,
    verbose=True
)

#Create tasks
task1 = Task(
    description = f"""Research the best places to visit in {city} and the best time to visit them.
Give me the place and description in one line and it should not exceed 25 words""",
    expected_output = "A list of the best places to visit in {city} and the best time to visit them.",
    agent = agent
)

#Create a crew
crew = Crew(
    agents = [agent],
    tasks = [task1],
    verbose = True
)

#Kick off the crew
result = crew.kickoff()
print(result)