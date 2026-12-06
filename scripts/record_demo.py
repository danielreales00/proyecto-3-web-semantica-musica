"""Record live interactions with the application and create Spanish subtitles."""
import json
from pathlib import Path
import re
import time
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables';OUT.mkdir(exist_ok=True)
RAW=ROOT/'data/demo';RAW.mkdir(parents=True,exist_ok=True)
captions=[]

def stamp(seconds):
    ms=int(seconds*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

with sync_playwright() as p:
    browser=p.chromium.launch()
    context=browser.new_context(viewport={'width':1440,'height':1000},record_video_dir=str(RAW),record_video_size={'width':1440,'height':1000})
    page=context.new_page();started=time.monotonic()
    page.set_default_timeout(20000)
    def hold(text,seconds=8):
        begin=time.monotonic()-started
        print(text,flush=True)
        page.wait_for_timeout(seconds*1000)
        captions.append((begin,time.monotonic()-started,text))
    page.goto('http://127.0.0.1:18080',wait_until='networkidle')
    hold('Conexiones musicales | Etapa 3\nGrafo de conocimiento, preferencias y reseñas.',7)
    page.locator('#search').press_sequentially('All Hooked Up',delay=110)
    page.locator('.search-option').filter(has_text='All Hooked Up (Single Version)').first.wait_for()
    hold('Buscamos una grabación del catálogo y la usamos como preferencia inicial.',6)
    page.locator('.search-option').filter(has_text='All Hooked Up (Single Version)').first.click()
    page.locator('#preference').fill('vocals');page.locator('#k').select_option('20')
    hold('Añadimos una preferencia textual. El sistema recupera reseñas en su idioma original.',7)
    page.locator('#recommend').click();page.locator('.song').first.wait_for(timeout=60000)
    page.locator('.results-head').scroll_into_view_if_needed()
    hold('PageRank personalizado calcula candidatos; el ranking combina grafo y evidencia de reseñas.',9)
    card=page.locator('.song').filter(has=page.locator('h3',has_text='Under The Bridge')).first
    card.scroll_into_view_if_needed();card.locator('summary').click();card.evaluate("e => e.scrollIntoView({block:'start',behavior:'instant'})")
    hold('Esta reseña corresponde exactamente a la grabación. Se muestran su autor, fuente y puntajes.',10)
    card.locator('.explain').click();card.locator('.explanation').wait_for(timeout=60000)
    card.locator('.explanation').evaluate("e => e.scrollIntoView({block:'center',behavior:'instant'})")
    hold('La explicación se genera desde conexiones y pasajes recuperados. No modifica el orden de resultados.',12)
    page.goto('http://127.0.0.1:18080',wait_until='networkidle')
    page.locator('#search').press_sequentially('Radiohead',delay=110)
    artist=page.locator('.search-option').filter(has=page.locator('small',has_text=re.compile('^Artista$'))).first
    artist.wait_for();artist.click()
    page.locator('#preference').fill('guitar atmospheric');page.locator('#k').select_option('5')
    page.locator('#recommend').click();page.locator('.song').first.wait_for(timeout=60000)
    page.locator('.results-head').scroll_into_view_if_needed()
    hold('Una preferencia diferente produce otro Top-K, calculado al solicitarlo.',8)
    album=page.locator('.song').filter(has=page.locator('.badge.album')).first
    if album.count():
        album.scroll_into_view_if_needed();album.locator('summary').click();album.evaluate("e => e.scrollIntoView({block:'start',behavior:'instant'})")
        hold('Las reseñas de álbum se identifican como contexto indirecto: no se atribuyen a cada canción.',10)
    page.locator('#search').fill('Miles Davis')
    artist=page.locator('.search-option').filter(has=page.locator('small',has_text=re.compile('^Artista$'))).first
    artist.wait_for();artist.click()
    page.locator('#preference').fill('guitar trumpet')
    page.locator('#recommend').click();page.locator('.song').first.wait_for(timeout=60000)
    page.locator('.results-head').scroll_into_view_if_needed()
    hold('También podemos combinar preferencias. Se conservan resultados únicos y conexiones verificables.',9)
    missing=page.locator('.song').filter(has=page.locator('.badge',has_text='Sin reseña')).first
    if missing.count():
        missing.scroll_into_view_if_needed();missing.locator('summary').click()
        hold('Si falta una reseña, se utiliza el puntaje del grafo. No se inventa evidencia textual.',8)
    hold('Código, datos versionados, informe y verificaciones permiten reproducir la entrega.',7)
    video=page.video
    context.close();video.save_as(str(OUT/'demo_etapa3.webm'));browser.close()

with (OUT/'demo_etapa3.srt').open('w') as f:
    for i,(a,b,text) in enumerate(captions,1):f.write(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n')
(ROOT/'evidence/demo_recording.json').write_text(json.dumps({'source':'Live Chromium interactions with localhost:18080','captions':captions},ensure_ascii=False,indent=2)+'\n')
print('Saved live video and subtitles',flush=True)
