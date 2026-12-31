from crewai import Agent,Task,LLM, Crew
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()


#Create LLM 
llm = LLM(
    model = "openai/gpt-4o-mini",
    api_key=os.getenv("OPENAI_API_KEY")
)

#Create agents
agent=Agent(
    role="You are a content writer",
    goal="write engaging content",
    backstory="You have 10 years of experience in content writing and you are passionate about writing",
    llm=llm,
    verbose=True
)

#Create tasks
task1=Task(
    description="Write a 3 facts about the sun",
    agent=agent,
    expected_output="A fact about the sun"
)

task2=Task(
    description="get the facts from task1 and create it for linked in post",
    agent=agent,
    expected_output="A linked in post about the sun"
)

#Create crew
crew=Crew(
    agents=[agent],
    tasks=[task1,task2],
    verbose=True
)

#kickoff the crew
crew.kickoff()
print(crew.tasks[0].output)
print("\n \n")
print(crew.tasks[1].output)
