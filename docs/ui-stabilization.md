# Estabilización de la interfaz y pruebas por bloques

Actualizado: 2026-11-28. Estado: cambios implementados y comprobados automáticamente;
aceptación por bloques en curso. Commit parcial de acceso y cuentas: `c442d68`
(2026-11-29), creado en main sin push. La navegación compartida y los cambios
financieros siguen pendientes según `docs/approved-access-accounts.md`.

## Cambios realizados

- Navegación inferior solo con iconos: Movimientos, Ahorros, Inicio (logo propio),
  Presupuestos y Perfil. Cuentas se abre desde Perfil, antes de Informes.
  El usuario aprobó esta parte para commit y solicitó un sobre abierto para Ahorros,
  ya implementado. Pendiente delimitar el commit respecto de la reestructuración
  financiera acumulada; la aprobación visual no implica validar todos sus flujos.
- Encabezado Expo con nombre `life-admin` y cinta de tasas sobre fondo oscuro.
  Eliminada la tarjeta duplicada de tasas del inicio y su consulta adicional.
- Icono propio de Life Admin integrado en el encabezado, iOS, Android y favicon de
  Expo web. Diseño y validación: [Icono de la aplicación](app-icon.md).
- Contraseñas con ojo para mostrar/ocultar y etiquetas accesibles en español, en
  Expo y formularios web. Iconos de `@expo/vector-icons` compatibles con Expo 57.
- El registro acepta usuarios independientes sin sesión previa. La primera cuenta
  de una instalación vacía mantiene el rol inicial de administración.
- El encabezado Expo muestra icono de Life Admin y una cinta que rota entre BCV
  dólar/euro (con sus símbolos $ y €) y Binance P2P compra/venta, junto a la campana.
- Registro con alias y entrada automática; eliminado el generador de cuentas,
  categorías y meta de ahorro. Una cuenta nueva no recibe datos financieros.
- Restablecimiento local autorizado: se borraron los dos usuarios anteriores con
  respaldo SQLite. Después se conservaron el nuevo usuario y su sesión y se
  limpiaron sus datos financieros de prueba, con un segundo respaldo. Los respaldos
  temporales tienen permisos `0600` y no forman parte del repositorio.
- Cuentas: una sola moneda (USD, VES o USDT) en formularios Expo y web. La API
  rechaza listas de varias monedas o valores predeterminados distintos. Los dos
  campos internos siguen existiendo por compatibilidad; contienen la misma moneda.
- La lista de cuentas usa el saldo de la moneda real, sin asumir siempre USD.
- Listas y resumen se recargan al recuperar el foco. Las operaciones en los
  formularios de ahorro actualizan el resumen y las cuentas después de guardar.
- Menú inferior con iconos y entrada visible a Presupuestos. Campana superior con
  contador, bandeja, actualización y marcado individual o completo como leído.
  Se corrigieron el contrato de respuesta (`notifications`, `unread_count`, `id`)
  y la autorización: no se puede marcar una notificación de otro usuario.
- Presupuestos Expo: selección de mes por nombre, mes completo / primera quincena /
  segunda quincena; lista de los presupuestos del mes, detalle por categoría,
  creación y edición de gastos previstos. La creación pide el dinero disponible
  una sola vez; la referencia de fondos se calcula para el mes anterior.
- El presupuesto sin aportes detallados toma como fondos el monto manual indicado.
  Los gastos cuentan en el total aunque no exista una categoría prevista. Se
  distinguen el dinero por distribuir y el saldo después de los gastos.
