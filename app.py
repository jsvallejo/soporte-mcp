r"""Backend de la Mesa de Ayuda: API web + cliente MCP + agente (Claude).

Frontend (static/index.html) -> FastAPI -> Cliente MCP (stdio) -> servidor MCP (server.py)
                                       \-> Claude API (tool use con las Tools del servidor MCP)
"""
import os, sys, json, time, contextlib
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

BASE = os.path.dirname(os.path.abspath(__file__))


def cargar_env():
    ruta = os.path.join(BASE, ".env")
    if os.path.isfile(ruta):
        for linea in open(ruta, encoding="utf-8"):
            if "=" in linea and not linea.strip().startswith("#"):
                k, v = linea.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


cargar_env()
NVIDIA_URL = "https://integrate.api.nvidia.com/v1"
# Modelos gratuitos de NVIDIA con tool calling, en orden de preferencia. Si uno está retirado
# (error 404/410) se prueba el siguiente automáticamente. NVIDIA_MODEL (en .env) va primero.
NVIDIA_MODELOS = [m for m in [os.environ.get("NVIDIA_MODEL"), "openai/gpt-oss-120b",
                              "nvidia/nemotron-3-super-120b-a12b", "openai/gpt-oss-20b",
                              "deepseek-ai/deepseek-v3.2"] if m]
NVIDIA_MODEL = NVIDIA_MODELOS[0]
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5")


def proveedor():
    """Elige el proveedor de IA:
    - 'openai'   -> cualquier API compatible con OpenAI (Groq, OpenRouter, Gemini, Ollama...) con LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
    - 'nvidia'   -> NVIDIA (gratis) con NVIDIA_API_KEY
    - 'anthropic'-> Claude con ANTHROPIC_API_KEY
    """
    p = os.environ.get("LLM_PROVIDER", "").lower()
    if p in ("nvidia", "anthropic", "openai"):
        return p
    if os.environ.get("LLM_BASE_URL"):
        return "openai"
    return "nvidia" if os.environ.get("NVIDIA_API_KEY") else "anthropic"


def modelo():
    p = proveedor()
    if p == "openai":
        return os.environ.get("LLM_MODEL", "(define LLM_MODEL)")
    return NVIDIA_MODEL if p == "nvidia" else ANTHROPIC_MODEL


def hay_key():
    p = proveedor()
    if p == "openai":  # Ollama local no requiere key real
        return bool(os.environ.get("LLM_BASE_URL") and os.environ.get("LLM_MODEL"))
    return bool(os.environ.get("NVIDIA_API_KEY" if p == "nvidia" else "ANTHROPIC_API_KEY"))


class Estado:
    session: ClientSession = None
    tools: list = []


E = Estado()


@contextlib.asynccontextmanager
async def lifespan(app):
    params = StdioServerParameters(command=sys.executable, args=[os.path.join(BASE, "server.py")],
                                   env={k: v for k, v in os.environ.items() if k in ("TICKETS_DB", "SYSTEMROOT", "PATH")})
    async with contextlib.AsyncExitStack() as stack:
        r, w = await stack.enter_async_context(stdio_client(params))
        E.session = await stack.enter_async_context(ClientSession(r, w))
        await E.session.initialize()
        E.tools = (await E.session.list_tools()).tools
        yield


app = FastAPI(title="Mesa de Ayuda MCP", lifespan=lifespan)


async def llamar_tool(nombre: str, args: dict):
    t0 = time.time()
    try:
        res = await E.session.call_tool(nombre, args)
        texto = res.content[0].text if res.content else "{}"
        try:
            data = json.loads(texto)
        except Exception:
            data = {"texto": texto}
        if res.isError:
            data = {"error": texto}
    except Exception as ex:  # manejo de errores
        data = {"error": f"Fallo al ejecutar la herramienta: {ex}"}
    return data, int((time.time() - t0) * 1000)


@app.get("/")
async def home():
    return FileResponse(os.path.join(BASE, "static", "index.html"))


@app.get("/api/config")
async def config():
    return {"modelo": f"{proveedor()} · {modelo()}", "api_key": hay_key(),
            "tools": [{"name": t.name, "description": t.description} for t in E.tools]}


class ToolReq(BaseModel):
    args: dict = Field(default_factory=dict)


@app.post("/api/tool/{nombre}")
async def tool_directa(nombre: str, req: ToolReq):
    """La interfaz (formularios, paneles) también usa las Tools del servidor MCP."""
    if nombre not in {t.name for t in E.tools}:
        raise HTTPException(404, "Herramienta no existe")
    data, ms = await llamar_tool(nombre, req.args)
    return {"tool": nombre, "args": req.args, "resultado": data, "ms": ms}


