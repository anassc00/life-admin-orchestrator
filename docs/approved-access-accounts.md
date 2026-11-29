# Bloque aprobado: acceso y cuentas

Fecha: 2026-11-29. El usuario autorizó guardar solo el bloque aprobado y continuar
con ingresos, gastos e intercambios.

## Alcance del commit

- Registro público mediante alias, sesión web automática y token móvil persistido.
- Usuarios normales después del primer administrador inicial; sin datos financieros
  precargados al registrarse.
- Mostrar/ocultar contraseña y mensajes de acceso en español.
- Crear y editar cuentas con una sola moneda; actualizar la lista al recuperar foco.
- Acceso a Cuentas desde Perfil y símbolo de sobre abierto para Ahorros.
- Paleta Cherry Cola/verde manzana, icono propio y dependencias Expo compatibles.
- Pruebas y contratos de registro/cuentas, separando los cambios financieros de los
  archivos compartidos mediante selección parcial en Git.

## Validación del contenido seleccionado

Se exportó el índice de Git a un directorio temporal, sin copiar cambios financieros
pendientes. En esa copia pasaron TypeScript y 27 pruebas de registro, autenticación,
perfil y cuentas. La base de pruebas es temporal; no se borraron datos locales.

## Pendientes conservados en el directorio de trabajo

El menú completo de cinco iconos, el encabezado, la campana y la cinta de tasas ya
están aprobados visualmente, pero sus archivos compartidos siguen pendientes porque
referencian presupuestos y notificaciones aún fuera de este commit. El icono propio
está configurado en el paquete; su uso en el encabezado depende de esa integración.
No revertir esos cambios locales ni marcarlos como incorporados a este commit.

La reestructuración financiera, migraciones, PDF, tareas de tasas, presupuestos y
ahorros permanecen pendientes. Este commit no certifica sus flujos.

## Siguiente bloque: ingresos, gastos e intercambios

Probar primero un ingreso USD de sueldo en una cuenta USD vacía: registrar 100 USD
debe dejar 100 USD en esa cuenta y mostrar el movimiento inmediatamente.
Después comprobar VES con la última tasa BCV guardada y USDT con paridad 1:1.
Continuar con gastos por moneda/categoría y finalmente intercambios: descontar de
origen, sumar en destino y calcular la tasa a partir de ambas cantidades.
Esperar los resultados del usuario antes de dar este bloque por aceptado.
