# Demostración

El video se graba operando la interfaz local mediante Chromium. No utiliza resultados simulados.

1. Mostrar la interfaz y el catálogo.
2. Buscar All Hooked Up (Single Version) y seleccionar la grabación.
3. Escribir una preferencia textual y solicitar Top-20.
4. Mostrar Under The Bridge, la conexión, los puntajes y la reseña exacta de grabación.
5. Solicitar una explicación RAG y mostrarla junto a su evidencia.
6. Cambiar a Radiohead y solicitar Top-5; identificar las reseñas de álbum.
7. Añadir Miles Davis para demostrar preferencias múltiples.
8. Mostrar el comportamiento sin reseñas cuando aparezca un caso en la lista.

Los subtítulos describen cada paso. La aplicación calcula candidatos y ranking al pulsar el botón. Las explicaciones pueden reutilizar la caché de una solicitud idéntica; ese comportamiento está documentado y no sustituye las recomendaciones en vivo.

Para volver a grabar, con el servidor activo:

```bash
python scripts/record_demo.py
python scripts/encode_demo.py
```

`encode_demo.py` requiere FFmpeg y Pillow; genera un MP4 con subtítulos visibles sin depender del soporte de subtítulos del reproductor. La grabación no incluye música de terceros ni credenciales.