- Las cuatro consultas de referencia se ejecutaron con éxito. La consulta del euro
  se corrigió a `/v1/euros/oficial`: `/v1/euros` devuelve una lista. Fuente:
  [DolarAPI: euro oficial](https://dolarapi.com/docs/venezuela/operations/get-euro-oficial).

## Auditoría de español

Se revisaron textos JSX, cabeceras de navegación, etiquetas de enumeraciones,
formularios, errores de autenticación y finanzas, notificaciones generadas, plantillas
web y etiquetas del PDF. Se corrigieron textos mezclados como `Dashboard`, `cash`,
`bank`, `Fixed expense`, `Range total`, `planned`, `remaining`, `BUY` y `SELL` en la
presentación. Fechas y formatos numéricos usan español de Venezuela donde se
presentan mediante un formateador regional.

Se conserva **Life Admin**. También permanecen los nombres propios BCV y Binance,
las siglas de monedas y los identificadores internos de rutas/contratos. No se
traducen nombres o descripciones escritos por el usuario. Los mensajes de validación
no exponen texto interno de Pydantic ni los valores sensibles enviados.

No se considera cerrada la auditoría visual hasta recorrer las pantallas en el
móvil. Las traducciones de los textos internos de Expo Go, Android o iOS dependen de
esas aplicaciones y del idioma del dispositivo.

## Validación técnica

- 254 pruebas de unidad e integración aprobadas, incluyendo registro sin datos,
  moneda única, aislamiento de notificaciones, totales de presupuesto y euro BCV.
- TypeScript sin errores; Ruff sin incidencias; `git diff --check` limpio.
- Plantillas Django renderizadas y JavaScript analizado sin errores de sintaxis.
- Backend local y paquete Android de Metro: HTTP 200; iconos incluidos en el paquete.
- Deuda global preexistente todavía abierta: mypy informa 615 errores en 68 archivos;
  el formato global informa 31 archivos. No confundir estas comprobaciones globales
  con una validación completa aprobada.
- La bandeja funciona con las notificaciones persistidas. La recepción remota push
  debe validarse en una compilación nativa configurada; se omite el registro push
  dentro de Expo Go. La bandeja consulta al entrar, volver al primer plano y cada
  30 segundos mientras la aplicación está activa.

## Aceptación manual y commits

Trabajar un bloque a la vez. El usuario informa el resultado; se corrigen los fallos
antes de dar el bloque por aceptado. No marcar estos pasos como completos por pasar
pruebas automáticas. Antes de cada commit, revisar el diff y el alcance, dada la gran
cantidad de cambios acumulados de la reestructuración.

1. [ ] **Acceso y cuentas.** Recargar Expo; probar ojo y sesión. Comprobar que no hay
   cuentas precargadas. Crear una cuenta VES y otra USD; verificar moneda y aparición
   inmediata. Cerrar y volver a abrir la aplicación.
   Confirmar registro de un segundo usuario sin permisos de administrador y revisar
   icono, nombre `life-admin`, cinta oscura junto a la campana y ausencia de tasas
   duplicadas en Inicio antes de aceptar este bloque para commit.
2. [ ] **Ingresos, gastos e intercambios.** Comprobar saldos por moneda, conversión con
   la última tasa BCV, notas/categorías y actualización al volver a la lista.
3. [ ] **Presupuestos.** Crear mes completo y ambas quincenas, localizar cada uno,
   añadir un gasto previsto, registrar un gasto real y comprobar totales y residuales.
4. [ ] **Ahorros.** Crear meta, aportar y retirar; comprobar saldos y actualización.
5. [ ] **Notificaciones e informes.** Campana, contador, leído, recepción push nativa,
   PDF y recorrido final de idioma, colores y accesibilidad.
6. [ ] Acordar y crear el commit de cada bloque aceptado; integrar en `main` solo los
   cambios revisados. No subir a remoto como consecuencia automática de un commit.

## Archivos y flujos empleados

`new-feature`: pruebas en `tests/integration/test_registration.py`,
`tests/unit/application/test_budget_actuals.py` y
`tests/unit/infrastructure/test_market_rate_sources.py`; implementación en
`adapters/api`, casos de uso de presupuestos/notificaciones, `frontend/app`,
`frontend/components`, `frontend/features`, cliente API, tareas y plantillas web.

`update-docs`: este registro, `docs/api.md`, `docs/finance-restructuring-progress.md`,
`IMPROVEMENTS.md`, `PENDING_TASK.md` y `.codex/context.md`.

Para continuar: empezar por el bloque 1 y conservar el usuario actual. No volver a
borrar datos ni usuarios como parte de una comprobación rutinaria. No aplicar
migraciones; estas correcciones no necesitan una nueva migración.
