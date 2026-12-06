# IA_m v0.2.2: propuesta de pistas recursivas para M8

La revisión de v0.2.2 identificó que proporcionar los factores de n−1 no ayuda a factorizar q−1 cuando aparece un factor primo q grande cuya propia prueba depende de esa factorización. La versión publicada solo pasa pistas al primer nodo. Este prototipo privado permite indicar una tabla "children": {q: {factor: exponente}} y deja intacto el formato de certificado Pocklington, así como su verificador. Los factores declarados deben dividir m−1 para el nodo m al que se refieren; no se confía en que sean primos. En modo siguiente primo se sigue exigiendo un testigo exacto para cada entero intermedio.

Ejemplo reproducible: n=498843827674471478542727, q=(n−1)/2=249421913837235739271363, q−1=2·152698914367·816711483743. Aun dando el factor q para n−1, la factorización limitada de q−1 deja juntos esos dos factores. La tabla permite separarlos explícitamente. Si se entregan todas las pistas necesarias, el generador y el verificador funcionan sin SymPy. Si faltan pistas que impiden construir el certificado, se abstiene. Esto mejora la interfaz de generación, no descubre los factores faltantes.

## Pruebas

- 24 cadenas construidas para estresar el cuello de botella: v0.2.2 0/24, extensión 24/24 y modo sin factorización automática 24/24 con las tablas completas. La comparación de siguiente primo dio 0/24 y 24/24 en intervalos cortos dirigidos. No es una muestra representativa de primos aleatorios ni una mejora de velocidad. No se repitieron aquí las 31 abstenciones históricas.
- Siete controles negativos: no suministrar pistas inferiores, exponente inválido, factor inexistente, testigo hijo alterado, testigo intermedio eliminado, candidato posterior a un primo, candidato compuesto.
- Los 17 archivos del manifiesto del ZIP de auditoría coinciden. El ZIP de integración contenido coincide con los 83 archivos del manifiesto público de v0.2.2, SHA-256 del manifiesto 9de9b2042b1646c1b9a4b5b8fe034e83ce559d399521328399863f4aa3cce01b. En la copia coincidente se ejecutó test_integration.py, los nuevos casos de gateway y el banco de SymPy/NumPy con dependencias reales. Esto no equivale a repetir toda la ruta independiente del autor de la auditoría ni a validar rendimiento general. No se modificó GitHub.

## Reproducción del piloto

    sha256sum -c SHA256SUMS
    python3 sin_sympy.py
    python3 prueba.py

El último comando requiere SymPy 1.14 para generar los casos dirigidos y reproducir el control antiguo; el anterior bloquea su importación y regenera y verifica los dos certificados congelados del ejemplo. Los tres archivos de base/ son copias byte a byte de v0.2.2. El prototipo aún no está conectado a la interfaz publicada.
