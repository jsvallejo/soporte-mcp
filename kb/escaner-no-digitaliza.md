# El escáner no digitaliza

## Síntomas
- El escáner o la multifuncional no aparece en el equipo, o aparece como «sin conexión».
- Al pulsar «Escanear» la aplicación se queda esperando, da error o entrega una hoja en blanco.
- Escanear a carpeta o a correo dejó de funcionar, pero la impresora sí imprime.

## Solución
1. Revisar que el equipo esté encendido, sin atascos de papel y sin mensajes de error en su pantalla.
2. Si es USB, conectar el cable directo al computador (sin concentrador) y probar otro puerto.
3. Si es de red, imprimir la página de configuración y confirmar que la IP del equipo responde desde el computador.
4. Cerrar la aplicación de escaneo y reiniciar el servicio «Adquisición de imágenes de Windows (WIA)» desde services.msc.
5. Escanear con la aplicación «Escáner de Windows» para descartar fallas del programa del fabricante.
6. Reinstalar el controlador de escaneo del fabricante (no solo el de impresión) y reiniciar el equipo.
7. Si falla escanear a carpeta, comprobar que la carpeta compartida exista y que la cuenta del escáner tenga permiso de escritura; si falla a correo, revisar la configuración del servidor de correo en el panel del equipo.

## Cuándo escalar
Si ningún computador logra escanear o el equipo muestra un error de hardware, abrir ticket de categoría impresoras con prioridad media, indicando el modelo y el mensaje de error.
