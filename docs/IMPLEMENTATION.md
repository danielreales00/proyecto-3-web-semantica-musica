# Decisiones de implementación

## Alcance de la entrega

Los cinco requisitos se implementan en `scripts/import_neo4j.py`, `scripts/collect_reviews.py`, `scripts/prepare_graph.py`, `musica/recommender.py`, y `musica/app.py`. La generación fundamentada está en `musica/generation.py`. El sistema recomienda al recibir una consulta; los resultados de prueba no alimentan la aplicación.

## Ontología e identidad

Se importan los RDF originales, con multivalores y etiquetas de idioma. Los axiomas OWL se conservan como datos, sin afirmar razonamiento OWL automático. Los conteos Neo4j se comparan con las 19 clases de la etapa 2. Las URI locales se conservan. Para recomendar se selecciona una URI representativa por MBID aceptado; cuando falta MBID se conserva track_id. Las relaciones de referencias duplicadas se reúnen en la proyección derivada, sin borrar sus fuentes.

## Grafo del algoritmo

Se excluyen esquema, capturas y correspondencias de la proyección GDS. Las relaciones derivadas son R_ARTIST (peso 2), R_WORK (2), R_COMPOSER (1,5), R_GROUP (1) y R_GENRE (0,5). Los créditos y asignaciones se atraviesan para obtener estas relaciones; no se fusionan géneros por nombre. R_ARTIST incorpora el artista suministrado y los créditos explícitos: indica vinculación artística, no un rol de interpretación inventado. Las ediciones de un mismo grupo se colapsan para no premiar reediciones. Se recorren las relaciones derivadas en ambos sentidos; cada par dirigido de origen se almacena una sola vez.

Personalized PageRank usa las preferencias como sourceNodes, damping 0,85, hasta 50 iteraciones, tolerancia 1e-6 y concurrencia 1. Se conservan los 100 candidatos con mayor puntuación, excluyendo las grabaciones seleccionadas. Las preferencias múltiples se deduplican. Los pesos priorizan participantes y obras frente a grupos editoriales y géneros generales. Son parámetros de diseño documentados, no resultados de una búsqueda exhaustiva ni óptimos demostrados.

## Reseñas y ranking

La paginación de CritiqueBrainz devolvió IDs repetidos. Se deduplicó por ID: la captura recorrió los offsets del conteo publicado, pero no se afirma un censo exhaustivo del servicio. La evidencia registra los IDs únicos observados.

La vinculación usa MBID de grabación aceptado o MBID único del grupo de lanzamientos. Una reseña de álbum se relaciona al grupo con REVIEWS y a canciones pertinentes con EVIDENCE_FOR(scope=release_group); nunca se convierte en reseña de una grabación. Se conservan autores, calificaciones disponibles, licencias y enlaces.

Se segmentan reseñas en ventanas de 180 palabras con paso 150. BM25 usa k1=1,2 y b=0,75, normalización de acentos y una lista pequeña de stopwords inglés/español. No traduce automáticamente. Se recuperan hasta dos pasajes de reseñas distintas por candidato. Si hay texto de preferencia, se usa como consulta; si no, se usan géneros directos de las semillas, o sus nombres si no existen géneros.

G = PageRank / máximo PageRank de los candidatos.
T = mejor BM25 del candidato / máximo BM25 entre todos los candidatos (0 si no hay coincidencias).
A = (calificación media de las reseñas recuperadas - 1) / 4; si falta, A = 0,5.
U = 0,75 T + 0,25 A.
S = 0,80 G + 0,20 U cuando hay reseñas; S = G cuando no las hay.

La clasificación usa S descendente y URI ascendente para desempatar. T es relevancia temática, no sentimiento; A es la opinión de los autores recuperados, no una preferencia inferida del usuario actual. El respaldo a G evita tratar ausencia de reseñas como rechazo. Al mezclar candidatos con y sin evidencia, sus puntajes no son probabilidades calibradas. La cobertura desigual puede influir en el orden y se reporta.

## Explicaciones

El modelo recibe la canción ya seleccionada, la preferencia solo cuando hay coincidencia textual, hasta dos conexiones y los pasajes recuperados. No participa en la selección ni en el ranking. La respuesta estructurada incluye explicación e IDs de citas; se rechazan citas no recuperadas. Los pasajes se tratan como datos no confiables. El prompt exige distinguir canción/álbum, atribuir opiniones y no inventar hechos. Una ruta corta es evidencia de conexión, no una descomposición causal completa de PageRank. Validar IDs de citas no prueba por sí solo que cada afirmación esté sustentada; los ejemplos finales se revisan manualmente.

Se cachean explicaciones por hash de modelo, prompt y evidencia. Las recomendaciones siempre se calculan. La generación puede variar al cambiar modelo o corpus; una clave vencida impide generar explicaciones nuevas, pero no el ranking ni la consulta de evidencia.

## Comprobaciones

Se ejecutan la suite previa de 39 pruebas, controles Cypher de identidad/cardinalidad, pruebas de aislamiento de reseñas y ranking, escenarios completos por API, generación real y revisión de escritorio/móvil. Los escenarios demuestran funcionamiento y limitaciones, no exactitud de preferencias poblacionales. No se atribuyen métricas de precisión sin etiquetas de relevancia.
