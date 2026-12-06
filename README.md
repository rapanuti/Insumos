# Nexo Salud · Insumos

Primera fase funcional para explorar administración y despacho de insumos en varias sedes. Incluye interfaz adaptable, tres cuentas de demostración, inventario por lote, recepción a lotes existentes, entregas a pacientes ficticios, historial, registro de pacientes, recetas con varios productos y reportes diarios/mensuales.

## Ejecutar

Requiere Python 3.10 o posterior; no necesita paquetes externos.

```sh
python3 server.py
```

Abrir http://127.0.0.1:8765. Para elegir otro puerto, establecer la variable `PORT`.

| Rol de prueba | Usuario | Contraseña |
|---|---|---|
| Administrador | admin | demo2026 |
| Despachador | despacho | demo2026 |
| Médico | medico | demo2026 |

La base SQLite se crea en `data/insumos.sqlite3` y conserva las operaciones entre reinicios. Las sesiones se cierran al reiniciar el servidor. Los recursos visuales y la base funcionan localmente sin servicios externos.

## Instalar junto a XAMPP (Windows)

Esta aplicación usa **Python y SQLite**. XAMPP puede aportar Apache como puerta de entrada al sistema, pero Python debe ejecutarse por separado. No necesita PHP, MySQL, MariaDB ni importar archivos en phpMyAdmin.

Los pasos siguientes suponen XAMPP en `C:\xampp` y el proyecto en `C:\Insumos`. Adapta las rutas si instalaste en otro lugar. Es una configuración de demostración con datos ficticios; no prepara el sistema para uso clínico real.

### 1. Preparar los archivos

