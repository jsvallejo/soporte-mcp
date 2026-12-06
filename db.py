"""Base de datos SQLite de tickets de soporte (capa de datos)."""
import sqlite3, os, hashlib, secrets
from datetime import datetime, timedelta

def _cargar_env():
    """Lee el .env (para claves de demo y TICKETS_DB) aunque se ejecute `python db.py` solo."""
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.isfile(ruta):
        for linea in open(ruta, encoding="utf-8"):
            if "=" in linea and not linea.strip().startswith("#"):
                k, v = linea.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_cargar_env()
DB_PATH = os.environ.get("TICKETS_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "tickets.db")

CATEGORIAS = ["hardware", "red", "software", "cuentas", "impresoras", "otro"]
PRIORIDADES = ["baja", "media", "alta", "critica"]
ESTADOS = ["abierto", "en_proceso", "resuelto", "cerrado"]
# Responsable por categoría (datos ficticios). Las contraseñas las atiende una persona (nivel 2).
RESPONSABLES = {"hardware": "Téc. Laura Gómez", "impresoras": "Téc. Laura Gómez", "red": "Téc. Andrés Ríos",
                "software": "Téc. Camila Torres", "cuentas": "Soporte nivel 2 (persona)", "otro": "Mesa de ayuda"}


def conectar():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = conectar()
    con.execute("""CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titulo TEXT NOT NULL,
        descripcion TEXT NOT NULL,
        categoria TEXT NOT NULL,
        prioridad TEXT NOT NULL,
        estado TEXT NOT NULL DEFAULT 'abierto',
        solicitante TEXT,
        solucion TEXT,
        responsable TEXT,
        creado TEXT NOT NULL,
        actualizado TEXT NOT NULL)""")
    if "responsable" not in [c[1] for c in con.execute("PRAGMA table_info(tickets)")]:  # migración de bases viejas
        con.execute("ALTER TABLE tickets ADD COLUMN responsable TEXT")
    con.execute("""CREATE TABLE IF NOT EXISTS ticket_notas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id INTEGER NOT NULL,
        fecha TEXT NOT NULL,
        autor TEXT NOT NULL,
        estado TEXT,
        nota TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS avisos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id INTEGER NOT NULL,
        para TEXT NOT NULL,
        mensaje TEXT NOT NULL,
        fecha TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS conversaciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rol TEXT NOT NULL,
        contenido TEXT NOT NULL,
        herramientas TEXT,
        fecha TEXT NOT NULL)""")
    if con.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] == 0:
        _seed(con)
    con.commit()
    con.close()


