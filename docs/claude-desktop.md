# Conectar Claude Desktop al servidor MCP

Esta guía explica cómo conectar Claude Desktop al servidor MCP de la mesa de ayuda (`server.py`) usando el transporte **stdio**, y cómo comprobar que funciona.

## Requisitos
- Claude Desktop instalado y con la sesión iniciada.
- El proyecto `soporte-mcp` descargado, con su entorno virtual (`venv`) creado y las dependencias instaladas (`pip install -r requirements.txt`).
- Python 3.12.

## Configuración (claude_desktop_config.json)
1. En Claude Desktop abrir **Configuración > Aplicación de escritorio > Editar configuración**.
2. Se abre el archivo `claude_desktop_config.json`. Agregar el bloque `mcpServers` al mismo nivel que las demás secciones (no dentro de `preferences`), cuidando la coma anterior:

```json
"mcpServers": {
  "soporte-mcp": {
    "command": "C:\\Users\\TU_USUARIO\\soporte-mcp\\venv\\Scripts\\python.exe",
    "args": ["C:\\Users\\TU_USUARIO\\soporte-mcp\\server.py"]
  }
}
```

Notas:
- Reemplazar `TU_USUARIO` por el usuario de Windows y ajustar la ruta si el proyecto está en otra carpeta.
- Las barras van dobles (`\\`) porque es JSON.
- Se usa el `python.exe` del `venv` para que estén disponibles las dependencias.
- `server.py` sin argumentos arranca en modo **stdio**. El modo `--http` es para la web y n8n, no para Claude Desktop.

3. Guardar el archivo y **cerrar Claude Desktop por completo** (también desde el icono de la bandeja del sistema, clic derecho > Salir). Volver a abrirlo.

![Servidor soporte-mcp en ejecución](img/config.png)

## Verificación
En **Configuración > Aplicación de escritorio**, el servidor `soporte-mcp` debe aparecer con el estado **En ejecución**. En un chat nuevo, el icono de herramientas lista las tools del servidor: `buscar_incidentes_similares`, `buscar_solucion`, `clasificar_solicitud`, `registrar_ticket`, `consultar_ticket`, `actualizar_ticket`, `listar_tickets`, `leer_articulo` y `reporte_diario`.

![Herramientas disponibles](img/herramientas.png)

## Prueba: "¿qué tickets de prioridad alta siguen abiertos?"
Se escribió en un chat nuevo de Claude Desktop la pregunta:

> ¿qué tickets de prioridad alta siguen abiertos?

Claude solicitó permiso para usar la herramienta `listar_tickets`, filtró los tickets de prioridad alta que no están cerrados y mostró el resultado.

![Pregunta y respuesta](img/respuesta.png)

## Problemas comunes
| Problema | Causa | Solución |
|---|---|---|
| El servidor no aparece | JSON roto (falta una coma o sobra una llave) | Revisar la sintaxis del archivo |
| Error al iniciar el servidor | Rutas con una sola barra `\` | Usar doble barra `\\` |
| Falla por módulos no encontrados | Se usó el Python del sistema | Usar el `python.exe` de `venv\Scripts` |
| No hay cambios tras guardar | Claude Desktop sigue abierto en segundo plano | Cerrarlo desde la bandeja del sistema y reabrir |
| No se ven las tools | `mcpServers` quedó dentro de `preferences` | Moverlo al nivel principal del JSON |

Para ver el detalle de un error, usar el botón **Ver registros** del servidor o revisar la carpeta `%APPDATA%\Claude\logs`.

## Seguridad
- Las capturas y el JSON de esta guía no deben contener claves de API ni el contenido del `.env`.
- Nunca subir el `.env`, `tickets.db` ni la carpeta `venv` al repositorio.