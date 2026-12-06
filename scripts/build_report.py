"""Build the five-page report from measured evidence."""
import json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables';OUT.mkdir(exist_ok=True)
coverage=json.loads((ROOT/'evidence/review_coverage.json').read_text())
graph=json.loads((ROOT/'evidence/graph_validation.json').read_text())
projection=json.loads((ROOT/'evidence/graph_preparation.json').read_text())
evaluation=json.loads((ROOT/'evidence/evaluation.json').read_text())
review_import=json.loads((ROOT/'evidence/review_import.json').read_text())
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyCustom',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=9,textColor=colors.HexColor('#26342d')))
styles.add(ParagraphStyle(name='TitleCustom',fontName='Times-Roman',fontSize=27,leading=30,spaceAfter=16,textColor=colors.HexColor('#245a43')))
styles.add(ParagraphStyle(name='SubCustom',fontName='Helvetica-Bold',fontSize=12,leading=16,spaceBefore=13,spaceAfter=8,textColor=colors.HexColor('#245a43')))
styles.add(ParagraphStyle(name='SmallCustom',fontName='Helvetica',fontSize=8,leading=11,spaceAfter=7))
story=[]
def p(text):story.append(Paragraph(text,styles['BodyCustom']))
def title(text):story.append(Paragraph(text,styles['TitleCustom']))
def h(text):story.append(Paragraph(text,styles['SubCustom']))
def table(rows,widths):
    cells=[[Paragraph(escape(str(c)),styles['SmallCustom']) for c in row] for row in rows]
    t=Table(cells,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e5ebdf')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#78907d')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d6dcd0')),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    story.append(t);story.append(Spacer(1,10))
def num(n):return f'{n:,}'.replace(',','.')

title('Conexiones musicales')
p('<b>Proyecto de Web Semántica MISIS · Etapa 3 · Grupo 2</b><br/>Sistema de recomendación con Neo4j, preferencias y reseñas. Diciembre de 2026.')
h('1. Arquitectura e importación')
p('El sistema recibe de una a cinco canciones o artistas y una preferencia textual opcional. Neo4j conserva el conocimiento de la etapa 2; una proyección musical alimenta Personalized PageRank. Los candidatos se reordenan con evidencia de reseñas. Una interfaz local permite consultar el Top-K y solicitar explicaciones generadas con fuentes.')
table([['Etapa','Responsabilidad'],['Entrada','Ontología + instancias Turtle; correspondencias MusicBrainz verificadas.'],['Neo4j + GDS','Almacén persistente, proyección musical, candidatos mediante PageRank personalizado.'],['Reseñas + BM25','Corpus atribuido, fragmentos y recuperación por preferencia dentro de candidatos.'],['Ranking + interfaz','Puntaje reproducible, Top-K, conexiones, reseñas y explicación bajo solicitud.'],['Generación','OpenAI Responses API; únicamente redacta desde evidencia recuperada.']],[102,379])
p('Se verificaron SHA-256 y tamaños de los 167 archivos del paquete previo (2,29 GB descomprimidos). Se importaron 466 triples de esquema y 8.128.035 triples serializados de instancias, incluyendo repeticiones. La etapa 2 reporta 7.606.648 triples distintos de instancias; ambos conteos describen unidades diferentes.')
p('Neo4j 5.26.32 Community usa neosemantics 5.26.0 y GDS 2.13.2. La importación conserva URI, multivalores y etiquetas con idioma; los axiomas OWL se preservan como datos, sin afirmar inferencia automática. Los archivos ya cargados se identifican por hash para evitar repetir su importación.')
h('Verificación del dominio')
p('Las 19 clases coinciden con los conteos de etapa 2: 100.000 referencias de grabación, 48.592 artistas, 10.003 obras y 33.277 grupos de lanzamientos, entre otras. Hay 32.175 referencias reconciliadas con 32.140 MBID distintos. No se detectaron créditos ni asignaciones de género con cardinalidad exportada incorrecta. Los 39 tests previos pasan.')
story.append(PageBreak())