SEED = [
 ("PC no enciende", "El computador de contabilidad no enciende, no hay luces ni ventilador.", "hardware", "alta", "cerrado", "Marta R.", "Se reemplazó la fuente de poder; el equipo encendió normal."),
 ("PC muy lento al iniciar", "Windows tarda más de 10 minutos en iniciar sesión y se congela.", "hardware", "media", "cerrado", "Carlos P.", "Se cambió el disco HDD por SSD y se reinstaló Windows."),
 ("Pantalla azul al abrir Excel", "Aparece pantalla azul (BSOD) cada vez que se abre un archivo grande de Excel.", "software", "alta", "cerrado", "Luisa M.", "Se actualizaron controladores de video y se reparó Office."),
 ("Sin internet en el aula 3", "Ningún equipo del aula 3 tiene acceso a internet, el Wi-Fi no aparece.", "red", "critica", "cerrado", "Prof. Andrés", "El access point estaba desconectado del switch; se reconectó el cable de red."),
 ("Wi-Fi intermitente en biblioteca", "El Wi-Fi se cae cada pocos minutos en la biblioteca.", "red", "media", "cerrado", "Bibliotecaria", "Se cambió el canal del access point y se actualizó el firmware."),
 ("No puedo iniciar sesión en el correo", "El correo institucional dice contraseña incorrecta, pero estoy segura de que es la correcta.", "cuentas", "media", "cerrado", "Diana S.", "La cuenta estaba bloqueada por intentos fallidos; se desbloqueó y se restableció la contraseña."),
 ("Olvidé mi contraseña del sistema académico", "No recuerdo la contraseña de acceso al sistema académico.", "cuentas", "baja", "cerrado", "Estudiante Juan", "Se restableció la contraseña desde el panel de administración y se envió enlace de cambio."),
 ("La impresora no imprime", "La impresora de secretaría muestra 'sin conexión' y los trabajos quedan en cola.", "impresoras", "media", "cerrado", "Secretaría", "Se reinició el servicio de cola de impresión y se reinstaló el controlador."),
 ("Impresora atasca papel", "La impresora del laboratorio atasca el papel constantemente.", "impresoras", "baja", "cerrado", "Laboratorio", "Se limpiaron los rodillos y se cambió la bandeja de papel."),
 ("Office pide activación", "Word muestra un aviso de producto sin activar y bloquea la edición.", "software", "media", "cerrado", "Rectoría", "Se reactivó la licencia con la cuenta institucional."),
 ("Programa de nómina no abre", "El programa de nómina se cierra al instante al abrirlo.", "software", "alta", "cerrado", "Talento Humano", "Se ejecutó como administrador y se reinstaló .NET Framework."),
 ("VPN no conecta desde casa", "La VPN corporativa da error 809 al intentar conectarse desde casa.", "red", "alta", "cerrado", "Contabilidad", "Se abrieron los puertos UDP 500 y 4500 en el router doméstico."),
 ("Mouse y teclado no responden", "El teclado y el mouse USB no funcionan después de una actualización.", "hardware", "baja", "cerrado", "Coordinación", "Se reinstalaron los controladores USB y se cambió de puerto."),
 ("Correo lleno", "El buzón está lleno y no recibo mensajes nuevos.", "cuentas", "baja", "cerrado", "Docente", "Se archivaron correos antiguos y se amplió la cuota."),
 ("Disco duro lleno", "El equipo avisa que no hay espacio en disco C:.", "hardware", "media", "cerrado", "Archivo", "Se liberó espacio con limpieza de disco y se movieron archivos a la red."),
 ("Proyector no muestra imagen", "El proyector del salón 5 enciende pero no muestra imagen del portátil.", "hardware", "media", "resuelto", "Prof. Marcela", "Se cambió el cable HDMI y se seleccionó la entrada correcta."),
 ("Equipo infectado con virus", "Aparecen ventanas emergentes y el navegador cambió la página de inicio.", "software", "alta", "resuelto", "Compras", "Se ejecutó análisis completo con antivirus y se eliminaron extensiones maliciosas."),
 ("No hay red en una oficina", "Un solo equipo de la oficina 12 no tiene red, los demás funcionan.", "red", "media", "en_proceso", "Oficina 12", None),
 ("Solicitud de cuenta nueva", "Ingresó un nuevo docente y necesita usuario de correo y acceso al sistema.", "cuentas", "baja", "abierto", "Talento Humano", None),
 ("Teams no abre cámara", "En Teams la cámara no se activa durante las clases virtuales.", "software", "media", "abierto", "Prof. Sandra", None),
]

