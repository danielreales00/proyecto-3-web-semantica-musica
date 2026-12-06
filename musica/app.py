from contextlib import asynccontextmanager
import json
import logging
import threading
import time
import uuid
from fastapi import FastAPI,HTTPException,Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from .config import ROOT,query,GRAPH
from .recommender import Recommender
from .generation import explain

engine=None
sessions={}
lock=threading.Lock()

@asynccontextmanager
async def lifespan(app):
    global engine
    engine=Recommender()
    yield
    engine.db.close()

app=FastAPI(title='Conexiones musicales',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')

class RecommendationInput(BaseModel):
    seeds:list[str]=Field(min_length=1,max_length=5)
    preference:str=Field(default='',max_length=500)
    k:int=Field(default=10,ge=1,le=20)

class ExplanationInput(BaseModel):
    session_id:str
    uri:str

@app.get('/')
def index():return FileResponse(ROOT/'static/index.html')

@app.get('/api/status')
def status():
    coverage=ROOT/'evidence/review_coverage.json'
    exists=query(engine.db,'CALL gds.graph.exists($name) YIELD exists RETURN exists',name=GRAPH)[0]['exists']
    return {'ready':exists,'review_coverage':json.loads(coverage.read_text()) if coverage.exists() else {},'recordings':100000}

@app.get('/api/search')
def search(q:str=Query(min_length=2,max_length=120)):
    return engine.search(q)

@app.post('/api/recommend')
def recommend(body:RecommendationInput):
    try:
        start=time.monotonic()
        with lock:
            result=engine.recommend(body.seeds,body.preference,body.k)
        session_id=str(uuid.uuid4())
        result.update({'session_id':session_id,'seconds':round(time.monotonic()-start,3)})
        sessions[session_id]=result
        if len(sessions)>100:sessions.pop(next(iter(sessions)))
        return result
    except ValueError as error:raise HTTPException(400,str(error))
    except Exception:
        logging.exception('Recommendation failed')
        raise HTTPException(503,'No se pudo consultar el grafo. Revisa que Neo4j y su proyección estén disponibles.')

@app.post('/api/explain')
def explanation(body:ExplanationInput):
    session=sessions.get(body.session_id)
    if not session:raise HTTPException(404,'La consulta expiró. Solicita recomendaciones de nuevo.')
    result=next((r for r in session['results'] if r['uri']==body.uri),None)
    if not result:raise HTTPException(404,'La canción no pertenece a esta consulta.')
    try:return explain(result,session['preference'])
    except RuntimeError as error:raise HTTPException(503,str(error))
    except Exception:
        logging.exception('Explanation failed')
        raise HTTPException(503,'No se pudo generar la explicación. Las conexiones y reseñas siguen disponibles.')
