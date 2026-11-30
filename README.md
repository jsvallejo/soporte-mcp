# Mesa de Ayuda MCP (Reto 4 – Soporte técnico)

Arquitectura: `Navegador (static/index.html)` → `FastAPI (app.py)` → `Claude API` + `Cliente MCP` → `Servidor MCP (server.py)` → `SQLite (tickets.db)` + `kb/*.md`

## Ejecutar (Windows)
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      (elige tu API de IA y pega tu key; ver comentarios del archivo)
python app.py
```
Abrir http://127.0.0.1:8000

## MCP
- Tools: `crear_ticket`, `clasificar_incidente`, `buscar_tickets_similares`, `buscar_solucion`, `leer_manual`, `listar_tickets`, `actualizar_ticket`
- Resources: `kb://documentos`, `kb://{nombre}.md`
- Transporte: stdio. También puedes conectarlo a Claude Desktop apuntando a `server.py`.
- Seguridad: validación de entradas, estados/categorías con lista blanca, SQL parametrizado, anti path-traversal en Resources, servidor solo en 127.0.0.1, sin acciones de borrado.

## API de IA
Cada integrante puede usar la que quiera: NVIDIA (gratis), cualquier API compatible con OpenAI (Groq, OpenRouter, Gemini, Ollama local) o Claude. Se configura solo en `.env`; el modelo debe soportar *tool calling*.