title('Preferencias y corpus documental')
h('2. Integración de reseñas')
p('Se consultó CritiqueBrainz por tipo recording y release_group, restringiendo a reseñas con texto. Las respuestas se paginan en grupos de 50, con pausas, reintentos y caché. Se conservan URL de consulta, fecha, respuestas originales y hashes. La paginación devolvió IDs repetidos, que se deduplicaron; no se afirma un censo exhaustivo del servicio. La entrega incluye una captura congelada.')
a=coverage['by_source_entity']['recording'];b=coverage['by_source_entity']['release_group']
table([['Nivel de la reseña','Leídas','Vinculadas','Referencias cubiertas'],['Grabación',num(a['unique_reviews_scanned']),num(a['matched_reviews']),num(a['matched_songs'])],['Grupo de lanzamientos',num(b['unique_reviews_scanned']),num(b['matched_reviews']),num(b['matched_songs'])],['Unión','',num(coverage['reviews']),num(coverage['unique_songs_with_text'])]],[150,80,90,161])
p(f'La cobertura total es {coverage["unique_songs_with_text"]/1000:.2f}% de las 100.000 referencias. La cobertura directa de grabaciones es escasa; por eso se complementó con reseñas de grupos de lanzamientos, usando correspondencias únicas ya verificadas en las etapas anteriores. No se aceptaron coincidencias por título ni se inventaron reseñas.')
p('Cada reseña conserva autor, ID, texto, idioma, calificación cuando existe, licencia y enlace. Reviewer-WROTE-Review representa la interacción. REVIEWS señala la entidad reseñada; EVIDENCE_FOR enlaza candidatos y conserva scope=recording o release_group. Una opinión de álbum nunca se afirma como opinión individual de cada canción.')
h('Preparación y recuperación')
p(f'Se generaron {num(review_import["passages"])} fragmentos de hasta 180 palabras, con solapamiento de 30. BM25 usa k1=1,2 y b=0,75, normalización de acentos y stopwords de inglés/español. Se recuperan hasta dos reseñas distintas por candidato, sin contar varias ventanas de una reseña como votos independientes.')
p('La consulta de recuperación es la preferencia textual del usuario. Si falta, se usan géneros directos de las semillas, o sus nombres cuando no hay géneros disponibles. La búsqueda opera sobre el idioma original; no hay traducción automática. El corpus se almacena en Neo4j y se indexa localmente en memoria para BM25.')
p('La falta de reseñas se considera ausencia de evidencia, no rechazo. La interfaz separa la fuente textual, su alcance y su licencia, y mantiene recomendaciones basadas en el grafo cuando no hay texto asociado.')
story.append(PageBreak())

title('Candidatos y ranking')
h('3. Personalized PageRank')
p('Se construye una proyección derivada de entidades musicales, excluyendo esquema, capturas y decisiones de reconciliación. Los nodos intermedios de crédito y asignación de género se atraviesan para obtener conexiones útiles. Se conservan sus relaciones originales y sus fuentes en el almacén.')
table([['Relación derivada','Origen semántico','Peso'],['R_ARTIST','Crédito explícito o artista suministrado','2,0'],['R_WORK','Grabación interpreta una obra','2,0'],['R_COMPOSER','Artista compuso una obra','1,5'],['R_GROUP','Grabación aparece en edición del grupo','1,0'],['R_GENRE','Asignación de género en su vocabulario','0,5']],[110,310,61])
p(f'La proyección reúne {num(graph["checks"]["canonical_recordings"])} identidades de grabación y {num(graph["checks"]["musical_projection_edges"])} relaciones derivadas almacenadas. GDS las recorre en ambos sentidos. Se unifican únicamente referencias con el mismo MBID aceptado; las demás conservan track_id. Ediciones repetidas no multiplican una conexión al grupo.')
p('Las semillas son las preferencias seleccionadas. PageRank usa damping=0,85, hasta 50 iteraciones, tolerancia=1e-6 y concurrencia=1. Produce afinidad por propagación a través del grafo. Se conservan hasta 100 grabaciones, excluyendo las semillas. Los pesos priorizan participantes y obras; los géneros amplios reciben menor peso. Son elecciones de ingeniería, no óptimos demostrados [1].')
h('4. Puntaje final y Top-K')
p('<b>G</b> = PageRank dividido por el máximo de candidatos. <b>T</b> = mejor BM25 del candidato dividido por el máximo entre candidatos; cero si no hay coincidencias. <b>A</b> = (calificación media recuperada - 1)/4; si falta, 0,5.<br/><b>U = 0,75 T + 0,25 A</b><br/><b>S = 0,80 G + 0,20 U</b> cuando hay reseñas; <b>S = G</b> cuando faltan.')
p('Se ordena por S descendente y URI ascendente para desempatar, devolviendo K entre 1 y 20. La señal textual mide pertinencia temática, no elogio; la calificación representa al reseñador, no al usuario actual. Los componentes se muestran en la interfaz. El peso 80/20 mantiene al grafo como señal principal y limita el efecto de evidencia escasa. Los puntajes no son probabilidades calibradas.')
story.append(PageBreak())

title('Interacción y explicaciones')
h('5. Sistema de recomendación y RAG')
p('La interfaz permite buscar títulos o artistas, combinar hasta cinco preferencias, añadir texto y elegir K. Cada solicitud ejecuta el algoritmo y ranking; no utiliza listas prefijadas. Los resultados muestran canción, artista, conexiones, alcance de reseñas y componentes del puntaje. La ausencia de evidencia o un error del generador no altera la clasificación.')
image_path=ROOT/'evidence/interface_desktop.png'
if image_path.exists():
    from PIL import Image as PILImage
    with PILImage.open(image_path) as im:w,hgt=im.size
    story.append(Image(str(image_path),width=481,height=481*hgt/w));story.append(Spacer(1,10))
