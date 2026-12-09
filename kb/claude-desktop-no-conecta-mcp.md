# Claude Desktop no se conecta al servidor MCP de soporte

## Síntomas
- En Claude Desktop no aparecen las herramientas del servidor `soporte-mcp`.
- En Configuración, el servidor aparece con error o detenido.
- Claude no puede consultar tickets ni responder con datos de la mesa de ayuda.
- Tras guardar la configuración no ocurre ningún cambio.

## Causas frecuentes
- Error de sintaxis en el archivo `claude_desktop_config.json` (falta una coma o sobra una llave).
- Rutas escritas con una sola barra `\` en lugar de doble `\\`.
- Se usó el Python del sistema en lugar del Python del entorno virtual `venv`.
- Claude Desktop no se cerró por completo antes de reabrirlo.
- Las dependencias del proyecto no están instaladas.

## Pasos de solución
1. En Claude Desktop abrir Configuración > Aplicación de escritorio > Editar configuración.
2. Verificar que exista el bloque `mcpServers` al mismo nivel que las demás secciones y no dentro de `preferences`. Debe incluir:
   - `command`: ruta del `python.exe` dentro de `venv\Scripts`.
   - `args`: ruta del archivo `server.py` del proyecto, sin argumentos adicionales (sin `--http`).
3. Comprobar que las barras de las rutas sean dobles, por ejemplo `C:\\Users\\usuario\\soporte-mcp\\server.py`.
4. Confirmar que el JSON sea válido: revisar comas entre secciones y que todas las llaves estén cerradas.
5. Si faltan dependencias, abrir PowerShell en la carpeta del proyecto y ejecutar:
   `venv\Scripts\activate` y luego `pip install -r requirements.txt`.
6. Guardar el archivo y cerrar Claude Desktop por completo, incluso desde el icono de la bandeja del sistema (clic derecho > Salir).
7. Abrir Claude Desktop de nuevo. En Configuración > Aplicación de escritorio, el servidor debe aparecer **En ejecución**.
8. Probar con la pregunta: "¿Qué tickets de prioridad alta siguen abiertos?".
9. Si sigue fallando, abrir el registro del servidor con el botón **Ver registros** o en la carpeta `%APPDATA%\Claude\logs` y revisar el último error.

## Cuándo escalar
Si el registro muestra un error del propio `server.py`, escalar al responsable del backend con el texto exacto del error.