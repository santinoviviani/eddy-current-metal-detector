# Detección de metales no magnéticos con corrientes de Foucault

[English version](README.md)

Un detector de metales común encuentra el hierro con facilidad porque el hierro es magnético. El cobre, el aluminio, el oro o la plata no lo son, así que hace falta otro truco: un campo magnético alterno induce en ellos corrientes de Foucault, y esas corrientes empujan el campo fuera del metal. Si el campo es el de una bobina, su inductancia baja, y si esa bobina forma parte de un oscilador, su frecuencia sube.

En este proyecto de laboratorio armamos un detector basado en ese principio: un oscilador Colpitts cuya bobina es el sensor, seguido de un mezclador y un filtro pasabajos. Lo probamos con cilindros de aluminio, cobre y bronce, una lapicera de oro y una cadenita de plata de las que se usan en el cuello, y también armamos una versión en la que un LED se prende cuando entra un metal en la bobina.

El experimento fue parte de *Laboratorio 4* (Licenciatura en Ciencias Físicas, Universidad de Buenos Aires) en julio de 2025, y lo hice junto con Francisco Maresca y Lucas Virzi; trabajamos los tres en todas las etapas. En 2026 lo retomé: medí la frecuencia y la amplitud para cada muestra a partir de las figuras del informe y escribí un modelo de las corrientes de Foucault en las muestras. En resumen, el modelo explica las dos observaciones principales del informe, que la masa del aluminio no influía y que no se podían distinguir los metales, y muestra qué haría falta para distinguirlos ([ver más abajo](#revisión-del-proyecto-en-2026)).

![Cambio de frecuencia y de amplitud del oscilador para cada muestra](figures/change_by_sample.png)

## El circuito

![Oscilador Colpitts](figures/circuit_oscillator.png)

El oscilador es un Colpitts: la red formada por $C_1 = 220\ \mathrm{nF}$, $L$ y $C_2 = 47\ \mathrm{nF}$ gira la fase de la señal 180°, y un amplificador inversor armado con un TL081 agrega los otros 180° y compensa las pérdidas. Dos diodos en antiparalelo en la realimentación limitan la ganancia cuando la señal crece. La bobina $L$ es el sensor: las muestras se meten adentro. Todo el circuito se alimenta con ±15 V.

![Mezclador y filtro pasabajos](figures/circuit_mixer_filter.png)

La señal del oscilador se suma, a través de resistencias, con una senoidal de 1 MHz y 1 Vpp de un generador de funciones. Un diodo 1N4148 recorta la parte negativa y un filtro pasabajos RC de segundo orden se queda con la parte lenta de la señal, que puede ir a un parlante o a un osciloscopio. Reemplazando ese diodo por un LED se obtiene un detector que se prende cuando entra un metal en la bobina.

Medimos con un osciloscopio la tensión sobre la bobina: primero vacía, después con dos piezas de aluminio de 8 cm de largo (una hueca, de 5,83 g, y otra rellena, de 62,9 g) que cubren por completo la bobina de 4 cm, y después con las demás muestras.

## Qué encontramos

![Tensión sobre la bobina con cada metal (figura original)](figures/metals_original.png)

Todas las muestras bajaron la amplitud, y eso es lo que hacía funcionar al detector. El aluminio (gris) además subió la frecuencia cerca de un 20 %; los otros metales (cobre en rojo, bronce en negro, oro en amarillo y plata en celeste) la cambiaron apenas unos pocos por ciento respecto de la bobina vacía (azul). Las dos piezas de aluminio, una diez veces más pesada que la otra, dieron casi la misma señal, así que concluimos que la masa no influía. Y salvo el aluminio, no pudimos distinguir los metales a partir de la señal.

| Muestra | Frecuencia | Cambio | Amplitud relativa |
|---|---|---|---|
| Bobina vacía | 31,64 kHz | | 1,00 |
| Cilindro de cobre | 32,46 kHz | +2,6 % | 0,87 |
| Lapicera de oro | 32,53 kHz | +2,8 % | 0,77 |
| Cilindro de bronce | 32,83 kHz | +3,8 % | 0,80 |
| Cadena de plata | 30,71 kHz | −2,9 % | 0,62 |
| Aluminio hueco | 37,92 kHz | +19,9 % | 0,44 |
| Aluminio relleno | 37,46 kHz | +18,4 % | 0,53 |

## Revisión del proyecto en 2026

Los datos crudos del osciloscopio se perdieron, pero las figuras dentro del PDF del informe tienen alta resolución, así que extraje las curvas de ahí ([`tools/digitize.py`](tools/digitize.py), resultados en [`data/digitized`](data/digitized)) y ajusté una senoidal a cada una para obtener los números de la tabla. El aluminio hueco aparece en dos figuras distintas, y las dos dan la misma frecuencia con una diferencia menor al 0,1 %. El análisis completo está en [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb), en inglés, y el modelo en [`src/eddy_model.py`](src/eddy_model.py), con [tests](tests/).

### Por qué el metal no importaba

Un campo alterno solo entra en un metal hasta la profundidad de penetración, $\delta = \sqrt{2\rho/(\omega\mu_0)}$, donde $\rho$ es la resistividad y $\omega$ la frecuencia angular. A nuestros 31,6 kHz, $\delta$ vale 0,36 mm para la plata, 0,37 mm para el cobre, 0,44 mm para el oro, 0,46 mm para el aluminio y unos 0,75 mm para el bronce. Todas nuestras muestras eran mucho más gruesas que eso, así que todas se comportaron casi como conductores perfectos: dejaban el campo fuera de su interior, y lo que definía el efecto era qué parte de la bobina tapaban, no de qué estaban hechas.

Para un cilindro de radio $a$, el campo adentro sale de la solución con funciones de Bessel,

$$\mu_{eff} = \frac{2 J_1(ka)}{ka\ J_0(ka)}, \qquad k = \frac{1-i}{\delta}$$

y si la muestra cubre una fracción $\eta$ de la sección de la bobina, la inductancia pasa a ser $L = L_0 [1 + \eta (\mu_{eff} - 1)]$. La parte real de $\mu_{eff}$ corre la frecuencia; la parte imaginaria es la potencia que se pierde en el metal, y baja la amplitud.

![Respuesta a las corrientes de Foucault de cilindros de 5 mm en función de la frecuencia](figures/eddy_response_vs_frequency.png)

A la frecuencia del detector (línea punteada) todas las curvas ya están juntas. Se separan por debajo de unos pocos kHz, y la frecuencia a la que la pérdida es máxima depende directamente de la resistividad: para cilindros de 5 mm es de unos 0,5 kHz para la plata y el cobre, 0,8 kHz para el oro y el aluminio y 2,3 kHz para el bronce. Un detector que trabajara a esas frecuencias, o que midiera la pérdida (la fase) además de la frecuencia, podría distinguir los metales. Es lo que hacen los detectores que discriminan metales.

### Por qué la masa no importaba

El modelo reproduce el salto del 20 % del aluminio con un solo parámetro, $\eta \approx 0.30$: la pieza tapaba alrededor de un tercio de la sección de la bobina. Con las masas y los 8 cm de largo, la pieza rellena tiene un radio de unos 9,6 mm, y si la hueca tiene el mismo exterior, su pared mide apenas unos 0,45 mm, más o menos una profundidad de penetración. Aun así, un tubo delgado deja el campo afuera casi tan bien como un cilindro macizo:

![Fracción del campo que deja afuera un tubo de aluminio en función del espesor de pared](figures/hollow_vs_filled.png)

Por eso la masa no importaba. El modelo incluso da la pequeña diferencia entre las dos piezas (37,9 contra 37,5 kHz) con el signo correcto, aunque con tantas aproximaciones eso puede ser en parte suerte. Lo que no explica es toda la caída de amplitud: predice unos 3,3 V y medimos entre 1,6 y 1,9 V.

Las otras muestras subieron la frecuencia entre 2,6 y 3,8 %, lo que equivale a tapar solo entre el 5 y el 7 % de la bobina: simplemente eran mucho más chicas. En el caso de la lapicera, el oro probablemente sea solo una capa fina sobre otro metal; esa capa es mucho más delgada que la profundidad de penetración, así que la bobina ve sobre todo el metal de abajo. La excepción es la cadena de plata, que *bajó* la frecuencia, algo que las corrientes de Foucault no pueden hacer, porque siempre reducen la inductancia. Una pieza chica de acero, como el resorte del broche, lo explicaría, pero ya no lo puedo comprobar.

### Un cabo suelto en el oscilador

Con los componentes nominales, el circuito debería oscilar a unos 15 kHz, pero todas las figuras del informe muestran 31,6 kHz. La bobina debía tener unos 0,66 mH y no los 2,9 mH que tenía marcados, o los capacitores eran menores que su valor nominal. El modelo usa 0,66 mH, calibrado con la bobina vacía; para los cambios relativos solo necesita que ese valor sea el correcto.

El informe revisado, en [español](report/informe.pdf) y en [inglés](report/report_en.pdf), incluye este análisis. El [informe original de 2025](report/original_2025/informe_original_2025.pdf) se conserva tal como se entregó.

## Limitaciones

- No hay datos crudos; todo sale de curvas digitalizadas de las figuras del informe.
- No se registraron los tamaños de los cilindros de cobre y bronce, de la lapicera de oro ni de la cadena de plata, así que el modelo solo puede decir qué fracción de la bobina tapaba cada uno.
- La pared de la pieza hueca de aluminio se infiere de su masa, suponiendo el mismo radio exterior que la rellena.
- El modelo trata las muestras como cilindros largos en un campo uniforme y no incluye la saturación del operacional, que probablemente explica por qué subestima la caída de amplitud.

## Referencias

1. Y. Kraftmakher, *Metal detection and the Theremin in the classroom*, Bar-Ilan University (2004).
2. L. D. Landau y E. M. Lifshitz, *Electrodynamics of Continuous Media*, 2.ª ed., Pergamon (1984), capítulo sobre corrientes de Foucault.
3. Texas Instruments, *TL08x JFET-Input Operational Amplifiers*, hoja de datos.

---

Santino Viviani · [LinkedIn](https://www.linkedin.com/in/santino-viviani-33233a379/)

Código bajo licencia MIT; textos, figuras y datos bajo CC BY 4.0.
