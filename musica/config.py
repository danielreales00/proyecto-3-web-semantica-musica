from pathlib import Path
import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
load_dotenv(ROOT / '.env.local')
GRAPH = 'musica_recommendations'
RELATIONSHIPS = {'R_ARTIST': 2.0, 'R_WORK': 2.0, 'R_COMPOSER': 1.5, 'R_GROUP': 1.0, 'R_GENRE': 0.5}


def driver():
    return GraphDatabase.driver(os.getenv('NEO4J_URI', 'bolt://localhost:17687'), auth=(os.getenv('NEO4J_USER','neo4j'), os.environ['NEO4J_PASSWORD']))


def query(db, text, **parameters):
    with db.session(database='neo4j') as session:
        return session.run(text, parameters).data()


def ensure_projection(db):
    if not query(db,'CALL gds.graph.exists($name) YIELD exists RETURN exists',name=GRAPH)[0]['exists']:
        if not query(db,'MATCH (n:Song) RETURN count(n) AS count')[0]['count']:
            raise RuntimeError('Run scripts/prepare_graph.py before starting the application.')
        query(db,'CALL gds.graph.project($name,"RecNode",$rels)',name=GRAPH,
              rels={rel:{'type':rel,'orientation':'UNDIRECTED','properties':'weight'} for rel in RELATIONSHIPS})