1. Instala [XAMPP para Windows](https://www.apachefriends.org/) y Python 3.10 o posterior desde [Python](https://www.python.org/downloads/windows/), incluyendo el lanzador `py`.
2. Copia o descomprime el proyecto completo en `C:\Insumos`: deben estar `server.py`, `web` y el resto de los archivos.
3. Guarda el proyecto **fuera de `htdocs`** para evitar que Apache publique el código o la base de datos.
4. Comprueba Python desde PowerShell:

```powershell
py -3 --version
```

Si `py` no se reconoce, revisa la instalación de Python o utiliza la ruta completa de `python.exe` en los comandos siguientes.

### 2. Iniciar el servicio Python

En PowerShell:

```powershell
Set-Location C:\Insumos
$env:INSUMOS_HOST = "127.0.0.1"
$env:PORT = "8765"
py -3 server.py
```

Deja esa ventana abierta mientras pruebas. Visita `http://127.0.0.1:8765` para comprobar que aparece el inicio de sesión. Al primer arranque se crea `C:\Insumos\data\insumos.sqlite3`; la cuenta de Windows que ejecuta Python necesita permiso de escritura en `data`.

Este paso ya permite usar el sistema desde esa computadora, incluso sin iniciar XAMPP.

### 3. Configurar Apache de XAMPP

Haz una copia de respaldo de `C:\xampp\apache\conf\httpd.conf` antes de editarlo. Abre ese archivo y comprueba que estas líneas estén activas, sin `#` al principio; no las dupliques si ya existen:

```apache
LoadModule proxy_module modules/mod_proxy.so
LoadModule proxy_http_module modules/mod_proxy_http.so
```

Crea el archivo `C:\xampp\apache\conf\extra\insumos.conf` con este contenido:

```apache
Listen 127.0.0.1:8088

<VirtualHost 127.0.0.1:8088>
    ServerName localhost
    ProxyRequests Off
    ProxyPass "/" "http://127.0.0.1:8765/"
    ProxyPassReverse "/" "http://127.0.0.1:8765/"

    <Location "/">
        Require local
    </Location>
</VirtualHost>
```

Añade al final de `httpd.conf` esta línea una sola vez:

```apache
Include conf/extra/insumos.conf
```

Se utiliza un puerto propio, `8088`, para conservar el sitio habitual de XAMPP. La aplicación debe abrirse en la raíz de ese puerto: `http://localhost:8088/`. La versión actual usa rutas como `/api/` y `/style.css`; copiarla a `htdocs/insumos` y abrir `/insumos/` no configura su funcionamiento.

Comprueba la sintaxis desde otra ventana de PowerShell:

```powershell
& "C:\xampp\apache\bin\httpd.exe" -t
```

Si muestra `Syntax OK`, inicia Apache desde XAMPP Control Panel, o detenlo e inícialo si ya estaba funcionando. Solo necesitas iniciar Apache, además del proceso Python del paso anterior.

### 4. Entrar y verificar

Abre `http://localhost:8088/` e ingresa con las cuentas de prueba de este README. Registra un paciente ficticio, crea una receta como médico y confirma su entrega como despachador. Comprueba el movimiento en Historial y el descuento en Inventario.

Apache redirige las peticiones al servicio Python local. Ambos procesos deben permanecer encendidos; cerrar el navegador no los detiene. Esta guía no configura el inicio automático de Python con Windows.

### 5. Acceso opcional desde celulares y tabletas por wifi

Para una prueba con datos ficticios en la red interna:

1. En la computadora anfitriona, ejecuta `ipconfig` e identifica la IPv4 del adaptador conectado a la red de la sede. Conviene reservar esa dirección en el router.
2. Por ejemplo, si la computadora tiene `192.168.1.50` y la red interna es `192.168.1.0/24`, reemplaza `insumos.conf` por:

```apache
Listen 192.168.1.50:8088

<VirtualHost 192.168.1.50:8088>
    ServerName 192.168.1.50
    ProxyRequests Off
    ProxyPass "/" "http://127.0.0.1:8765/"
    ProxyPassReverse "/" "http://127.0.0.1:8765/"

    <Location "/">
        Require ip 192.168.1.0/24
    </Location>
</VirtualHost>
```

3. Sustituye la IP y la subred del ejemplo por las reales. Valida la configuración con `httpd.exe -t` y reinicia Apache.
4. Permite el puerto TCP `8088` en el firewall de Windows solo para el perfil privado y la subred de la sede. Mantén Python escuchando en `127.0.0.1:8765`.
5. Conecta los dispositivos al mismo wifi y abre `http://192.168.1.50:8088/`, usando la IP real. En esta modalidad también debes usar esa dirección desde la computadora anfitriona.

La comunicación seguirá funcionando sin internet mientras la computadora, el router y la red local estén activos. Esta guía usa HTTP para pruebas: antes de manejar información real hacen falta HTTPS y los controles de seguridad pendientes del proyecto. No abras estos puertos hacia internet.

### Solución de problemas

| Problema | Qué revisar |
|---|---|
| Apache muestra `Invalid command ProxyPass` | Activa `proxy_module` y `proxy_http_module` en el `httpd.conf` usado por XAMPP. |
| Error `502` o `503` | Comprueba que Python siga ejecutándose y que `http://127.0.0.1:8765` responda en la computadora anfitriona. |
| Apache no inicia o el puerto está ocupado | Consulta el log de Apache en XAMPP y ejecuta `httpd.exe -t`; el puerto `8088` debe estar libre y la IP de `Listen` debe pertenecer al equipo. |
| Otro equipo recibe `403` | Revisa que `Require ip` incluya la subred real del dispositivo. |
| El celular no conecta | Revisa IP, puerto, firewall y que el wifi no sea una red de invitados con aislamiento entre dispositivos. |
| Se cierra la sesión al reiniciar Python | Es el comportamiento de esta demo: inicia sesión nuevamente. |
| Error al escribir la base | Revisa los permisos de la carpeta `data`; no borres la base para resolverlo. |

La configuración se ha documentado siguiendo la [referencia oficial de proxy inverso de Apache](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html) y la [guía de XAMPP para Windows](https://www.apachefriends.org/faq_windows.html). No se ha ejecutado una instalación de XAMPP en Windows en este entorno.

## Probar los recorridos

1. Ingresar como administrador, abrir Inventario y recibir unidades en un lote vigente.
2. Salir e ingresar como despachador. La recepción no está habilitada para este rol.
3. Abrir Despachar, seleccionar paciente, lote y cantidad; confirmar y comprobar el saldo.
4. Intentar una cantidad superior a la existencia o un lote vencido; comprobar el rechazo.
5. Consultar Pacientes para verificar la entrega con su responsable.
6. Abrir Reportes, elegir período diario o mensual y exportar CSV compatible con Excel. La opción de impresión permite guardar PDF desde el navegador.
7. Cambiar de sede para consultar su inventario separado.

## Pacientes, recetas e historial

- **Pacientes:** registrar nombre y documento, buscar con o sin espacios, puntos o guiones y consultar recetas y entregas de todas las sedes de la demo. Se bloquean documentos duplicados.
- **Recetas:** ingresar como `medico`, seleccionar un paciente almacenado y añadir varios medicamentos/insumos, sus cantidades e indicaciones manuales. Guardar deja la receta pendiente y no reduce existencias.
- **Despacho:** ingresar como `despacho` o `admin` y confirmar la entrega completa desde Recetas, Despachar o la ficha del paciente en la sede correspondiente. Todos los productos se descuentan juntos o ninguno si un lote está vencido o no alcanza la existencia. Reintentar no vuelve a descontar.
- **Historial:** buscar por cédula, nombre o producto y filtrar por sede. Cada entrega muestra cantidad, lote, fecha, paciente, responsable y receta vinculada cuando aplica.

En esta fase, la receta propone lotes existentes y permite entrega completa. Quedan pendientes entregas parciales, cambio de lote al dispensar, cancelaciones y firma clínica. Solo el médico puede registrar recetas; los perfiles administrativos y de despacho confirman las entregas. El historial registra entregas, sin cobros ni ventas.

## Verificación automatizada

```sh
python3 -m unittest discover -s tests -v
```

Las pruebas usan una base temporal independiente. Las 18 pruebas cubren recepción, despacho, historial, pacientes duplicados, recetas de varios productos, permisos, autenticación, cantidades inválidas, lotes vencidos, falta de existencia, reintentos, concurrencia y reportes filtrados por sede.

## Límites de esta fase

Es una demostración con datos ficticios, acceso de prueba a ambas sedes y autenticación simplificada. No ingresar datos reales ni exponerla a internet. El servidor se limita a la computadora local por defecto. No está desplegada en la red wifi de una sede.

Todavía no incluye historia clínica completa, enfermería, alta de productos/lotes, transferencias, devoluciones, sincronización central, instalación automática, cifrado, respaldos ni configuración de zona horaria por sede. Los reportes de esta fase usan UTC, exportan CSV y permiten imprimir; no generan archivos XLSX ni PDF directamente.

La propuesta de operación por wifi interno y los requisitos completos están en [alcance funcional](docs/alcance.md). Los resultados de esta fase están en [pruebas](docs/pruebas-fase-1.md).