SEED += [
 ("Teclado con teclas pegadas", "Varias teclas del teclado no responden o se quedan pegadas.", "hardware", "baja", "cerrado", "Archivo", "Se limpió el teclado con aire comprimido y se cambió por uno nuevo."),
 ("Monitor parpadea", "El monitor parpadea y muestra líneas horizontales.", "hardware", "media", "cerrado", "Compras", "Se cambió el cable de video y se bajó la frecuencia de refresco."),
 ("Portátil no carga", "El portátil no carga la batería aunque está conectado.", "hardware", "alta", "cerrado", "Prof. Julián", "Se reemplazó el cargador defectuoso."),
 ("Ruido fuerte en el computador", "El computador hace un ruido fuerte y se calienta mucho.", "hardware", "media", "resuelto", "Biblioteca", "Se limpió el ventilador y se cambió la pasta térmica."),
 ("Sin acceso a la carpeta compartida", "No puedo abrir la carpeta compartida de contabilidad, dice acceso denegado.", "cuentas", "media", "cerrado", "Contabilidad", "Se agregó el usuario al grupo con permisos de la carpeta."),
 ("Cambio de contraseña caducada", "El sistema dice que mi contraseña caducó y no me deja entrar.", "cuentas", "baja", "cerrado", "Docente", "Se restableció la contraseña y se pidió cambio en el siguiente ingreso."),
 ("Cuenta de exalumno aún activa", "Se detectó una cuenta activa de un funcionario retirado.", "cuentas", "alta", "cerrado", "Talento Humano", "Se deshabilitó la cuenta y se revocaron los accesos."),
 ("Red lenta en toda la sede", "Todos los equipos de la sede navegan muy lento desde la mañana.", "red", "critica", "cerrado", "Rectoría", "Un equipo generaba tráfico excesivo; se aisló y se reinició el switch principal."),
 ("No resuelve páginas internas", "No se abre el portal interno por nombre, pero sí por IP.", "red", "alta", "cerrado", "Coordinación", "Se corrigió el servidor DNS configurado en los equipos."),
 ("Cable de red dañado", "El equipo de la recepción pierde la conexión al mover el cable.", "red", "baja", "cerrado", "Recepción", "Se cambió el cable de red y el conector."),
 ("Excel se cierra solo", "Excel se cierra inesperadamente al guardar archivos grandes.", "software", "media", "cerrado", "Contabilidad", "Se reparó la instalación de Office y se desactivaron complementos."),
 ("Navegador con anuncios", "Chrome muestra anuncios y cambió el buscador.", "software", "media", "cerrado", "Compras", "Se eliminaron extensiones sospechosas y se restableció el navegador."),
 ("Actualización de Windows falla", "La actualización de Windows falla con error 0x80070002.", "software", "media", "cerrado", "Archivo", "Se ejecutó el solucionador de Windows Update y se reiniciaron los servicios."),
 ("No abre el sistema académico", "El sistema académico muestra pantalla en blanco en el navegador.", "software", "alta", "cerrado", "Secretaría", "Se borró la caché del navegador y se actualizó."),
 ("Antivirus caducado", "El antivirus indica que la licencia está vencida.", "software", "media", "resuelto", "Laboratorio", "Se renovó la licencia y se actualizó el antivirus."),
 ("Impresora sale con rayas", "Las hojas salen con rayas y manchas negras.", "impresoras", "baja", "cerrado", "Coordinación", "Se limpió el cabezal y se cambió el tóner."),
 ("Impresora de red no aparece", "La impresora compartida no aparece en la lista del equipo nuevo.", "impresoras", "media", "cerrado", "Contabilidad", "Se agregó la impresora por dirección IP y se instaló el controlador."),
 ("Escáner no digitaliza", "El escáner multifuncional no envía los documentos al correo.", "impresoras", "media", "en_proceso", "Secretaría", None),
 ("Sin sonido en videollamadas", "No se escucha ni se oye en las reuniones de Teams.", "software", "media", "abierto", "Prof. Camila", None),
 ("Solicitud de instalación de software", "Necesito instalar un programa de diseño en mi equipo.", "software", "baja", "abierto", "Comunicaciones", None),
 ("No llegan correos externos", "El buzón institucional no recibe correos de remitentes externos desde ayer.", "cuentas", "alta", "en_proceso", "Usuario04", None),
 ("Programa de facturación se cierra", "El programa de facturación se cierra solo al emitir facturas y no puedo trabajar.", "software", "alta", "abierto", "Facturación", None),
 ("Servidor de archivos no responde", "Nadie en contabilidad puede abrir la carpeta del servidor de archivos.", "red", "critica", "abierto", "Contabilidad", None),
 ("Solicitud de instalación de Python", "Solicito instalar Python para las clases de programación.", "software", "baja", "abierto", "Usuario05", None),
 ("Mi PC no enciende", "Mi computador no enciende desde esta mañana y no puedo trabajar.", "hardware", "alta", "abierto", "usuario", None),
 ("La impresora del piso 2 no imprime", "La impresora del piso 2 no imprime y los trabajos quedan en cola.", "impresoras", "media", "cerrado", "usuario", "Se reinició la cola de impresión y se reinstaló el controlador."),
]


