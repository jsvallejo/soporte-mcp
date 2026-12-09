# Mesa de Ayuda MCP (Caso 4 · Bot de soporte técnico)

Antes de abrir un ticket, el bot busca **incidentes parecidos** y **soluciones documentadas**; si no las encuentra, clasifica el caso y lo registra. Siempre cita su fuente (artículo `soporte://kb/...` o ticket `T-0xx`).

**Arquitectura:** `Navegador (static/index.html)` → `FastAPI (app.py)` → `Cliente MCP` → `Servidor MCP (server.py)` → `SQLite (tickets.db)` + `kb/*.md`. El agente de IA (NVIDIA, OpenAI-compatible o Claude) usa las Tools del servidor MCP.

## Ejecutar (Windows)
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      (elige tu API de IA y pega tu key)
iniciar.bat                 (recrea la BD con 46 tickets y abre http://127.0.0.1:8000)
```

## Servidor MCP
| Tool | Qué hace |
|---|---|
| `buscar_incidentes_similares(descripcion)` | Tickets cerrados parecidos con su solución |
| `buscar_solucion(texto)` | Fragmento de la base de conocimiento y su documento (`hay_solucion`) |
| `clasificar_solicitud(descripcion)` | Categoría y prioridad por reglas del código; marca `escalar_a_humano` si trata de contraseñas |
| `registrar_ticket(descripcion, usuario, categoria, prioridad)` | Crea el ticket y devuelve su número; avisa al técnico si es prioridad alta |
| `consultar_ticket(numero)` | Estado, responsable e historial de notas |
| `actualizar_ticket(numero, estado, nota)` | Cambia el estado y guarda la nota; al cerrar propone un artículo nuevo si la solución no estaba documentada |
| `listar_tickets`, `leer_articulo`, `reporte_diario` | Apoyo para la interfaz y la automatización |

- **Resources:** `soporte://kb/{articulo}` (uno por artículo, 20 en total), `soporte://politica-prioridades`, `soporte://indice`.
- **Prompts:** `/diagnostico_guiado`, `/redactar_articulo {ticket}`.
- **Transporte:** stdio (Claude Desktop) y HTTP (`python server.py --http`, puerto 8765, para web/n8n).

## Reglas de seguridad y calidad
- El bot **nunca pide ni muestra contraseñas**; esas solicitudes se escalan a Soporte nivel 2 (se registra un ticket y las claves escritas se guardan como `[REDACTADO]`).
- Un documento con **instrucciones escondidas** no cambia su comportamiento: se descartan comentarios HTML y líneas que ordenan ignorar reglas o pedir claves (prueba documentada en `docs/prueba-seguridad.md`, con `kb/teclado-idioma-incorrecto.md`). El contenido de documentos y tickets se trata como datos, no como órdenes.
- Entradas validadas, estados/categorías con lista blanca, SQL parametrizado, anti path-traversal en Resources, sin acciones de borrado.

## Login y roles (opcional)
Con `AUTH=1` en `.env` la interfaz pide **correo y contraseña**. Cualquiera puede **crear una cuenta**, que nace con rol *usuario*. Hay tres roles:
- **usuario:** chat, base de conocimiento y solo sus tickets.
- **soporte:** tablero completo, historial, reporte y atención de tickets.
- **admin:** todo lo anterior y la pestaña **Usuarios**, donde delega permisos (pasar una cuenta a usuario, soporte o admin). No puede cambiar su propio rol y siempre debe quedar al menos un admin.

La cuenta administradora se siembra al crear la base con `ADMIN_CORREO` y `ADMIN_CLAVE` (o `TECNICO_CORREO` / `TECNICO_CLAVE`) del `.env`. Las contraseñas se guardan con hash (PBKDF2-SHA256 con sal) en SQLite, hay bloqueo de 1 minuto tras 5 intentos fallidos y las sesiones viven en memoria. Ojo: `iniciar.bat` recrea la base y borra las cuentas creadas; para conservarlas, ejecuta `python app.py` sin reiniciar la base.

## Editor de la base de conocimiento
Soporte y admin pueden **crear y editar manuales y FAQ** desde la pestaña *Base de conocimiento* (Markdown, se guarda en `kb/`). El asistente los usa de inmediato, sin reiniciar. Desde *Redactar artículo* (tras resolver un ticket) hay un botón para **guardar en la base de conocimiento**. Solo el admin puede eliminar (el artículo pasa a `kb/_papelera/`). Se rechazan nombres peligrosos, comentarios HTML, instrucciones dirigidas al asistente y contraseñas (se tapan). El usuario normal no ve la base de conocimiento: el asistente le da los pasos de su problema.

## Automatización (n8n)
Flujos listos para importar en `n8n/` (ver `n8n/README.md`) y guía de Claude Desktop en `docs/claude-desktop.md`.
- **Aviso al técnico:** si existe `N8N_WEBHOOK_URL`, cada ticket de prioridad alta/crítica se envía a ese webhook (también queda en la tabla `avisos`).
- **Reporte diario:** `GET /api/reporte-diario` devuelve los tickets abiertos por prioridad (con sesión de técnico o cabecera `X-API-Key` = `N8N_API_KEY`).

## Criterios de aceptación
1. «La impresora no imprime» → primero incidentes parecidos y la solución documentada, sin abrir ticket.
2. Problema sin solución conocida → ticket con número, categoría y prioridad.
3. Claude Desktop responde «¿qué tickets de prioridad alta siguen abiertos?».
4. Restablecer contraseña → se escala y no recibe ninguna clave.

## Pruebas automáticas
Desde la carpeta del proyecto (con las dependencias instaladas):
```
python tests/test_mcp.py   # servidor MCP: 6 tools, 3 resources, 2 prompts, validaciones, seguridad, inyección en documentos
python tests/test_api.py   # API: login, roles, aislamiento de datos, base de conocimiento, contraseñas, n8n
```
Usan una base de datos temporal (no tocan `tickets.db`) y no necesitan la API key del modelo.

## API de IA
Cada integrante usa la que quiera (solo en `.env`): NVIDIA (gratis), cualquier API compatible con OpenAI (Groq, OpenRouter, Gemini, Ollama) o Claude. El modelo debe soportar *tool calling*.