p('La explicación se solicita por canción. El contexto contiene la preferencia cuando hay coincidencia textual, la canción, hasta dos conexiones del grafo y dos pasajes recuperados. GPT-4.1 mini redacta una explicación breve en español mediante Responses API, con salida JSON y citas limitadas por esquema a los IDs suministrados. El modelo no selecciona candidatos ni calcula puntajes.')
p('El prompt trata las reseñas como datos, exige atribuir opiniones y distingue álbum de grabación. Una conexión visible no constituye por sí sola una descomposición causal de PageRank [3]. Se valida pertenencia de citas y se revisan ejemplos; esto no prueba automáticamente toda afirmación generada.')
p('Se cachea la explicación por hash de modelo, prompt y evidencia. El ranking permanece determinista; la generación puede variar ante cambios de modelo o datos. La clave API se configura localmente y no se distribuye. El diseño de recuperación se inspira en el uso de reseñas pertinentes para explicación [2], sin reproducir su modelo entrenado.')
story.append(PageBreak())

title('Resultados y reproducción')
h('6. Comprobaciones del funcionamiento')
rows=[['Preferencia inicial','Tiempo (s)','Con reseña / 10','Artistas distintos']]
for r in evaluation['scenarios']:
    rows.append([r['scenario'],r['seconds'],r['reviewed_results'],r['unique_artists']])
table(rows,[160,90,115,116])
p(f'La mediana de estos cuatro escenarios fue {evaluation["median_seconds"]} segundos en el equipo de prueba, sin incluir generación. Se repitieron las consultas y coincidieron URI y puntajes. Un quinto escenario combinó una grabación y otro artista; se comprobó exclusión de la semilla. Los IDs desconocidos se rechazan. Se verifican también duplicados por MBID, orden descendente y existencia de conexiones.')
p('Las ocho pruebas nuevas verifican aislamiento de reseñas entre canciones, alcance de álbum, fragmentación sin duplicar votos, corpus vacío, respaldo sin texto y contribuciones de ranking. Los controles Cypher verifican las clases y cardinalidades. Se probó la interfaz en escritorio y móvil y una explicación RAG real. Son comprobaciones funcionales; no se dispone de etiquetas para afirmar precisión o satisfacción poblacional.')
h('Limitaciones observadas')
p('La cobertura directa de reseñas de grabación es mínima. Las reseñas de álbum ofrecen contexto indirecto y la cobertura es desigual. BM25 requiere coincidencias léxicas y no traduce. Las semillas de artista pueden concentrar resultados en su catálogo; no se impuso diversidad artificial. Solo se reordenan los 100 candidatos del grafo. Los parámetros se documentan para reproducibilidad, sin búsqueda exhaustiva.')
h('Reproducción y entregables')
p('El repositorio público incluye código, README, parámetros, verificaciones y evidencia. Los paquetes de datos versionados se descargan con verificación SHA-256; no se guardan en Git. La secuencia es: descargar/verificar datos y plugins; iniciar Neo4j; importar RDF; preparar proyección; importar reseñas; iniciar la interfaz. El video muestra consultas reales y evidencia. Docker reserva 3 GB de heap y 1 GB de page cache; se usó un motor con aproximadamente 8 GB disponibles.')
p('<b>Repositorio:</b> github.com/danielreales00/proyecto-3-web-semantica-musica<br/><b>Evidencia:</b> evidence/graph_validation.json, review_coverage.json, evaluation.json y ui_checks.json.')
h('Referencias')
for text in [
'[1] Musto et al. (2017). Tuning Personalized PageRank for Semantics-Aware Recommendations Based on Linked Open Data. ESWC. DOI: 10.1007/978-3-319-58068-5_11.',
'[2] Cheng et al. (2023). Explainable Recommendation with Personalized Review Retrieval and Aspect Learning. ACL, 51-64. DOI: 10.18653/v1/2023.acl-long.4.',
'[3] Afchar et al. (2022). Explainability in music recommender systems. AI Magazine, 43(2), 190-208. DOI: 10.1002/aaai.12056.']:
    story.append(Paragraph(text,styles['SmallCustom']))

def footer(canvas,doc):
    canvas.setStrokeColor(colors.HexColor('#cbd5c6'));canvas.line(57,43,538,43)
    canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#65705f'))
    canvas.drawString(57,30,'WEB SEMÁNTICA MISIS  |  GRUPO 2  |  ETAPA 3')
    canvas.drawRightString(538,30,str(doc.page))

doc=SimpleDocTemplate(str(OUT/'informe_etapa3.pdf'),pagesize=A4,rightMargin=57,leftMargin=57,topMargin=43,bottomMargin=58,title='Conexiones musicales - Etapa 3',author='Grupo 2')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
from pypdf import PdfReader
pages=len(PdfReader(OUT/'informe_etapa3.pdf').pages)
assert pages==5,f'Report is {pages} pages, expected 5'
print('Report:',pages,'pages')
