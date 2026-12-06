"""Create a local, untracked database configuration without printing secrets."""
from pathlib import Path
import secrets
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'.env'
if not p.exists():
    p.write_text('NEO4J_URI=bolt://localhost:17687\nNEO4J_USER=neo4j\nNEO4J_PASSWORD='+secrets.token_urlsafe(24)+'\n')
    p.chmod(0o600)
print('Local database configuration ready:',p.name)
