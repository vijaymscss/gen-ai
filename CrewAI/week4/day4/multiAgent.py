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
researcher=Agent(
    role="Researcher",
    goal="research a fact about the sun",
    backstory="You are a researcher who is an expert in solar physics",
    llm=llm,
    verbose=True
)

writer=Agent(
    role="Writer",
    goal="write a blog post about the sun in a engaging manner in 3 lines, using the facts given by the researcher",
    backstory="You are a writer who is an expert in solar physics",
    llm=llm,
    verbose=True
)

#Create tasks
task1=Task(
    description="Research about the sun",
    agent=researcher,
    expected_output="A fact about the sun"
)

task2=Task(
    description="write a blog post about the sun in a engaging manner in 3 lines, using the facts given by the researcher",
    agent=writer,
    expected_output="A blog post about the sun"
)

#Create crew
crew=Crew(
    agents=[researcher,writer],
    tasks=[task1,task2],
    verbose=True
)

#kickoff the crew
crew.kickoff()
print(crew.tasks[1].output)