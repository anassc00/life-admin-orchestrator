# Propuestas de mejora para el dashboard

## Objetivo

Convertir el dashboard de Inicio en una vista rápida y confiable de la situación
financiera actual, mostrando qué dinero existe, cómo se movió y qué decisiones
requieren atención.

## Reglas de negocio que debe respetar

### Patrimonio neto

Debe representar la suma equivalente en USD de los saldos actuales de todas las
cuentas. Incluye USD, USDT y VES convertidos con la tasa vigente correspondiente.
No debe incluir metas de ahorro como un valor adicional si ese dinero ya fue
descontado de una cuenta.

### Saldo

Debe calcularse como:

`ingresos - gastos - aportes a ahorros`

El dashboard debe dejar claro que el saldo es un flujo del período seleccionado,
mientras que el patrimonio es una existencia actual.

### Ingresos y gastos

- Los ingresos deben incluir únicamente ingresos registrados.
- No deben sumarse intercambios, gastos planificados ni movimientos duplicados.
- Los gastos presupuestados solo deben afectar el gasto real cuando se marquen como
  realizados.
- Un gasto general sin presupuesto no debe montarse automáticamente sobre un
  presupuesto.

## Mejoras de lógica

### 1. Selector de período claro

Permitir consultar hoy, semana, quincena, mes y período personalizado. Las tarjetas
de ingresos, gastos, ahorros y saldo deben corresponder al período seleccionado.

### 2. Separar período y estado actual

Mostrar juntos, pero claramente diferenciados:

- Resumen del período: ingresos, gastos, ahorros y saldo.
- Estado actual: patrimonio y saldos de cuentas.

### 3. Conversión consistente

Centralizar la conversión a USD para que las tarjetas, cuentas, movimientos y
gráficos usen la misma tasa observada. Mostrar la fecha de actualización de las
tasas y evitar recalcular con una tasa distinta dentro de la misma consulta.

### 4. Presupuestos

Agregar un resumen del presupuesto activo:

- monto disponible;
- monto planificado;
- monto gastado;
- sobrante;
- gastos sin presupuesto;
- porcentaje utilizado.

El porcentaje debe calcularse sobre el presupuesto activo y no sobre todos los
movimientos históricos.

### 5. Alertas accionables

Mostrar alertas solo cuando requieran atención:

- presupuesto excedido;
- cuenta con saldo bajo o negativo;
- tasa desactualizada;
- meta de ahorro completada;
- gasto registrado sin presupuesto;
- factura próxima a vencer.

Cada alerta debe llevar a la pantalla donde puede resolverse.

### 6. Menos ruido y más precisión

- Mantener máximo dos decimales en las tarjetas principales.
- No redondear los cálculos internos.
- Mostrar “Sin datos” cuando no existan movimientos, en vez de presentar valores
  que parezcan cero calculado.
- Evitar que una recarga genere consultas duplicadas.

## Mejoras visuales

### 1. Jerarquía de la pantalla

Orden sugerido:

1. Encabezado y tasa vigente.
2. Patrimonio neto.
3. Resumen del período.
4. Presupuesto activo y alertas.
5. Cuentas.
6. Metas de ahorro.
7. Acciones rápidas.

### 2. Tarjetas más comprensibles

Cada tarjeta debe tener título, valor, período y una breve referencia cuando sea
necesario. Por ejemplo, “Saldo · 1–15 dic.” o “Patrimonio actual”.

### 3. Colores con significado estable

- Verde claro: ingresos, saldo positivo y metas avanzando.
- Rojo: gastos, saldo negativo y presupuestos excedidos.
- Amarillo: advertencias y tasas pendientes de actualizar.
- Morado o neutro: patrimonio, cuentas y datos informativos.

El color no debe ser la única forma de comunicar un estado; siempre debe acompañarse
con texto o iconos accesibles.

### 4. Gráficos pequeños y útiles

Evaluar incorporar:

- barras de ingresos versus gastos por día;
- línea de evolución del saldo;
- barra de presupuesto planificado versus gastado;
- distribución de saldos por cuenta.

No mostrar gráficos si no hay suficientes datos para que sean útiles.

### 5. Cuentas

En cada cuenta mostrar:

- nombre;
- tipo;
- saldo en su moneda original;
- equivalente en USD;
- fecha de última actualización.

La conversión VES debe ser visible y consistente con la tasa mostrada en el
encabezado.

### 6. Espaciado y estados de carga

- Aumentar el margen superior debajo del encabezado.
- Mantener separación suficiente entre tarjetas y valores.
- Usar skeletons o indicadores breves durante la carga.
- Mostrar un estado de error en rojo y negrita, con una acción para reintentar.
- Mostrar mensajes de éxito de forma centralizada y no mediante alertas invasivas.

## Acciones rápidas recomendadas

Desde el dashboard deberían estar disponibles, sin crear otra tarjeta grande:

- Registrar ingreso.
- Registrar gasto.
- Registrar intercambio.
- Aportar a una meta.
- Abrir el presupuesto activo.

## Orden sugerido de implementación

### Prioridad alta

1. Validar y documentar las fórmulas de patrimonio, saldo, ingresos y gastos.
2. Corregir conversiones y tasas en las tarjetas de cuentas.
3. Mostrar período seleccionado en cada resumen.
4. Incorporar el resumen del presupuesto activo.
5. Corregir alertas y estados de error.

### Prioridad media

1. Rediseñar la jerarquía y espaciado de las tarjetas.
2. Agregar accesos rápidos.
3. Mejorar estados de carga, vacío y reintento.
4. Mostrar fecha de actualización de tasas.

### Mejora futura

1. Gráficos diarios y tendencias.
2. Filtros avanzados por cuenta, moneda y categoría.
3. Comparación contra el período anterior.
4. Diferenciador visual para deudas dentro del presupuesto.
5. Personalización del orden de las secciones.

## Criterios de aceptación

- El patrimonio coincide con la suma actual de las cuentas convertidas a USD.
- El saldo coincide con ingresos menos gastos menos ahorros del período.
- Los intercambios no aparecen como ingresos ni gastos.
- Los gastos planificados no afectan el gasto real hasta ser aceptados.
- Las tasas usadas en las cuentas coinciden con las del encabezado.
- El dashboard funciona correctamente sin movimientos y durante una recarga.
- Los errores se muestran en rojo y negrita; los éxitos usan un estilo centralizado.
- Todas las cifras visibles principales usan como máximo dos decimales.
