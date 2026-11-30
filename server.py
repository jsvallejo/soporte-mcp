"""Servidor MCP de Mesa de Ayuda (soporte técnico).

Tools: crear_ticket, clasificar_incidente, buscar_tickets_similares,
       buscar_solucion, leer_manual, listar_tickets, actualizar_ticket
Resources: kb://documentos (índice), kb://{nombre} (manuales y FAQ en Markdown)
Transporte: stdio.
"""
import os, re, json, unicodedata
from datetime import datetime
from mcp.server.fastmcp import FastMCP
import db

KB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb")
mcp = FastMCP("mesa-de-ayuda")

STOP = set("el la los las un una unos unas de del al y o u a en con por para que se no si mi me mis su sus es son lo le les ya hay pero como mas muy este esta estos estas sin sobre cuando desde tengo tiene esta estan fue ser".split())

REGLAS = {
    "red": ["internet", "red", "wifi", "wi-fi", "vpn", "router", "switch", "conexion", "ethernet", "access point", "dns", "ping"],
    "hardware": ["enciende", "pantalla", "disco", "ram", "fuente", "teclado", "mouse", "monitor", "proyector", "lento", "ventilador", "bateria", "usb", "azul", "equipo", "computador", "pc"],
    "cuentas": ["contrasena", "password", "usuario", "correo", "login", "sesion", "bloqueada", "bloqueado", "acceso", "cuenta", "permiso", "iniciar"],
    "impresoras": ["impresora", "imprime", "imprimir", "toner", "tinta", "atasca", "escaner", "papel"],
    "software": ["programa", "aplicacion", "office", "excel", "word", "teams", "instalar", "virus", "error", "licencia", "actualizacion", "navegador", "abre", "cierra"],
}
CRITICAS = ["todos", "toda", "nadie", "caido", "sin servicio", "servidor", "urgente", "critico", "aula", "area completa", "toda la oficina"]
ALTAS = ["no enciende", "no puedo trabajar", "virus", "infectado", "bloqueado", "no abre", "pantalla azul", "perdi", "no funciona"]
BAJAS = ["solicitud", "cuenta nueva", "mejora", "consulta", "instalar", "olvide", "cuota", "como "]


