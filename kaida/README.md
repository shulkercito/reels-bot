# Kaida

Vídeos de coches con Kaida, en 3D con acabado de consola de los 90. Va aparte del bot de siempre: otras cuentas, otro historial y otro motor.

- `guion.py`: tema, frases y escenas (con segunda revisión de los datos)
- `plan.py`: junta el guion con los tiempos de la voz
- `motor/`: el personaje, los coches, las piezas, los mundos y las cámaras
- `render.py`: graba el vídeo
- `main.py`: lo encadena todo. Solo publica con `KAIDA_PUBLISH=true`

Los coches son de sus autores (CC BY 4.0, ver `motor/creditos.json`), modificados. La cita se añade sola a cada descripción.
El cuerpo base es de MakeHuman (CC0), la letra es Pixelify Sans (OFL), y usa three.js y meshoptimizer (MIT).
