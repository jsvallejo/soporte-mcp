# Manual: Problemas de red y Wi-Fi

## Sin internet en un equipo
1. Verificar que el cable de red esté conectado y que la luz del puerto parpadee.
2. Ejecutar `ipconfig /release` y luego `ipconfig /renew` en CMD.
3. Reiniciar el adaptador de red desde Panel de control > Conexiones de red.
4. Probar con otro cable o puerto del switch.
5. Si solo falla un equipo, revisar la configuración IP (debe ser DHCP).

## Sin internet en toda un aula u oficina
1. Revisar que el access point o switch tenga energía y luces activas.
2. Verificar que el cable que sube al switch principal esté conectado.
3. Reiniciar el access point (esperar 2 minutos).
4. Escalar a infraestructura si persiste.

## Wi-Fi intermitente
- Cambiar el canal del access point (usar 1, 6 u 11 en 2.4 GHz).
- Actualizar el firmware del access point.
- Revisar interferencias y cantidad de dispositivos conectados.

## VPN no conecta (error 809)
- Abrir los puertos UDP 500 y 4500 en el router.
- Verificar que el cliente VPN esté actualizado.
