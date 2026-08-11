/# Diagnostico profundo: Mobile app no conecta al backend

## Contexto

La app Expo/React Native (`frontend/`) arranca pero no logra comunicarse con el backend Django (`backend/`). Necesito un diagnostico exhaustivo end-to-end que identifique la causa raiz y proponga fixes concretos.

## Pasos del diagnostico

### 1. Variables de entorno y configuracion de red

- Leer `.env` (raiz) y `frontend/.env` — verificar que `EXPO_PUBLIC_API_URL` apunta a una IP LAN valida y al puerto correcto del backend Django.
- Ejecutar `ifconfig | grep "inet "` y confirmar que la IP configurada (`192.168.0.199`) coincide con la IP actual de la maquina. Si cambio, reportarlo.
- Leer `frontend/constants/config.ts` — verificar que `API_BASE_URL` y `API_V1` se construyen correctamente a partir del env.
- Leer `frontend/eas.json` — verificar que los `env` de cada perfil de build son coherentes.

### 2. Backend Django — verificar que esta corriendo y accesible

- Revisar `config/settings/base.py` y `config/settings/local.py` (si existe):
  - `ALLOWED_HOSTS` debe incluir `*` o la IP LAN.
  - `CORS_ALLOWED_ORIGINS` o `CORS_ALLOW_ALL_ORIGINS` debe permitir requests desde la app mobile.
  - `DEBUG` y `DJANGO_SETTINGS_MODULE` deben estar configurados para desarrollo local.
- Verificar la `DATABASE_URL` en `.env` (raiz): `postgresql://asantos@localhost:5432/life_admin_local?sslmode=disable` — confirmar que la DB existe y el servidor Postgres esta corriendo (`pg_isready`).
- Ejecutar `curl -s http://192.168.0.199:8001/api/v1/auth/me` (o el health endpoint) desde la terminal para confirmar que el backend responde en esa IP:puerto.
- Si el backend no corre, verificar como se lanza (`python manage.py runserver 0.0.0.0:8001`) — debe bindearse a `0.0.0.0`, no a `127.0.0.1`.

### 3. Frontend Expo — verificar el flujo de red

- Leer `frontend/lib/api/client.ts` — verificar que el `fetch` wrapper envia los headers correctos (`Content-Type: application/json`, `Authorization: Bearer ...`).
- Revisar `frontend/features/auth/authStore.ts` — verificar que el bootstrap de auth (getToken -> getMe) maneja correctamente el caso donde no hay token.
- Leer `frontend/app/(auth)/login.tsx` y `frontend/app/(auth)/register.tsx` — verificar que llaman correctamente al API client.
- Comprobar si hay un proxy, firewall, o VPN que pueda bloquear la conexion LAN entre el dispositivo/emulador y la maquina de desarrollo.

### 4. Android — permisos y seguridad de red

- Leer `frontend/android/app/src/main/AndroidManifest.xml`:
  - Verificar que tiene `<uses-permission android:name="android.permission.INTERNET"/>`.
  - Verificar si hay `android:usesCleartextTraffic="true"` en `<application>` (necesario para HTTP sin TLS en Android 9+).
- Verificar si existe `frontend/android/app/src/main/res/xml/network_security_config.xml` — si no existe y la API usa HTTP (no HTTPS), Android bloqueara las requests silenciosamente.
- Si falta cleartext traffic, crear la network security config y referenciarla en el manifest.

### 5. Expo SecureStore y compatibilidad de plataforma

- Confirmar que `expo-secure-store` funciona en el entorno actual (nativo vs web).
- Verificar que el fallback a `localStorage` en web (recien agregado en `client.ts`) funciona correctamente.

### 6. Logs y errores en runtime

- Revisar si hay errores en la consola de Metro cuando la app intenta hacer fetch.
- Si es posible, ejecutar `adb logcat | grep -i "network\|fetch\|http\|cleartext"` para capturar errores de red en Android.

## Entregable

Al finalizar el diagnostico, entregar:
1. Lista de problemas encontrados, ordenados por probabilidad de ser la causa raiz.
2. Fix concreto para cada problema (con los cambios de codigo exactos).
3. Comandos para verificar que cada fix funciona.
