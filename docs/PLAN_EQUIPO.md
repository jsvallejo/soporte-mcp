# Plan del equipo · Mesa de Ayuda MCP (Reto 4)
Avance: **martes 1 dic, 6:30 p.m.**, 10 min, pantalla compartida. Final: 9–11 dic.

## Reparto
| Quién | Tarea | Archivos | Para cuándo |
|---|---|---|---|
| **Jhoan** (MCP + IA) | Probar el chat con NVIDIA, afinar Tools y prompt, ensayar la demo, preparar explicación MCP | `server.py`, `app.py` | Lun noche |
| **Newman** (datos y backend) | Ampliar a ~40 tickets realistas, agregar 2 manuales más a `kb/`, guardar el historial del chat en SQLite (tabla `conversaciones` + endpoint `/api/historial`), pruebas de la sección 2 | `db.py`, `kb/`, `app.py` (solo el historial) | Lun noche |
| **Maicol** (interfaz) | Mejorar `static/index.html`: ver detalle del ticket, colores por prioridad, vista del historial, que se vea bien proyectado; capturas de pantalla para las diapositivas | `static/index.html` | Lun noche |
| **Todos** | Diagrama (`docs/arquitectura.html`), 4–5 diapositivas, ensayo de la demo (2 veces) | `docs/` | Mar mediodía |

Reglas: cada uno toca **solo sus archivos**; compartan la carpeta por Drive o Git; avisen antes de cambiar `server.py`.

## Pruebas (sección para mostrar)
| # | Escenario | Esperado |
|---|---|---|
| 1 | Chat: "Mi PC no enciende, soy Ana" | Llama `buscar_tickets_similares` y `buscar_solucion`, propone solución y crea ticket |
| 2 | Formulario con título "x" y descripción corta | Error de validación, no se crea |
| 3 | Resolver ticket sin escribir solución | Rechazado: pide la solución |
| 4 | `kb://../server.py` | Rechazado (anti path-traversal) |
| 5 | Actualizar ticket #999 | "No existe el ticket" |
| 6 | Filtrar tickets por estado y categoría | La tabla coincide con la base de datos |
| 7 | Quitar la API key | Mensaje claro, la app no se cae |

## Guion de 10 minutos (todos hablan)
1. **Jhoan (1 min):** problema y alcance.
2. **Newman (2 min):** diagrama de arquitectura y datos (SQLite + Markdown).
3. **Jhoan (1 min):** cómo está hecho el servidor MCP: Tools vs Resources.
4. **Maicol + Jhoan (4 min):** demo en vivo de la prueba 1, mostrando el panel de Tools, y luego el dashboard.
5. **Newman (1 min):** pruebas 2–5 y errores controlados.
6. **Maicol (1 min):** limitaciones y siguientes pasos (voz, agentes, dashboard en tiempo real).

## Plan B
Grabar un video de 2 minutos de la demo funcionando, por si falla internet o la API.