def _seed(con):
    ahora = datetime.now()
    for i, (t, d, c, p, e, s, sol) in enumerate(SEED):
        f = (ahora - timedelta(days=len(SEED) - i, hours=i))
        fs, fs2 = f.strftime("%Y-%m-%d %H:%M"), (f + timedelta(hours=3)).strftime("%Y-%m-%d %H:%M")
        resp = RESPONSABLES.get(c, "Mesa de ayuda")
        cur = con.execute(
            "INSERT INTO tickets (titulo,descripcion,categoria,prioridad,estado,solicitante,solucion,responsable,creado,actualizado) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (t, d, c, p, e, s, sol, resp, fs, fs2 if e != "abierto" else fs))
        tid = cur.lastrowid
        con.execute("INSERT INTO ticket_notas (ticket_id,fecha,autor,estado,nota) VALUES (?,?,?,?,?)",
                    (tid, fs, "Bot de soporte", "abierto", f"Ticket registrado por {s}. Categoría {c}, prioridad {p}."))
        if e in ("en_proceso", "resuelto", "cerrado"):
            con.execute("INSERT INTO ticket_notas (ticket_id,fecha,autor,estado,nota) VALUES (?,?,?,?,?)",
                        (tid, fs2, resp, "en_proceso" if e == "en_proceso" else e,
                         sol if sol else "Ticket tomado; en diagnóstico."))


# ---------------- Usuarios (correo + contraseña con hash) ----------------
def _hash(clave, sal_hex):
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), bytes.fromhex(sal_hex), 200_000).hex()


def init_usuarios():
    """Crea la tabla de usuarios y, si está vacía, las dos cuentas de demostración (claves en .env)."""
    con = conectar()
    con.execute("""CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL UNIQUE COLLATE NOCASE,
        correo TEXT NOT NULL UNIQUE COLLATE NOCASE,
        sal TEXT NOT NULL,
        clave_hash TEXT NOT NULL,
        rol TEXT NOT NULL DEFAULT 'usuario',
        creado TEXT NOT NULL)""")
    if con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        for nombre, correo, clave, rol in [
            ("Administrador", os.environ.get("ADMIN_CORREO") or os.environ.get("TECNICO_CORREO", "tecnico@mesa.local"),
             os.environ.get("ADMIN_CLAVE") or os.environ.get("TECNICO_CLAVE", "demo-tecnico"), "admin"),
            ("usuario", os.environ.get("USUARIO_CORREO", "usuario@mesa.local"), os.environ.get("USUARIO_CLAVE", "demo-usuario"), "usuario")]:
            sal = secrets.token_hex(16)
            con.execute("INSERT INTO usuarios (nombre,correo,sal,clave_hash,rol,creado) VALUES (?,?,?,?,?,?)",
                        (nombre, correo, sal, _hash(clave, sal), rol, datetime.now().strftime("%Y-%m-%d %H:%M")))
    con.execute("UPDATE usuarios SET rol='admin' WHERE rol='tecnico'")  # migración: el rol «tecnico» pasó a «admin»
    con.commit()
    con.close()


ROLES = ["usuario", "soporte", "admin"]


