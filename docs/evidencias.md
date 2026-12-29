# Evidencias

[Volver al inicio](../README.md) · [Arquitectura](arquitectura.md)

Cada prueba dice con qué se hizo:

- **Equipos simulados:** los equipos eran programas que los imitan. Pleroma, la base de datos y el broker eran los reales.
- **Placa real:** una placa ESP32 física con un sensor de temperatura y humedad.
- **PC real:** una notebook usada, con Ubuntu Server.

| Prueba | Con qué | Fecha, 2026 |
|---|---|---|
| [Carga](#carga) | Equipos simulados | 21 y 22 de diciembre |
| [Cortes](#cortes) | Equipos simulados | 21 y 22 de diciembre |
| [Disco](#disco) | Equipos simulados | 21 y 22 de diciembre |
| [Integridad](#integridad) | Equipos simulados | 21 de diciembre |
| [Protocolos](#protocolos) | Equipos simulados y placa real | 21 a 24 de diciembre |
| [Una noche por Wi-Fi](#una-noche-por-wi-fi) | Placa real | 24 de diciembre |
| [Fallas de Modbus](#fallas-de-modbus) | Placa real | 24 de diciembre |
| [Instalación en una PC](#instalación-en-una-pc) | PC y placa reales | 25 al 29 de diciembre |
| [Dos días de medición](#dos-días-de-medición) | PC y placa reales | 27 al 29 de diciembre |

## Carga

*Equipos simulados.* El límite medido está cerca de 4.000 lecturas por segundo. Una instalación de 50 equipos con un sensor cada 5 segundos genera 10.

| Prueba | Lecturas por segundo | Duración | Perdidas | Demora p95 |
|---|---|---|---|---|
| 50 equipos, 1 sensor cada 5 s | 10 | 290 s | 0 de 2.900 | 0,93 s |
| 50 equipos, 3 sensores cada 1 s | 150 | 10 min | 0 de 90.000 | 0,99 s |
| Escalón más alto sin atraso | 4.000 | 15 s | 0 | 1,02 s |
| Por encima del límite | 6.250 | 15 s | 0 | Se atrasó y se puso al día en 6,7 s |

La demora va desde que el equipo mide hasta que el dato se puede consultar. El p95 es el valor que no superó el 95 % de las lecturas. En la prueba de 10 minutos, Pleroma usó 62 MB de memoria y cerca del 5 % de un núcleo, sin contar la base.

**Cómo se hizo:** máquina virtual con 4 núcleos, 15 GB de memoria y SSD virtual. El generador de carga corría en esa misma máquina.

**Límites:** el máximo se sostuvo 15 segundos, y la prueba más larga duró 10 minutos. No se probaron 50 equipos físicos ni muchos usuarios a la vez.

En octubre, una versión anterior empezaba a atrasarse entre 125 y 175 mensajes por segundo, según la corrida. [Esa medición](../benchmarks/capacity/README.md) se conserva como antecedente. Se hizo en otra máquina y con otro método, así que las dos cifras no se comparan directamente.

## Cortes

*Equipos simulados.* No se perdió ni se repitió ninguna lectura enviada por MQTT.

- **Servidor y base detenidos de golpe,** con 50 equipos enviando 150 lecturas por segundo: 6.750 enviadas y 6.750 guardadas. La más demorada tardó 7,7 segundos.
- **Protocolos mezclados:** 50 equipos por Modbus y 50 por MQTT durante un minuto, con el servidor detenido 5 segundos. Se guardaron las 9.000 lecturas enviadas por MQTT, y las 1.800 recibidas por Modbus tenían el valor correcto.

**Límites:** cada prueba se corrió una sola vez. Se detuvieron los programas, no se cortó la energía. Por Modbus, lo que no se lee durante un corte no se recupera.

## Disco

*Equipos simulados.* Se conservan todas las lecturas. Con una lectura cada 5 segundos por equipo:

| Equipos | GB por año |
|---|---|
| 1 | 1,6 |
| 10 | 7,1 |
| 20 | 9,8 |
| 50 | 13,1 |
| 50 con 3 sensores | 26,5 |

**Límites:** es una proyección. Se midió el consumo de dos días de historia y se multiplicó por 365. Aparte van entre 3 y 5 GB fijos y los backups. No se probó una base con años de datos.

## Integridad

*Equipos simulados.* Se modificó una lectura directamente en la base. La verificación falló y señaló el lote. Qué cubre el sello y qué no está en [Arquitectura](arquitectura.md#cómo-se-protege-el-historial).

## Protocolos

| Conexión | Contra qué se probó | Qué falta |
|---|---|---|
| MQTT cifrado | Placa real, por Wi-Fi | Varias placas y otros sensores |
| Modbus TCP | pymodbus, libmodbus, un gateway simulado con fallas y la placa real | Un equipo industrial y una corrida larga |
| Modbus RTU | pymodbus y libmodbus, por red y serie virtual | Cableado RS-485 y conversor |
| Modbus ASCII | pymodbus | Un equipo físico |
| Instrumento de texto | Una balanza MT-SICS simulada | Una balanza física y otras marcas |
| OPC UA | asyncua y OPC PLC de Microsoft, con y sin cifrado | Un PLC de planta |
| 4-20 mA por módulo Modbus | Conversión y cable cortado, con valores simulados | Un módulo y un transmisor |

En una prueba con 52 equipos simulados se guardaron 2.340 lecturas, ninguna equivocada. Duró cerca de un minuto.

## Una noche por Wi-Fi

*Placa real.* La placa midió temperatura y humedad cada 10 segundos durante 8 h 22 min y las envió cifradas, con un celular como punto de acceso.

| Medida | Resultado |
|---|---|
| Lecturas guardadas | 6.024 de 6.024, ninguna repetida |
| Intervalo entre mediciones | 10,00 s de mediana, entre 9,997 y 10,17 s |
| Demora hasta Pleroma | 0,03 s de mediana, 1,88 s la máxima |

El día anterior se cortó la red a propósito. La placa estuvo 142 segundos sin poder entregar y guardó 28 lecturas. Al volver la red llegaron todas en 0,6 segundos.

**Para rehacer la cuenta:** [las 6.024 lecturas](../evidencias/datos/2026-12-24-placa-mqtt-noche.csv) y `python3 evidencias/verificar.py`, que cuenta las guardadas, las esperadas, las repetidas y los intervalos.

**Límites:** fue una placa, una noche y una red sin cortes. La demora es aproximada, porque compara dos relojes. Se corrigió la diferencia entre ellos, así que no sale de restar las dos columnas de hora del archivo. El sensor es un DHT11, de bajo costo: la prueba mide la transmisión, no la exactitud.

## Fallas de Modbus

*Placa real.* La misma placa, leída por Modbus TCP cada 10 segundos, imitó seis fallas durante 45 segundos cada una. No se guardó ningún valor falso.

| Falla | Qué hizo Pleroma | Volvió a leer en |
|---|---|---|
| Responde muy lento | Marcó la conexión con fallas y no guardó nada | 9,7 s |
| Corta la conexión | Igual | 8,5 s |
| Contesta otra consulta | Igual | 1,4 s |
| El gateway no encuentra el equipo | Igual | 8,0 s |
| Equipo ocupado | Igual | 8,5 s |
| Sensor roto | Descartó 8 lecturas imposibles y la conexión siguió normal | 2,9 s |

[Datos de la prueba](../evidencias/datos/2026-12-24-placa-modbus-fallas.csv), sin las direcciones de red.

**Límites:** los tiempos dependen de en qué momento del ciclo de 10 segundos terminó la falla. También se desenchufaron la placa y el sensor, sin guardar valores falsos. Al cerrar la prueba, el sensor reconectado todavía no había vuelto a leer, y la causa no está confirmada.

## Instalación en una PC

*PC y placa reales.* Pleroma corre en una notebook usada con 4 núcleos y 8 GB de memoria.

| Prueba | Resultado | Hasta dónde llega |
|---|---|---|
| Instalación | El instalador terminó bien | Una PC |
| Memoria | Unos 225 MB entre los cuatro servicios | Un solo momento, con una placa |
| Acceso remoto por VPN | Se ve en vivo desde un celular con datos móviles | Comprobado a la vista |
| Reinicio | Volvieron solos la red, los servicios y el acceso remoto | No se midió si faltaron lecturas |
| Backup y restauración | Se recuperaron 2.183 lecturas y 2.191 registros de auditoría | En otra base de la misma PC |

La prueba también encontró dos fallas. Un día la PC arrancó con el Wi-Fi bloqueado: se agregó un servicio que lo destraba, y falta provocarlo a propósito. Otro día el backup automático no se hizo, porque el pendrive no respondió al arrancar. Pleroma dejó el error registrado, y la corrección está en preparación.

La recuperación completa en otra máquina y los cortes de energía se ensayaron en máquinas virtuales, no en PC físicas.

## Dos días de medición

*PC y placa reales.* En 48 h 31 min se guardaron **33.388 de 34.934 lecturas esperadas, el 95,6 %**. No fueron 48 horas seguidas de servicio: el servidor estuvo apagado unas 3 h 28 min.

| Del 27 de diciembre a las 10:50 al 29 a las 11:21 | Lecturas |
|---|---|
| Esperadas | 34.934 |
| Guardadas | 33.388 |
| Faltan por el apagado del servidor | 1.542 |
| Faltan por mudar la placa de lugar | 4 |
| Faltan en el resto del tiempo | 0 |

El apagado mostró el límite de la placa, que guarda hasta 1.000 lecturas, unos 80 minutos:

- **1.066 se descartaron** porque la memoria se llenó.
- **476 se perdieron** porque la placa se reinició durante el apagado. La causa no está confirmada.
- **Las que quedaban en memoria** se entregaron solas al volver el servidor.

**La ubicación también importó.** Con señal de -66 dBm, 520 de 1.429 lecturas llegaron con más de 5 segundos de demora en dos horas, aunque no faltó ninguna. Al mover la placa, con -52 dBm, no se demoró ninguna de las 240 de los 20 minutos siguientes.

**Límites:** el apagado fue ordenado y su causa no está confirmada, así que no cuenta como prueba de un corte de energía. Los valores de señal son de un solo lugar.

## Qué falta probar

Pleroma todavía no se probó en una planta en funcionamiento. Por eso se empieza con un piloto en pocos equipos, se valida en el lugar y recién después se amplía.

- Equipos industriales reales: PLC, cableado RS-485, módulos de 4-20 mA y balanzas.
- Un corte de energía real con Pleroma funcionando, y el disco lleno.
- Recuperar un backup en otra PC física.
- 7 días seguidos en la PC que se vaya a instalar.
- Varias placas a la vez y una corrida larga por Modbus.
- Muchos usuarios al mismo tiempo.

Antes de una instalación de 50 equipos recomendamos probar en el banco los mismos modelos que se van a instalar, dejar Pleroma 7 días en la máquina elegida con un corte de energía en el medio, y restaurar un backup.
