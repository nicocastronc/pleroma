# Datos de las pruebas con la placa real

El método y los límites de cada prueba están en [docs/evidencias.md](../docs/evidencias.md).

| Archivo | Contenido |
|---|---|
| [datos/2026-12-24-placa-mqtt-noche.csv](datos/2026-12-24-placa-mqtt-noche.csv) | Las 6.024 lecturas de la noche por MQTT, sin suavizar |
| [datos/2026-12-24-placa-modbus-fallas.csv](datos/2026-12-24-placa-modbus-fallas.csv) | Las seis fallas provocadas por Modbus TCP y cómo respondió Pleroma |
| [verificar.py](verificar.py) | Rehace la cuenta de la noche |

```bash
python3 evidencias/verificar.py
```

Las horas son de Argentina (UTC-3). Se cambiaron los nombres internos de los sensores y se quitaron las direcciones de red. No se modificó ningún valor.
