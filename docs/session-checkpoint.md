# Punto de continuación — 29 de noviembre de 2026

## Objetivo y forma de trabajo

Continuar la reestructuración financiera de Life Admin por bloques. La usuaria prueba
cada bloque en Expo y comunica los resultados antes de aceptarlo y hacer su commit.
Trabajar en español y preservar los datos locales. No restablecer usuarios ni datos.

## Estado en Git

El commit `c442d68` en `main` guarda el bloque de acceso y cuentas: registro público,
alias, sesión automática, ojo de contraseña, cuentas de una moneda, colores e icono.
Pasaron 27 pruebas y TypeScript en una copia del contenido de ese commit. No se hizo
push. Ver `docs/approved-access-accounts.md` para el alcance y sus exclusiones.

**Importante:** Hay numerosos cambios y archivos nuevos sin commit en el directorio
de trabajo, incluidos modelos, migraciones, frontend y backend de la reestructuración.
Este documento no contiene su implementación y este checkpoint no la guarda en Git.
No ejecutar `git reset`, `git clean`, `git checkout` ni descartar cambios. Antes de
un commit, revisar dependencias y separar el alcance aceptado por la usuaria.

## Trabajo actual: ingresos, gastos e intercambios

En el directorio de trabajo se implementó que las cuentas determinan la moneda en los
formularios de ingresos, gastos e intercambios; los intercambios ofrecen cuentas
destino de otra moneda. «Otros pagos» se muestra como «Otros» y permite añadir una
nota opcional que aparece en la lista de movimientos. Las tasas de la cinta y los
informes se muestran con un máximo de cuatro decimales; se mantiene la precisión de
los cálculos. TypeScript y 11 pruebas focalizadas pasaron. Falta probar en el teléfono;
no considerar este bloque aceptado ni guardado en el commit anterior.

Menú y encabezado solicitados: Movimientos, Ahorros, Inicio con logo, Presupuestos y
Perfil; iconos sin títulos, con Cuentas dentro de Perfil. Cinta de tasas junto a la
campana, nombre `life-admin` y sin tarjeta duplicada de tasas en Inicio. Estos cambios
de navegación siguen sin commit porque comparten dependencias con presupuestos y
notificaciones. El icono de Ahorros es un sobre abierto.

## Próxima acción

Pedir a la usuaria recargar Expo y probar un ingreso en una cuenta USD: elegir la
cuenta, seleccionar «Otros», introducir un monto y una nota, guardar, comprobar el
movimiento y el saldo. Después probar sueldo, VES con la última tasa BCV guardada,
USDT 1:1, gastos e intercambios. Corregir los problemas que reporte y actualizar este
documento. No crear un commit del bloque hasta acordar su aceptación y alcance.

Los planes y el seguimiento más extensos están en `docs/finance-restructuring-plan.md`,
`docs/finance-restructuring-progress.md` y `docs/ui-stabilization.md`: actualmente son
archivos locales sin seguimiento en Git y deben preservarse.
