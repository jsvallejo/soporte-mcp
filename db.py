"""Base de datos SQLite de tickets de soporte (capa de datos)."""
import sqlite3, os
from datetime import datetime, timedelta

DB_PATH = os.environ.get("TICKETS_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "tickets.db")

CATEGORIAS = ["hardware", "red", "software", "cuentas", "impresoras", "otro"]
PRIORIDADES = ["baja", "media", "alta", "critica"]
ESTADOS = ["abierto", "en_proceso", "resuelto", "cerrado"]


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
        creado TEXT NOT NULL,
        actualizado TEXT NOT NULL)""")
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


def _seed(con):
    ahora = datetime.now()
    for i, (t, d, c, p, e, s, sol) in enumerate(SEED):
        f = (ahora - timedelta(days=len(SEED) - i, hours=i)).strftime("%Y-%m-%d %H:%M")
        con.execute(
            "INSERT INTO tickets (titulo,descripcion,categoria,prioridad,estado,solicitante,solucion,creado,actualizado) VALUES (?,?,?,?,?,?,?,?,?)",
            (t, d, c, p, e, s, sol, f, f))
