# Pleroma

**Monitoreo, alertas y trazabilidad para equipos industriales que hoy no se hablan entre sí.**

Pleroma reúne las lecturas de equipos distintos, avisa cuando algo sale de rango y guarda un historial que permite detectar si alguien lo modificó. Lo desarrolla [Treetech](https://www.treetech.ar/pleroma) en Bahía Blanca, Argentina.

Este repositorio documenta cómo está hecho y qué se midió. El código fuente es propietario y no está acá.

| Qué se midió | Resultado | Con qué |
|---|---|---|
| Capacidad máxima sin atraso | cerca de 4.000 lecturas por segundo, durante 15 s | Equipos simulados |
| 50 equipos con 3 sensores, 10 minutos | 90.000 de 90.000 lecturas guardadas | Equipos simulados |
| Servidor y base detenidos de golpe | 6.750 de 6.750 lecturas, ninguna repetida | Equipos simulados |
| Una noche por Wi-Fi, 8 h 22 min | 6.024 de 6.024 lecturas ([datos](evidencias/datos/2026-12-24-placa-mqtt-noche.csv)) | Placa real |
| Seis fallas provocadas por Modbus TCP | 0 valores falsos guardados | Placa real |
| Dos días, con el servidor apagado 3 h 28 min | 33.388 de 34.934 lecturas, el 95,6 % | Placa y PC reales |

En las pruebas con equipos simulados, los equipos eran programas que los imitan. Pleroma, la base de datos y el broker eran los reales. Cada resultado, con su método y sus límites, está en **[Evidencias](docs/evidencias.md)**.

## El problema

En una planta conviven una cámara con su controlador, una balanza, un PLC y sensores sueltos. Cada uno muestra su dato en su propia pantalla. Si algo falla de noche nadie se entera, y después cuesta reconstruir qué pasó, quién actuó y por qué.

Pleroma agrega la capa que falta entre esos equipos y las personas. No reemplaza los equipos ni el control que ya existen.

![Plano operativo con el valor actual de cada equipo](docs/images/plano.png)

*Plano operativo. Interfaz real con datos de ejemplo.*

## Qué hace hoy

- **Conecta equipos distintos:** MQTT, Modbus TCP, RTU y ASCII, OPC UA e instrumentos que mandan texto por serie o por red. Las señales de 4-20 mA entran por un módulo Modbus. Todo llega al mismo formato.
- **Muestra el estado en un plano**, con la hora de cada valor, para no confundir una lectura vieja con una actual.
- **Avisa** en pantalla, por Telegram y por correo. Una regla puede exigir que el desvío dure un tiempo, y también puede avisar cuando un sensor deja de mandar datos.
- **Registra la atención de cada alerta:** quién la tomó, qué hizo y con qué motivo.
- **Reúne el contexto de una corrida:** curvas, alertas, notas del operador y resultado de un lote.
- **Genera reportes en PDF** por equipo, por corrida y para la gerencia.
- **Sella el historial**, para detectar cambios hechos directamente en la base.

![Una corrida con sus curvas, alertas y notas](docs/images/corrida.png)

*Detalle de una corrida. Interfaz real con datos simulados.*

## Cómo está hecho

```mermaid
flowchart LR
    A[Nodo con MQTT] -->|TLS, clave por equipo| B[Broker MQTT]
    M[Modbus, OPC UA,<br/>instrumentos de texto] -->|solo lectura| C[Conectores]
    B --> D[(Cola de entrada<br/>en disco)]
    C --> D
    D --> E[Núcleo en Go:<br/>validación, reglas, sello]
    E --> F[(PostgreSQL<br/>TimescaleDB)]
    F --> G[Web y reportes]
    F --> H[Telegram y correo]
```

Tres decisiones explican casi todo el diseño:

1. **Primero a disco, después se procesa.** Un mensaje MQTT se confirma recién cuando quedó guardado en la cola. Un reinicio no pierde lo que ya se recibió.
2. **Todo o nada.** Las lecturas, su sello de auditoría, las alertas y los avisos pendientes se escriben en la misma transacción.
3. **Solo lectura.** Pleroma no manda órdenes a los equipos.

El recorrido completo, el ciclo de las alertas, el sello del historial y lo que cuesta cada decisión están en **[Arquitectura](docs/arquitectura.md)**.

## Qué no es

- No controla procesos ni sirve para enclavamientos de seguridad.
- No es una certificación regulatoria. El sello permite detectar cambios, y su alcance tiene límites, explicados en [Arquitectura](docs/arquitectura.md#cómo-se-protege-el-historial).
- No tiene alta disponibilidad: corre una sola copia del servidor.
- No lee directamente Profinet, Profibus, EtherNet/IP, S7, HART, CAN ni BACnet. Hace falta un gateway que los pase a Modbus u OPC UA.

## Qué hay en este repositorio

| Archivo | Contenido |
|---|---|
| [docs/arquitectura.md](docs/arquitectura.md) | Recorrido de una lectura, alertas, integridad, decisiones y su costo |
| [docs/evidencias.md](docs/evidencias.md) | Cada prueba con su resultado, su método, sus límites y lo que falta |
| [evidencias/](evidencias/) | Datos crudos de la placa real y un programa para rehacer la cuenta |
| [benchmarks/capacity/](benchmarks/capacity/) | Primera medición de capacidad, de octubre de 2026, y su herramienta |

También hay un caso de estudio en PDF, en español y en inglés, en [treetech.ar/pleroma](https://www.treetech.ar/pleroma).

## Próximos pasos

La forma de empezar es un piloto en pocos equipos, validado en el lugar antes de ampliar. Lo que falta probar está en [Evidencias](docs/evidencias.md#qué-falta-probar).

¿Tenés equipos que hoy no se hablan entre sí? Escribinos desde [treetech.ar/pleroma](https://www.treetech.ar/pleroma).

---

**Nicolás Castro** · [Treetech](https://www.treetech.ar) · [LinkedIn](https://www.linkedin.com/in/nicol%C3%A1s-castro-212b0820a/)

Actualizado el 29 de diciembre de 2026.
