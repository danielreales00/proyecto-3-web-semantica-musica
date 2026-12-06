# Conexiones musicales · Etapa 3

Sistema de recomendación para Web Semántica MISIS, Grupo 2. Usa el grafo de la etapa 2, Personalized PageRank en Neo4j GDS, reseñas de CritiqueBrainz, ranking reproducible y explicaciones RAG con citas.

## Entregables

- [Informe de cinco páginas](deliverables/informe_etapa3.pdf).
- [Video de demostración](https://github.com/danielreales00/proyecto-3-web-semantica-musica/releases/download/entrega-etapa-3/demo_etapa3.mp4).
- Código, evidencia y comandos de reproducción en este repositorio.
- Los datos voluminosos y el video también se distribuyen en la release `entrega-etapa-3`.

## Requisitos

Python 3.11 o posterior, Docker con Compose v2 y acceso a Internet para descargar dependencias/datos. La ejecución verificada usa Python 3.14 y Docker Desktop ARM64 con 8 GB disponibles. Reserva 10 GB de disco libre. Neo4j usa 3 GB de heap y 1 GB de page cache.

Puertos locales: interfaz `http://127.0.0.1:18080`, Neo4j Browser `http://127.0.0.1:17474`, Bolt `17687`. El servicio se llama `musica-etapa3`; no usa los volúmenes de otras entregas.

## Preparación

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/configure_local.py
python scripts/download_data.py
python scripts/setup_plugins.py
docker compose up -d --wait
```

`configure_local.py` crea una contraseña aleatoria en `.env` si aún no existe. No la imprime. Los paquetes y plugins se verifican con SHA-256. `download_data.py` obtiene el paquete de etapa 2 y el corpus congelado desde la release pública. También puedes usar tu copia original:

```bash
python scripts/verify_stage2.py /ruta/entrega_etapa2.zip
```

En ese caso todavía necesitas el corpus congelado de reseñas, o ejecutar `python scripts/collect_reviews.py` para construir uno nuevo. Una captura nueva puede cambiar cobertura, ranking y resultados de la evidencia publicada.

## Importar y ejecutar

```bash
python scripts/import_neo4j.py
python scripts/prepare_graph.py
python scripts/validate_graph.py
python scripts/import_reviews.py
python -m uvicorn musica.app:app --host 127.0.0.1 --port 18080
```

Abre `http://127.0.0.1:18080`. Busca una canción o artista, selecciona de una a cinco preferencias, añade texto si deseas, y solicita entre 1 y 20 recomendaciones. El texto se busca en el idioma original de las reseñas; muchas están en inglés.

`import_neo4j.py` omite archivos previamente importados con el mismo hash. `prepare_graph.py` puede repetirse: deriva relaciones con MERGE y reconstruye la proyección GDS. Si el contenedor reinicia, la aplicación restaura la proyección en memoria a partir de las relaciones persistentes. Para reanudar:

```bash
docker compose start
python -m uvicorn musica.app:app --host 127.0.0.1 --port 18080
```

Para detener, usa Ctrl+C en la interfaz y `docker compose stop`. No borres el volumen si quieres conservar los datos. Una importación interrumpida debe revisarse antes de reintentar; un cambio de paquete requiere una base dedicada nueva.

## Generación de explicaciones

Configura una clave propia en el archivo local ignorado `.env.local`, variable `OPENAI_API_KEY`, o en el entorno del servidor. Nunca la agregues al repositorio. El modelo predeterminado es `gpt-4.1-mini`, configurable mediante `OPENAI_MODEL`. Las solicitudes usan Responses API con `store=false` y un máximo de 500 tokens de salida. Generar explicaciones requiere acceso y saldo API; búsqueda, ranking, conexiones y reseñas funcionan sin ese servicio.

Las explicaciones se generan al pulsar “Explicar esta recomendación”; no alteran el orden. Se guarda una caché local por modelo, prompt y evidencia. Una clave vencida requiere reemplazo para generar explicaciones nuevas. No se distribuye la clave utilizada durante el desarrollo ni la caché del generador en el paquete de datos.

## Qué calcula

- Grafo musical con artistas, obras, grupos de lanzamientos y géneros; esquema y procedencia quedan fuera de la proyección del algoritmo.
- PageRank personalizado: damping 0,85, máximo 50 iteraciones, tolerancia 1e-6, concurrencia 1, 100 candidatos.
- Reseñas por MBID exacto. Las de álbum están identificadas como evidencia indirecta.
- BM25 sobre pasajes de 180 palabras; hasta dos reseñas distintas por canción.
- `S = 0,80 G + 0,20 (0,75 T + 0,25 A)`, con componentes normalizados. Sin reseñas, `S = G`.
- Exclusión de semillas de grabación, deduplicación por MBID aceptado y desempate estable por URI.

Los detalles, pesos, normalización y límites están en [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md). La ausencia de reseñas no es una calificación negativa. Las rutas visibles muestran conexiones reales, pero no explican causalmente toda la puntuación PageRank.

## Verificar

```bash
python -m unittest discover -s tests -v
python scripts/validate_graph.py
python scripts/evaluate.py
```

Para revisar la interfaz y volver a grabar el video, instala las herramientas opcionales:

```bash
python -m pip install playwright==1.56.0
python -m playwright install chromium
python scripts/check_ui.py
python scripts/record_demo.py
python scripts/encode_demo.py  # requiere FFmpeg en PATH
```

El test de interfaz requiere el servidor activo y una clave válida para la explicación real. `record_demo.py` genera video WebM y subtítulos SRT; el MP4 entregado se codifica con FFmpeg. El informe editable está en `latex/informe_etapa3.tex` y conserva el formato de la etapa 2. Los diagramas vectoriales de arquitectura y transformación del grafo están en `latex/figures/`, escritos en TikZ. Para compilarlo, instala [Tectonic](https://tectonic-typesetting.github.io/) y ejecuta `python scripts/build_report.py`; el compilador puede descargar paquetes en su primera ejecución. El script comprueba el límite de cinco páginas antes de reemplazar el PDF. Los valores del informe corresponden a la evidencia publicada; si se repiten las mediciones, deben actualizarse en el fuente LaTeX. Las pruebas funcionales no son un estudio de satisfacción ni una estimación de precisión de preferencias.

## Archivos principales

| Ruta | Función |
|---|---|
| `compose.yaml` | Neo4j con plugins fijados y volumen independiente |
| `scripts/verify_stage2.py` | Verificación del manifiesto y extracción segura |
| `scripts/import_neo4j.py`, `prepare_graph.py` | RDF y proyección GDS |
| `scripts/collect_reviews.py`, `import_reviews.py` | Captura, reconciliación y carga de reseñas |
| `musica/recommender.py`, `retrieval.py` | PageRank, BM25 y ranking |
| `musica/generation.py` | Explicación desde evidencia y citas restringidas |
| `musica/app.py`, `static/` | API e interfaz local |
| `evidence/` | Conteos, verificaciones y escenarios medidos |
| `docs/DATA_NOTICES.md` | Procedencia, atribución y condiciones de los datos |

La entrega conserva las distinciones semánticas de las etapas anteriores. No inventa reseñas, relaciones, valoraciones ni recomendaciones precalculadas.