@app.get("/api/resources")
async def recursos():
    idx, _ = None, None
    res = await E.session.read_resource("kb://documentos")
    return json.loads(res.contents[0].text)


@app.get("/api/resource/{nombre}")
async def recurso(nombre: str):
    try:
        res = await E.session.read_resource(f"kb://{nombre}")
        return {"uri": f"kb://{nombre}", "contenido": res.contents[0].text}
    except Exception as ex:
        raise HTTPException(404, f"No se pudo leer el recurso: {ex}")


class ChatReq(BaseModel):
    mensajes: list = Field(..., max_length=30)


@app.post("/api/chat")
async def chat(req: ChatReq):
    if not hay_key():
        return JSONResponse({"error": "Falta la API key. Crea el archivo .env con NVIDIA_API_KEY (ver README)."}, status_code=400)
    msgs = [{"role": m["role"], "content": str(m["content"])[:4000]} for m in req.mensajes
            if m.get("role") in ("user", "assistant")]
    traza = []
    try:
        if proveedor() in ("nvidia", "openai"):
            texto = await _chat_openai(msgs, traza)
        else:
            texto = await _chat_anthropic(msgs, traza)
        return {"respuesta": texto, "traza": traza}
    except Exception as ex:
        return JSONResponse({"error": f"Error con el modelo: {ex}", "traza": traza}, status_code=502)


async def _chat_openai(msgs, traza):
    """NVIDIA (API compatible con OpenAI) con tool calling sobre las Tools MCP."""
    global NVIDIA_MODEL
    from openai import AsyncOpenAI, APIStatusError
    if proveedor() == "openai":  # API genérica compatible con OpenAI
        cli = AsyncOpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ.get("LLM_API_KEY") or "sin-key")
        modelos = [os.environ["LLM_MODEL"]]
    else:
        cli = AsyncOpenAI(base_url=NVIDIA_URL, api_key=os.environ["NVIDIA_API_KEY"])
        modelos = [NVIDIA_MODEL] + [x for x in NVIDIA_MODELOS if x != NVIDIA_MODEL]
    tools = [{"type": "function", "function": {"name": t.name, "description": t.description,
              "parameters": t.inputSchema}} for t in E.tools]
    m = [{"role": "system", "content": SYSTEM}] + msgs
    candidatos = list(modelos)
    for _ in range(6):
        msg = None
        for mod in list(candidatos):
            try:
                r = await cli.chat.completions.create(model=mod, messages=m, tools=tools,
                                                      tool_choice="auto", temperature=0.2, max_tokens=1500)
                msg = r.choices[0].message
                if proveedor() == "nvidia":
                    NVIDIA_MODEL = mod  # recuerda el que funciona
                break
            except APIStatusError as ex:
                if ex.status_code in (403, 404, 410):  # modelo retirado o inexistente: probar el siguiente
                    candidatos.remove(mod)
                    continue
                raise
        if msg is None:
            raise RuntimeError("Ningún modelo disponible (403/404/410). Revisa el id del modelo en .env.")
        if not msg.tool_calls:
            return msg.content or ""
        m.append({"role": "assistant", "content": msg.content or "",
                  "tool_calls": [{"id": c.id, "type": "function",
                                  "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                 for c in msg.tool_calls]})
        for c in msg.tool_calls:
            try:
                args = json.loads(c.function.arguments or "{}")
            except Exception:
                args = {}
            data, ms = await llamar_tool(c.function.name, args)
            traza.append({"tool": c.function.name, "args": args, "resultado": data, "ms": ms})
            m.append({"role": "tool", "tool_call_id": c.id, "content": json.dumps(data, ensure_ascii=False)[:6000]})
    return "Se alcanzó el máximo de pasos. Intenta una consulta más concreta."


async def _chat_anthropic(msgs, traza):
    import anthropic
    cli = anthropic.AsyncAnthropic()
    tools = [{"name": t.name, "description": t.description, "input_schema": t.inputSchema} for t in E.tools]
    for _ in range(6):
        r = await cli.messages.create(model=ANTHROPIC_MODEL, max_tokens=1200, system=SYSTEM, tools=tools, messages=msgs)
        if r.stop_reason != "tool_use":
            return "".join(b.text for b in r.content if b.type == "text")
        msgs.append({"role": "assistant", "content": [b.model_dump() for b in r.content]})
        resultados = []
        for b in r.content:
            if b.type == "tool_use":
                data, ms = await llamar_tool(b.name, b.input)
                traza.append({"tool": b.name, "args": b.input, "resultado": data, "ms": ms})
                resultados.append({"type": "tool_result", "tool_use_id": b.id,
                                   "content": json.dumps(data, ensure_ascii=False)[:6000]})
        msgs.append({"role": "user", "content": resultados})
    return "Se alcanzó el máximo de pasos. Intenta una consulta más concreta."


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
