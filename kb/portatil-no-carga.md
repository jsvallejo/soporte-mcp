# El portátil no carga la batería

## Síntomas
- Al conectar el cargador el icono de batería no muestra el rayo o dice «enchufado, no se está cargando».
- El porcentaje de batería no sube o baja aunque el cargador esté conectado.
- El portátil solo funciona conectado y se apaga al desenchufarlo.

## Solución
1. Revisar que el tomacorriente funcione y que el cargador esté bien conectado en ambos extremos; si tiene luz indicadora, confirmar que encienda.
2. Probar con otro cargador original del mismo modelo y potencia.
3. Revisar el conector del portátil: limpiar polvo o pelusa con aire comprimido, sin introducir objetos metálicos.
4. Apagar el equipo, desconectar el cargador, mantener pulsado el botón de encendido 30 segundos y volver a conectar.
5. En Windows, desinstalar «Batería con método de control compatible con ACPI de Microsoft» en el Administrador de dispositivos y reiniciar para que se reinstale.
6. Revisar el modo de cuidado o límite de carga en la aplicación del fabricante; si está activo, la carga se detiene en 60 % u 80 % a propósito.
7. Ejecutar el diagnóstico de batería del fabricante o el comando `powercfg /batteryreport` y revisar la capacidad actual frente a la de diseño.

## Cuándo escalar
Si la batería está hinchada, se calienta en exceso o huele a quemado, dejar de usarla de inmediato y abrir ticket de categoría hardware con prioridad alta. Si la capacidad es menor al 50 % de la de diseño, solicitar el cambio de batería.
