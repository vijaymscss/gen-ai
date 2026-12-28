import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()


def get_neo4j_driver():

    uri = os.getenv("NEO4J_URI")
    username = os.getenv("NEO4J_USERNAME")
    password = os.getenv("NEO4J_PASSWORD")

    if not all([uri, username, password]):
        raise ValueError("Neo4j credentials missing in .env")

    driver = GraphDatabase.driver(
        uri,
        auth=(username, password)
    )

    driver.verify_connectivity()

    return driver


def get_database():
    return os.getenv("NEO4J_DATABASE", "neo4j")