# n8n no recibe los avisos de tickets de prioridad alta

## Síntomas
- Se registra un ticket de prioridad alta y el técnico responsable no recibe ningún aviso.
- En n8n, en la sección Ejecuciones, no aparece ninguna ejecución nueva.
- El ticket sí se crea correctamente en el tablero, pero la automatización no se dispara.
- Al probar el webhook aparece el error 404.

## Causas frecuentes
- n8n no está en ejecución (la ventana de PowerShell donde corre fue cerrada).
- El flujo "Aviso al técnico" está inactivo.
- La variable `N8N_WEBHOOK_URL` del archivo `.env` está comentada con `#` o tiene una ruta incorrecta.
- El proyecto no se reinició después de editar el `.env`.
- Se usó la URL de prueba (`/webhook-test/`) en lugar de la de producción (`/webhook/`).

## Pasos de solución
1. Verificar que n8n esté corriendo: abrir `http://localhost:5678` en el navegador. Si no carga, abrir una ventana de PowerShell nueva y ejecutar `n8n start`. Dejar esa ventana abierta.
2. Abrir el flujo "Aviso al técnico" y comprobar que el interruptor **Activo** esté encendido.
3. Revisar en el nodo Webhook que el método sea `POST` y la ruta sea exactamente `ticket-alta`.
4. Abrir el archivo `.env` del proyecto y confirmar que la línea siguiente exista, sin `#` al inicio:
   `N8N_WEBHOOK_URL=http://localhost:5678/webhook/ticket-alta`
5. Cerrar el proyecto con `Ctrl+C` y volver a iniciarlo con `.\iniciar.bat`.
6. Probar creando un ticket de prioridad alta desde el chat, por ejemplo: "Nadie en el aula 3 tiene internet".
7. Revisar en n8n, menú Ejecuciones, que aparezca una ejecución nueva con estado correcto.
8. Si el ticket no queda con prioridad alta, el aviso no se envía. Revisar la prioridad asignada en el tablero.

## Cuándo escalar
Si después de estos pasos no llegan avisos, escalar al técnico responsable de la automatización con la captura de la pantalla de Ejecuciones y la hora del ticket.