def listar_usuarios():
    con = conectar()
    filas = [dict(r) for r in con.execute("SELECT nombre, correo, rol, creado FROM usuarios ORDER BY id")]
    con.close()
    return filas


def cambiar_rol(correo, rol):
    """Devuelve (True, None) o (False, motivo). Siempre debe quedar al menos un administrador."""
    if rol not in ROLES:
        return False, f"Rol inválido. Usa: {', '.join(ROLES)}."
    con = conectar()
    u = con.execute("SELECT * FROM usuarios WHERE correo=?", (correo.strip(),)).fetchone()
    if not u:
        con.close()
        return False, "No existe esa cuenta."
    if u["rol"] == "admin" and rol != "admin" and con.execute("SELECT COUNT(*) FROM usuarios WHERE rol='admin'").fetchone()[0] <= 1:
        con.close()
        return False, "Debe quedar al menos un administrador."
    con.execute("UPDATE usuarios SET rol=? WHERE correo=?", (rol, correo.strip()))
    con.commit()
    con.close()
    return True, None


def cambiar_clave(correo, nueva):
    """El administrador restablece la contraseña de una cuenta. Devuelve (True, None) o (False, motivo)."""
    if len(nueva or "") < 8:
        return False, "La contraseña debe tener al menos 8 caracteres."
    con = conectar()
    if not con.execute("SELECT 1 FROM usuarios WHERE correo=?", (correo.strip(),)).fetchone():
        con.close()
        return False, "No existe esa cuenta."
    sal = secrets.token_hex(16)
    con.execute("UPDATE usuarios SET sal=?, clave_hash=? WHERE correo=?", (sal, _hash(nueva, sal), correo.strip()))
    con.commit()
    con.close()
    return True, None


def nombre_en_uso(nombre):
    """El nombre identifica los tickets de cada persona: no puede repetirse ni coincidir con un solicitante existente."""
    con = conectar()
    r = con.execute("SELECT 1 FROM usuarios WHERE nombre=? UNION SELECT 1 FROM tickets WHERE lower(solicitante)=lower(?)",
                    (nombre, nombre)).fetchone()
    con.close()
    return bool(r)


def crear_usuario(nombre, correo, clave, rol="usuario"):
    """Devuelve (True, None) o (False, motivo)."""
    con = conectar()
    try:
        sal = secrets.token_hex(16)
        con.execute("INSERT INTO usuarios (nombre,correo,sal,clave_hash,rol,creado) VALUES (?,?,?,?,?,?)",
                    (nombre, correo, sal, _hash(clave, sal), rol, datetime.now().strftime("%Y-%m-%d %H:%M")))
        con.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "Ese correo o ese nombre ya está registrado."
    finally:
        con.close()


def verificar_usuario(correo, clave):
    con = conectar()
    r = con.execute("SELECT * FROM usuarios WHERE correo=?", (correo.strip(),)).fetchone()
    con.close()
    if r and secrets.compare_digest(_hash(clave, r["sal"]), r["clave_hash"]):
        return {"nombre": r["nombre"], "correo": r["correo"], "rol": r["rol"]}
    return None


def guardar_mensaje(rol, contenido, herramientas=None):
    con = conectar()
    con.execute("INSERT INTO conversaciones (rol,contenido,herramientas,fecha) VALUES (?,?,?,?)",
                (rol, contenido, herramientas, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    con.commit()
    con.close()


def historial(limite=50):
    con = conectar()
    filas = [dict(r) for r in con.execute("SELECT * FROM conversaciones ORDER BY id DESC LIMIT ?", (limite,))]
    con.close()
    return list(reversed(filas))


if __name__ == "__main__":
    import sys
    if "--reset" in sys.argv:  # python db.py --reset  -> borra y recrea la base con los tickets de ejemplo
        for f in (DB_PATH, DB_PATH + "-journal"):
            if os.path.exists(f):
                os.remove(f)
    init_db()
    init_usuarios()
    print("Base de datos lista:", DB_PATH)