def norm(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def tokens(t: str):
    return {w for w in re.findall(r"[a-z0-9]+", norm(t)) if len(w) > 2 and w not in STOP}


def _clasificar(texto: str):
    n = norm(texto)
    puntos = {c: sum(1 for k in kw if k in n) for c, kw in REGLAS.items()}
    cat = max(puntos, key=puntos.get)
    if puntos[cat] == 0:
        cat = "otro"
    if any(k in n for k in CRITICAS):
        pri = "critica"
    elif any(k in n for k in ALTAS):
        pri = "alta"
    elif any(k in n for k in BAJAS):
        pri = "baja"
    else:
        pri = "media"
    return cat, pri, puntos


def _fila(r):
    return {k: r[k] for k in r.keys()}


@mcp.tool()
def clasificar_incidente(descripcion: str) -> dict:
    """Clasifica un incidente de soporte: devuelve categoría (hardware, red, software,
    cuentas, impresoras, otro) y prioridad (baja, media, alta, critica) sugeridas."""
    if not descripcion or len(descripcion.strip()) < 5:
        return {"error": "La descripción debe tener al menos 5 caracteres."}
    cat, pri, puntos = _clasificar(descripcion)
    return {"categoria": cat, "prioridad": pri, "coincidencias_por_categoria": puntos}


@mcp.tool()
def buscar_tickets_similares(descripcion: str, limite: int = 3) -> dict:
    """Busca en el historial de tickets los más parecidos a la descripción dada
    (con su solución si ya fueron resueltos)."""
    if not descripcion or len(descripcion.strip()) < 3:
        return {"error": "Indica una descripción para buscar."}
    limite = max(1, min(int(limite), 10))
    q = tokens(descripcion)
    con = db.conectar()
    filas = con.execute("SELECT * FROM tickets").fetchall()
    con.close()
    res = []
    for r in filas:
        t = tokens(r["titulo"] + " " + r["descripcion"])
        inter = q & t
        if inter:
            score = len(inter) / len(q | t)
            res.append((score, r, sorted(inter)))
    res.sort(key=lambda x: x[0], reverse=True)
    out = []
    for score, r, inter in res[:limite]:
        d = _fila(r)
        d["similitud"] = round(score, 2)
        d["palabras_en_comun"] = inter
        out.append(d)
    return {"consulta": descripcion, "total": len(out), "tickets": out}


def _chunks_kb():
    for nombre in sorted(os.listdir(KB_DIR)):
        if not nombre.endswith(".md"):
            continue
        with open(os.path.join(KB_DIR, nombre), encoding="utf-8") as f:
            texto = f.read()
        partes = re.split(r"\n(?=## |\*\*)", texto)
        for p in partes:
            if p.strip():
                yield nombre, p.strip()


@mcp.tool()
def buscar_solucion(consulta: str, limite: int = 3) -> dict:
    """Busca procedimientos de solución en la base de conocimiento (manuales y FAQ en
    Markdown) y en las soluciones de tickets resueltos."""
    if not consulta or len(consulta.strip()) < 3:
        return {"error": "Indica el problema a resolver."}
    limite = max(1, min(int(limite), 6))
    q = tokens(consulta)
    docs = []
    for nombre, p in _chunks_kb():
        t = tokens(p)
        inter = q & t
        if inter:
            docs.append((len(inter) / max(len(q), 1), nombre, p, sorted(inter)))
    docs.sort(key=lambda x: x[0], reverse=True)
    manuales = [{"documento": n, "recurso": f"kb://{n}", "relevancia": round(s, 2), "fragmento": p[:900]}
                for s, n, p, _ in docs[:limite]]
    con = db.conectar()
    filas = con.execute("SELECT * FROM tickets WHERE solucion IS NOT NULL").fetchall()
    con.close()
    hist = []
    for r in filas:
        t = tokens(r["titulo"] + " " + r["descripcion"])
        inter = q & t
        if inter:
            hist.append((len(inter) / len(q | t), r))
    hist.sort(key=lambda x: x[0], reverse=True)
    historico = [{"ticket_id": r["id"], "titulo": r["titulo"], "solucion": r["solucion"], "similitud": round(s, 2)}
                 for s, r in hist[:limite]]
    return {"consulta": consulta, "manuales": manuales, "soluciones_historicas": historico}


@mcp.tool()
def leer_manual(nombre: str = "") -> dict:
    """Lee un manual o FAQ completo de la base de conocimiento (Resource kb://<nombre>).
    Sin nombre devuelve la lista de documentos disponibles. Úsala después de buscar_solucion
    para dar al usuario el procedimiento completo."""
    disponibles = sorted(f for f in os.listdir(KB_DIR) if f.endswith(".md"))
    if not nombre:
        return {"documentos": disponibles}
    nombre = nombre.strip().replace("kb://", "")
    if not nombre.endswith(".md"):
        nombre += ".md"
    if nombre not in disponibles:  # lista blanca: evita path traversal
        return {"error": f"No existe el documento {nombre}.", "documentos": disponibles}
    return {"recurso": f"kb://{nombre}", "contenido": leer_documento(nombre)}


@mcp.tool()
def crear_ticket(titulo: str, descripcion: str, solicitante: str,
                 categoria: str = "", prioridad: str = "") -> dict:
    """Registra un nuevo ticket de soporte. Si no se indica categoría o prioridad,
    se clasifican automáticamente."""
    titulo, descripcion, solicitante = (titulo or "").strip(), (descripcion or "").strip(), (solicitante or "").strip()
    errores = []
    if len(titulo) < 4: errores.append("El título debe tener al menos 4 caracteres.")
    if len(titulo) > 120: errores.append("El título no puede superar 120 caracteres.")
    if len(descripcion) < 10: errores.append("La descripción debe tener al menos 10 caracteres.")
    if len(solicitante) < 2: errores.append("Indica quién solicita (solicitante).")
    if categoria and categoria not in db.CATEGORIAS: errores.append(f"Categoría inválida. Use: {db.CATEGORIAS}")
    if prioridad and prioridad not in db.PRIORIDADES: errores.append(f"Prioridad inválida. Use: {db.PRIORIDADES}")
    if errores:
        return {"creado": False, "errores": errores}
    auto_c, auto_p, _ = _clasificar(titulo + " " + descripcion)
    categoria = categoria or auto_c
    prioridad = prioridad or auto_p
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
    con = db.conectar()
    cur = con.execute(
        "INSERT INTO tickets (titulo,descripcion,categoria,prioridad,estado,solicitante,creado,actualizado) VALUES (?,?,?,?,?,?,?,?)",
        (titulo, descripcion, categoria, prioridad, "abierto", solicitante, ahora, ahora))
    con.commit()
    tid = cur.lastrowid
    con.close()
    return {"creado": True, "ticket_id": tid, "categoria": categoria, "prioridad": prioridad,
            "estado": "abierto", "mensaje": f"Ticket #{tid} registrado correctamente."}


@mcp.tool()
def listar_tickets(estado: str = "", categoria: str = "", limite: int = 20) -> dict:
    """Lista tickets filtrando por estado (abierto, en_proceso, resuelto, cerrado)
    y/o categoría. Sin filtros devuelve los más recientes."""
    if estado and estado not in db.ESTADOS:
        return {"error": f"Estado inválido. Use: {db.ESTADOS}"}
    if categoria and categoria not in db.CATEGORIAS:
        return {"error": f"Categoría inválida. Use: {db.CATEGORIAS}"}
    sql, par = "SELECT * FROM tickets WHERE 1=1", []
    if estado: sql += " AND estado=?"; par.append(estado)
    if categoria: sql += " AND categoria=?"; par.append(categoria)
    sql += " ORDER BY id DESC LIMIT ?"; par.append(max(1, min(int(limite), 100)))
    con = db.conectar()
    filas = [_fila(r) for r in con.execute(sql, par).fetchall()]
    resumen = {r["estado"]: r["n"] for r in con.execute("SELECT estado, COUNT(*) n FROM tickets GROUP BY estado")}
    con.close()
    return {"total": len(filas), "resumen_por_estado": resumen, "tickets": filas}


@mcp.tool()
def actualizar_ticket(ticket_id: int, estado: str, solucion: str = "") -> dict:
    """Cambia el estado de un ticket (abierto, en_proceso, resuelto, cerrado).
    Para resuelto/cerrado se requiere indicar la solución aplicada."""
    if estado not in db.ESTADOS:
        return {"actualizado": False, "error": f"Estado inválido. Use: {db.ESTADOS}"}
    con = db.conectar()
    r = con.execute("SELECT * FROM tickets WHERE id=?", (int(ticket_id),)).fetchone()
    if not r:
        con.close()
        return {"actualizado": False, "error": f"No existe el ticket #{ticket_id}."}
    if estado in ("resuelto", "cerrado") and not (solucion.strip() or r["solucion"]):
        con.close()
        return {"actualizado": False, "error": "Para resolver o cerrar un ticket debes indicar la solución aplicada."}
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
    con.execute("UPDATE tickets SET estado=?, solucion=COALESCE(NULLIF(?,''), solucion), actualizado=? WHERE id=?",
                (estado, solucion.strip(), ahora, int(ticket_id)))
    con.commit(); con.close()
    return {"actualizado": True, "ticket_id": int(ticket_id), "estado": estado}


# ---------------- Resources ----------------
@mcp.resource("kb://documentos")
def indice_kb() -> str:
    """Índice de documentos de la base de conocimiento."""
    return json.dumps(sorted(f for f in os.listdir(KB_DIR) if f.endswith(".md")), ensure_ascii=False)


@mcp.resource("kb://{nombre}")
def leer_documento(nombre: str) -> str:
    """Lee un manual o FAQ de la base de conocimiento (Markdown)."""
    if not re.fullmatch(r"[A-Za-z0-9_\-]+\.md", nombre):  # evita path traversal
        raise ValueError("Nombre de documento inválido.")
    ruta = os.path.join(KB_DIR, nombre)
    if not os.path.isfile(ruta):
        raise ValueError(f"No existe el documento {nombre}.")
    with open(ruta, encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    db.init_db()
    mcp.run(transport="stdio")
