# IAMath: certificado portable de coste adaptativo, dos lecturas

Prototipo independiente de rc5. Completa el selector continuo experimental:
entrega una política junto a una prueba comprobable de que **ninguna política
más barata, con hasta dos lecturas, cumple la tolerancia**. No requiere
instalar bibliotecas externas; el comprobador no importa el planificador.

## Cómo se prueba el coste

El certificado de coste C contiene dos piezas:

1. Una regla que asigna a cada lectura continua alcanzable de la primera
   sonda una acción (parar o consultar una segunda sonda). El comprobador
   verifica que cubre todas las lecturas, que cumple el presupuesto y que
   ninguna pareja de estados que pueda dar las mismas lecturas difiere en
   la propiedad por encima de la tolerancia.
2. Una pareja anterior a cualquier medición que descarta parar sin medir.
   Para cada primera sonda de coste menor que C, se presenta **una lectura
   adversa común para todas las continuaciones que caben en un presupuesto
   estrictamente menor que C**. Por cada continuación, dos estados admisibles
   que comparten exactamente la primera y, si procede, la segunda lectura,
   pero difieren más que la tolerancia. Las dos parejas pueden ser distintas
   según la continuación; lo crucial es que la primera lectura sea la misma.
   Esto descarta cualquier política más barata, sin enumerarlas.

Cuando el certificado prueba imposibilidad, la segunda pieza cubre todo el
menú, sin techo de coste. Cuando prueba coste cero, basta comprobar la
anchura inicial. Los testigos negativos se comprueban por sustitución. La
viabilidad de la política se comprueba por una ruta geométrica distinta del
generador: enumera vértices racionales por cada par de segmentos y celda
de la política. No reconstruye la política ni usa el buscador de óptimos.
Esto no es una promesa de verificación más rápida que la generación.

## Contrato y alcance

Unión finita de segmentos parametrizados en [0,1]; observaciones y objetivo
afines por segmento. Los errores aditivos de sondas distintas pueden variar
libremente dentro de bandas cerradas. No se repiten sondas y se admiten hasta
dos lecturas. El coste es aditivo. La tolerancia es anchura total, y alcanzarla
con igualdad cuenta como éxito. Puntos y tramos abiertos se verifican por
separado; un tramo abierto solo se comprueba si el correspondiente par
admite alguna lectura estrictamente interior. No modela errores compartidos,
fases circulares, costes de montaje, ni políticas más profundas. El verificador
es un prototipo local, no una API preparada para cargas hostiles.

## Reproducir
```sh
sha256sum -c SHA256SUMS
python verificar.py modelo.json certificado.json
python prueba.py
```

El caso archivado tiene dos sondas de coste 1 y dos de coste 2. El coste
adaptativo óptimo es 3. El certificado elimina cuatro posibles primeras
sondas por debajo de ese presupuesto y rechaza seis continuaciones
específicas. El banco sintético incluye certificados de coste cero, de
coste óptimo positivo y de imposibilidad, y mutaciones de política y
testigos, entre ellas sustituir la segunda sonda por una incorrecta de
idéntico coste. No hay revisión externa ni validación experimental.
