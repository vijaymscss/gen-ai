import os
import socket
import ssl
from pathlib import Path
from dotenv import find_dotenv, load_dotenv
from neo4j import GraphDatabase

local_env = Path(__file__).resolve().parent / ".env"
cwd_env = Path(find_dotenv(usecwd=True)) if find_dotenv(usecwd=True) else None
env_file = local_env if local_env.exists() else cwd_env

print("Loaded .env from:", env_file)
if env_file and Path(env_file).exists():
    load_dotenv(dotenv_path=env_file, override=True)

raw_uri = os.getenv("NEO4J_URI", "").strip()
username = os.getenv("NEO4J_USERNAME", "").strip()
password = os.getenv("NEO4J_PASSWORD", "").strip()

if not raw_uri or not username or not password:
    raise ValueError("Missing NEO4J_URI, NEO4J_USERNAME, or NEO4J_PASSWORD in .env")

# Test with +ssc first for local/proxy self-signed cert chains
ssc_uri = (
    "neo4j+ssc://" + raw_uri[len("neo4j+s://") :]
    if raw_uri.startswith("neo4j+s://")
    else raw_uri
)
print("Testing URI:", ssc_uri)

try:
    with GraphDatabase.driver(ssc_uri, auth=(username, password)) as driver:
        driver.verify_connectivity()
        print("Connected to Neo4j successfully!")
except Exception as exc:
    print("Connection failed:", exc)
    host = raw_uri.split("://", 1)[-1].split("/")[0].split(":")[0]
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((host, 7687), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert(binary_form=True)
                print("TLS handshake reached port 7687; peer cert bytes:", len(cert))
    except Exception as sock_exc:
        print("Raw socket/TLS check failed:", sock_exc)