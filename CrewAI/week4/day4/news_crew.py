from crewai import Agent,Task,LLM, Crew, Process
from crewai_tools import SerperDevTool
from datetime import datetime
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()


#Create LLM 
llm = LLM(
    model = "openai/gpt-4o-mini",
    api_key=os.getenv("OPENAI_API_KEY")
)

#search tool
search_tool = SerperDevTool(
    search_url="https://google.serper.dev/news",
    n_results=10
)


#create agents research

researcher = Agent(
    role="Senior Technology News Researcher",
    goal=("Find today's top 3 important technology news stories from reliable sources." ),
    backstory=(
        "You are an experienced technology journalist. "
        "You specialize in AI, startups, software, cybersecurity "
        "and emerging technologies. You verify news dates and "
        "prioritize credible sources."
    ),
    tools=[search_tool],
    llm=llm,
    verbose=True
)



#create agent writer

writer = Agent(
    role="Technology Content Writer",
    goal=("Write a clear, engaging, reader-friendly summary of the top 3 tech news stories." ),
    backstory=(
        "You are a skilled technology writer. You simplify complex topics "
        "into easy-to-understand news summaries. You focus on clarity, accuracy, "
        "and engaging storytelling."
    ),
    llm=llm,
    verbose=True
)


#todays date
today = datetime.now().strftime("%B %d, %Y")

#task research
task1=Task(
    description = (
        f"Find the top 3 most important technology news stories for {today}. "
        "Focus on breaking news, major product launches, "
        "significant funding announcements, and key industry trends. "
        "Use the search tool to find reliable sources."
    ),
    expected_output=(
        "A list of the top 3 technology news stories with links to sources, "
        "publication dates, and a brief description of each."
    ),
    agent=researcher
)


#task agent
task2=Task(
    description = (
        f"Write a clear, engaging, reader-friendly summary of the top 3 tech news stories. "
        "Focus on breaking news, major product launches, "
        "significant funding announcements, and key industry trends. "
        "Use the search tool to find reliable sources."
    ),
    expected_output=(
        "A list of the top 3 technology news stories with links to sources, "
        "publication dates, and a brief description of each."
    ),
    agent=writer
)


#crew
news_crew = Crew(
    agents=[researcher, writer],
    tasks=[task1, task2],
    verbose=True,
    process=Process.sequential,
)


#run

if __name__ == "__main__":

    print("\nStarting Crew...")

    result = news_crew.kickoff()

    print("\n========== FINAL NEWSLETTER ==========\n")

    print(result)

    print("\nNewsletter saved successfully!")



