# Flujos de n8n

Cuatro flujos listos para importar (**Workflows → Import from file**). Todos usan solo lo que expone el servidor: el aviso lo envía la app al webhook y el reporte se pide a `GET /api/reporte-diario`.

| Archivo | Qué hace |
|---|---|
| `aviso-tecnico.json` | Flujo base (Newman): webhook `POST /webhook/ticket-alta`; recibe el ticket de prioridad alta y lo deja en la ejecución de n8n. |
| `reporte-diario.json` | Flujo base (Newman): cada día a las 8:00 pide el reporte con `X-API-Key` y lo deja en la ejecución. |
| `alerta-ticket-alta-telegram.json` | Versión con **aviso real por Telegram** al técnico: webhook `POST /webhook/soporte-alerta`. |
| `reporte-diario-telegram.json` | Versión con **reporte real por Telegram**: cada día hábil a las 8:00, total de abiertos y lista de prioridad alta/crítica. |

## Configuración
1. **Alerta:** activa el flujo y copia la URL de producción del webhook (ej. `http://localhost:5678/webhook/soporte-alerta`). Ponla en `.env` como `N8N_WEBHOOK_URL=...` y reinicia la app.
2. **Reporte:** en `.env` define `N8N_API_KEY=una-clave-larga` y pega la misma clave en el nodo que pide el reporte (cabecera `X-API-Key`). Si n8n corre en Docker, usa `http://host.docker.internal:8000/api/reporte-diario` en lugar de `127.0.0.1`.
3. **Telegram:** crea un bot con @BotFather, guarda el token en una credencial *Telegram API* de n8n y escribe tu `chatId` en el nodo *Enviar a Telegram* (se obtiene escribiéndole al bot y abriendo `https://api.telegram.org/bot<TOKEN>/getUpdates`). El texto quita `_ * ` [ ]` para que Telegram no lo interprete como formato.

## Cuerpo que envía la app al webhook
```json
{"evento": "ticket_prioridad_alta", "numero": "T-047", "para": "Téc. Andrés Ríos", "mensaje": "Ticket T-047 de prioridad ALTA: ..."}
```

## Si no llegan avisos
Ver `kb/n8n-no-recibe-avisos.md`.
