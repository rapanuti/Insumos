# Pruebas de la fase 1

Fecha: 6 de diciembre de 2026. Entorno local, datos ficticios.

## Administrador

Probado visualmente: inicio de sesión, dashboard, apertura del inventario y recepción de 10 unidades en GUA-2601. Existencia inicial 240; recepción confirmada con saldo 250.

Se detectó durante la revisión que la tabla de inventario no se actualizaba al confirmar la recepción; se corrigió para actualizarla junto al mensaje de éxito. Se volvió a probar con una recepción de 1 unidad: tanto la tabla como la confirmación mostraron saldo 249.

## Despachador

Probado visualmente: inicio de sesión como despacho, recepción oculta, selección de paciente y producto. Intento de entregar 999 unidades rechazado con mensaje de existencia insuficiente y saldo de 250. Entrega posterior de 2 unidades confirmada, saldo 248. Historial de Lucía Mendoza muestra producto, lote, cantidad y responsable Daniel · Almacén.

## Adaptación visual

Revisadas las vistas de dashboard y despacho en escritorio y el formulario de despacho en viewport móvil. El formulario pasa a una columna con controles táctiles; la navegación permite desplazamiento horizontal. También se revisó el reporte mensual en viewport de tableta. La simulación de viewport no sustituye pruebas en teléfonos y tabletas físicos.

## Integridad y permisos

Diez pruebas automatizadas con SQLite temporal cubren autenticación, recepción y despacho con historial, cantidades inválidas, existencias insuficientes sin movimientos, vencimiento, recepción prohibida al despachador, reintento sin doble descuento, identificador reutilizado con datos distintos, competencia por las últimas unidades y exportación diaria/mensual por sede.

## Pendientes

No se ha probado una instalación real en wifi ni un corte físico de internet. La aplicación sirve sus recursos localmente y no depende de servicios externos para estos recorridos. Quedan pendientes instalación, reinicio automático, recuperación de respaldos, pérdida de conexión local, múltiples dispositivos físicos y sincronización entre sedes.


## Ampliación: pacientes, recetas e historial por documento

Se verificó visualmente el siguiente recorrido con datos ficticios:

1. Ingreso como `medico` y alta de Paciente Prueba Receta, documento DEMO-REC-01 (normalizado a DEMOREC01).
2. Búsqueda con `demo rec 01`, que encuentra el mismo paciente sin depender de espacios o guiones.
3. Creación de receta #1 con 2 tabletas de Medicamento de demostración A y 1 frasco de Medicamento de demostración B; indicaciones explícitamente ficticias. La receta quedó pendiente.
4. Ingreso como `despacho` y confirmación de entrega completa de la receta.
5. Búsqueda en Historial con `demo-rec-01`: se muestran los dos movimientos, su lote, paciente, responsable y receta vinculada.
6. Comprobación de inventario: medicamento A pasó de 60 a 58 tabletas y B de 24 a 23 frascos.
7. Revisión de la ficha del paciente en viewport móvil: aparecen la receta entregada y el historial. No se probó en un dispositivo físico.

La suite ampliada tiene 18 pruebas aprobadas. Además de los controles anteriores, verifica documentos duplicados normalizados, permisos exclusivos del médico para registrar recetas, restricción de despacho para el médico, recetas pendientes sin descuento, entrega de varios productos en una transacción, rechazo completo si falla una línea y entrega concurrente/reintentos sin duplicación.

La demo ofrece consulta entre sedes sin permisos granulares; este acceso debe restringirse antes de trabajar con datos reales. No registra ventas, firma clínica, entregas parciales ni cambios del lote propuesto.
