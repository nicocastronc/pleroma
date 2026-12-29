# Arquitectura

[Volver al inicio](../README.md) · [Evidencias](evidencias.md)

Pleroma es un solo programa en Go, con PostgreSQL y TimescaleDB como base, Mosquitto como broker MQTT, un almacenamiento compatible con S3 para archivos y una interfaz web en React. Se instala con Docker en una PC de la planta.

El diseño parte de cinco condiciones:

- **No tocar el proceso.** Pleroma solo lee.
- **Funcionar sin Internet.** Instalado en la planta, las lecturas y las alertas en pantalla siguen. Telegram y el correo sí necesitan conexión.
- **Aceptar equipos distintos** sin cambiar el resto del sistema.
- **No inventar datos.** Si un equipo no responde, falta la lectura y se informa la falla.
- **Conservar el contexto.** Cada alerta guarda qué la disparó, quién la atendió y con qué motivo.

## El recorrido de una lectura

```mermaid
flowchart TB
    subgraph equipos [Equipos]
        A[Nodo de adquisición<br/>guarda lecturas si se corta la red]
        M[Equipos Modbus<br/>controladores, medidores, módulos 4-20 mA]
        O[PLC con OPC UA e<br/>instrumentos de texto]
    end
    A -->|MQTT con TLS| B[Broker Mosquitto]
    M --> C[Conectores de solo lectura]
    O --> C
    B --> D[(Cola de entrada en disco)]
    C --> D
    D --> V[Validación<br/>equipo registrado, unidad, límites físicos, repetidas]
    V --> R[Reglas y alertas]
    R --> T{{Una sola transacción:<br/>lecturas, sello, alertas, avisos}}
    T --> P[(PostgreSQL / TimescaleDB)]
    P --> W[Web, históricos, corridas y reportes]
    P --> N[Telegram y correo]
```

1. **Llegada.** Un nodo publica por MQTT cifrado, con usuario y clave propios, y solo puede publicar sus datos. Los demás equipos se consultan con un conector por protocolo. Agregar un protocolo no cambia el motor de reglas.
2. **Cola en disco.** El mensaje MQTT se confirma recién cuando está guardado. Si la base se detiene, el broker retiene los mensajes en lugar de perderlos.
3. **Validación.** Se comprueba que el equipo esté registrado, que la unidad coincida y que el valor sea físicamente posible. Lo que no se puede interpretar se guarda aparte, con el motivo.
4. **Guardado.** Se juntan las lecturas de hasta un segundo, o 500, y se escriben juntas con su sello, sus alertas y sus avisos. O se guarda todo o no se guarda nada.

La entrega es "al menos una vez". Una lectura repetida se reconoce por equipo, número y hora, y no genera otro registro ni otra alerta.

### Cuando entra más de lo que se puede guardar

La cola crece y se vacía cuando baja la carga. Esa cantidad pendiente se puede ver, y distingue dos situaciones que suelen confundirse: un mensaje que nunca llegó y uno que llegó y espera su turno. En la prueba por encima del límite, con 6.250 lecturas por segundo durante 15 segundos, el atraso se recuperó en 6,7 segundos sin pérdidas.

## Qué pasa en un corte

| Qué se corta | Equipos por MQTT con memoria propia | Modbus, OPC UA y texto |
|---|---|---|
| La red | El nodo guarda hasta 1.000 lecturas y las reenvía | Lo que no se leyó no se recupera |
| El servidor de Pleroma | Igual, y retoma solo al volver | Igual |
| La alimentación del equipo | Pierde lo que tenía pendiente | No hay lecturas |

Los gráficos muestran la diferencia. Si los datos se recuperaron, la curva se dibuja completa y una barra gris abajo marca el rato sin conexión. Si se perdieron, queda el hueco. La línea roja es la alerta.

| Datos recuperados | Datos perdidos |
|---|---|
| ![Curva completa con una marca de corte](images/corte-recuperado.png) | ![Curva con huecos](images/corte-perdido.png) |

*Interfaz real con datos simulados.*

## Alertas

Una regla compara una señal con un límite alto o bajo, o avisa cuando dejan de llegar datos. Puede pedir que el desvío dure un tiempo y usar otro valor para darlo por recuperado, así no avisa por cada oscilación. Se puede silenciar durante un mantenimiento, con motivo.

```mermaid
stateDiagram-v2
    direction LR
    state "Detectada" as D
    state "Notificada" as N
    state "Reconocida" as R
    state "En investigación" as I
    state "Acción correctiva" as A
    state "Resuelta" as S
    state "Cerrada" as C
    [*] --> D
    D --> N: nadie la tomó a tiempo
    D --> R
    N --> R
    R --> I
    R --> S
    I --> A
    I --> S
    A --> S
    S --> C
    C --> [*]
```

Que el valor vuelva a la normalidad no cierra la alerta: se avisa la recuperación, y una persona la resuelve. Cada paso guarda quién, cuándo y por qué.

## Cómo se protege el historial

Cada lote de lecturas lleva un sello SHA-256 en la auditoría, y cada registro de la auditoría incluye el sello del anterior. Cambiar, borrar o agregar una lectura en un lote deja de coincidir. La base además rechaza modificar o borrar esos registros. La verificación corre sola cada 5 minutos sobre lo nuevo y recorre la historia por tramos.

El sello tiene límites:

- Quien administre la base con permisos totales podría rehacer la cadena entera. Para cubrir ese caso hacen falta copias o firmas guardadas fuera del servidor.
- Una fila agregada a mano, sin asociarla a ningún lote, hoy no se marca.
- Un cambio en datos viejos se detecta cuando el recorrido llega a esa parte, no al instante.

Estos mecanismos siguen la orientación de ALCOA, pero **no son una certificación regulatoria**.

## Decisiones y lo que cuestan

| Decisión | Qué se gana | Qué cuesta |
|---|---|---|
| Un solo programa, en lugar de microservicios | Se instala y se diagnostica fácil en una PC chica | Corre una sola copia: no hay alta disponibilidad |
| Confirmar cada mensaje MQTT cuando ya está en disco | Un reinicio no pierde lo recibido | Más escritura en disco |
| Guardar por lotes y sellar el lote | 63 veces menos disco con 50 equipos que la versión anterior | Con tráfico, un dato puede tardar hasta 1 segundo en verse |
| Conservar todas las lecturas por defecto | No se pierde detalle histórico | Los backups completos crecen cada año |
| Guardar la alerta y su aviso en la misma transacción | Un reinicio no deja una alerta sin avisar | El envío sale unos segundos después |
| Solo lectura en los equipos | No puede alterar un proceso | No sirve para comandar |

## Límites conocidos

- Una señal que falla deja de llegar. Las críticas necesitan una regla de "sin datos" para que alguien reciba el aviso.
- Una lectura marcada como dudosa cuenta igual en alarmas y promedios. Las marcadas como malas no, salvo en promedios de períodos viejos si la instalación eligió borrar su detalle.
- Un cambio más corto que el intervalo de consulta no se ve.
- Pleroma no comprueba la identidad del servidor OPC UA, así que esa conexión tiene que quedar en la red de la planta o en una VPN.
