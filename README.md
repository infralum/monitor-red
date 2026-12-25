# Monitor de red

Script en Python que revisa si los equipos de una red responden, por ping o por puerto TCP. Guarda cada revisión en SQLite y avisa en la consola cuando un equipo se cae o vuelve.

No necesita instalar librerías.

## Uso

Edita `equipos.json` con tus equipos. Si pones `puerto`, prueba la conexión TCP. Si no, hace ping.

```
python monitor.py revisar
python monitor.py vigilar --cada 30
python monitor.py reporte
```

`reporte` muestra cuántas veces se revisó cada equipo, el porcentaje de tiempo activo y el tiempo promedio de respuesta.

## Pruebas

```
python -m unittest
```

## Limitaciones

El tiempo del ping incluye lo que demora en abrirse el comando, así que sirve como referencia y no como medida exacta.
