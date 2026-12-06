# Alcance del sistema

## Objetivo

Conectar historia clínica, recepción de insumos y entregas a pacientes en varias sedes. Cada despacho confirmado debe generar un movimiento de inventario y una entrada en el historial de entregas del paciente. El sistema debe funcionar sin internet.

## Requisitos confirmados

- Varias sedes, con inventario y usuarios asignados por sede.
- Uso inicial en un centro de Venezuela, sin limitar el producto a ese país.
- Roles de médico, enfermería, almacenista y administrador.
- Historia clínica y una sección propia para el historial completo de entregas.
- Recepción de medicamentos e insumos y descuento automático al despacharlos.
- Dashboards de existencias y consumo.
- Reportes diarios y mensuales exportables.
- Libertad para mejorar los formatos actuales y simplificar su uso.
- Acceso desde computadoras, celulares y tabletas mediante una interfaz web adaptable.
- Las sedes disponen de wifi que puede servir como red interna durante un corte de internet.
- Cada sede usará una computadora pequeña dedicada para alojar el servicio local; también podrá utilizarse como puesto de trabajo mediante el navegador.

## Navegación propuesta

1. **Inicio:** resumen de la sede, existencias bajas, próximos vencimientos y tareas pendientes.
2. **Pacientes:** búsqueda, identificación, atenciones, historia clínica y entregas.
3. **Atenciones:** consulta, antecedentes, alergias, observaciones, diagnóstico e indicaciones según los formularios que valide el equipo clínico.
4. **Entregas:** selección de paciente, indicación cuando corresponda, productos, cantidades y confirmación.
5. **Inventario:** existencias por sede, producto y lote; recepción, movimientos, devoluciones, ajustes y transferencias.
6. **Reportes:** filtros por sede, período, producto y responsable; exportación a Excel y PDF.
7. **Administración:** sedes, usuarios, permisos, catálogo y configuración regional.

La sede activa y el estado de conexión/sincronización deben estar siempre visibles. Las tareas frecuentes deben tener acciones directas: recibir insumos, abrir atención y registrar entrega.

## Pacientes e historia clínica

- Identificador interno independiente del documento nacional; admitir personas sin documento y menores de edad.
- Identificadores de distintos países, fecha de nacimiento y datos de contacto pertinentes.
- Antecedentes, alergias, atenciones, indicaciones y documentos asociados según alcance clínico validado.
- Separar la indicación, la dispensación y la administración: entregar un medicamento no demuestra que se administró.
- Historial de entregas con producto, presentación, cantidad, unidad, lote, sede, fecha y responsable.
- Detectar posibles duplicados; las unificaciones deben requerir revisión y conservar referencias.
- Calcular edad desde fecha de nacimiento cuando esté disponible; distinguir fecha exacta de dato estimado.

## Inventario y trazabilidad

- Catálogo con denominación, concentración cuando aplique, forma/presentación, unidad base y conversiones explícitas entre empaque y unidad.
- Lotes con vencimiento, procedencia, fecha de recepción y costo cuando esté disponible.
- Existencias disponibles separadas de material vencido, bloqueado o en cuarentena.
- Movimientos por recepción, despacho, devolución, ajuste y transferencia.
- Priorizar lotes con vencimiento más próximo, sujetos a disponibilidad y condiciones de uso.
- Impedir despachos de lotes vencidos/bloqueados y cantidades superiores a las disponibles bajo la autoridad local de inventario.
- Despacho y descuento en una sola transacción; identificador único para impedir duplicación al reintentar.
- Correcciones mediante reversos y movimientos compensatorios con motivo; conservar el registro original.
- Transferencias con estados de salida, tránsito y recepción. No contar el mismo material como disponible en origen y destino.
- No devolver automáticamente al stock utilizable todo material devuelto: registrar evaluación y destino.

## Permisos iniciales para validar

| Rol | Funciones propuestas |
|---|---|
| Médico | Consultar historia autorizada, documentar atenciones y registrar indicaciones. |
| Enfermería | Consultar datos necesarios para su trabajo, registrar cuidados y administración; entregas según autorización local. |
| Almacenista | Recepciones, lotes, inventario y despachos; acceso mínimo a datos del paciente necesarios para entregar. |
| Administrador | Sedes, usuarios, permisos, catálogo y reportes; el rol administrativo no concede por defecto acceso clínico completo. |

Los permisos se delimitan por sede y función. El acceso entre sedes a información clínica debe definirse explícitamente con el centro.

## Operación sin internet

Se diseñará para aprovechar la red wifi interna confirmada por el usuario. Cada sede alojará el servicio local en una computadora pequeña dedicada, accesible desde los navegadores de computadoras, celulares y tabletas. Este servicio mantendrá la autoridad sobre su inventario y sincronizará con un servicio central cuando vuelva internet. Así los equipos de una sede compartirán la misma existencia aunque falle la conexión externa.

La computadora anfitriona también podrá utilizar el sistema desde su propio navegador como puesto de trabajo. El servicio deberá iniciarse automáticamente con el equipo y funcionar independientemente de que el navegador esté abierto. Se configurará para evitar la suspensión durante el horario de operación y disponer de una dirección local estable. El cierre del navegador no debe detener el servicio; apagar o reiniciar el equipo sí interrumpirá temporalmente el acceso de la sede.

Quedan pendientes el sistema operativo, la capacidad del equipo según la carga prevista y el mecanismo de respaldo fuera de ese mismo disco. Se recomienda respaldo eléctrico para el equipo y la red local.

La interfaz y sus recursos necesarios deben servirse desde la sede, sin depender de fuentes, scripts, autenticación o servicios externos para las operaciones locales previstas. El acceso clínico por red interna requiere conexiones cifradas y una configuración de certificados confiable en los dispositivos.

El estado visible debe distinguir conexión con la sede de conexión con el servicio central. Perder internet permite continuar localmente; perder la conexión con la sede impide confirmar despachos compartidos hasta recuperar el acceso. No mostrar una entrega como completada si el servicio local no la confirmó.

### Adaptación a los dispositivos

- Computadoras: vistas amplias para inventario, revisión clínica y reportes.
- Tabletas: formularios de atención y entrega cómodos para uso táctil.
- Celulares: navegación compacta, búsqueda y acciones con controles táctiles; evitar tablas que obliguen a desplazarse horizontalmente para completar tareas frecuentes.
- Mantener las mismas reglas de permisos y validación en todos los dispositivos.
- Evitar guardar historias clínicas en almacenamiento del navegador por defecto en equipos personales o compartidos.

Esta propuesta requiere energía y red local disponibles. Trabajar desde dispositivos totalmente aislados requiere otro mecanismo: asignar existencias a cada dispositivo o limitar ciertos despachos. Varios dispositivos aislados no pueden garantizar simultáneamente que todos vean el mismo saldo actualizado.

- Persistir operaciones antes de confirmar éxito y mostrar pendientes de sincronización.
- Sincronización con reintentos e identificadores únicos, sin volver a descontar movimientos ya procesados.
- Conservar autor, sede, hora local de registro y hora de recepción del servidor.
- Usar zona horaria por sede para cierres diarios y mensuales.
- No sobrescribir notas clínicas concurrentes silenciosamente: conservar versiones y resolver conflictos con revisión.
- Mostrar cuándo se actualizó por última vez la información de otras sedes.
- Delimitar qué historias están disponibles localmente: la información no sincronizada de otra sede no estará disponible durante un corte.
- Definir acceso local, vencimiento de sesiones y propagación de revocaciones de permisos al reconectar.
- Cifrar almacenamiento y comunicaciones, proteger respaldos y verificar restauración.

## Reportes

- Consumo diario y mensual por sede y consolidado, con detalle de producto, unidad y cantidad.
- Costo del consumo cuando existan costos y una política de valoración definida; indicar datos faltantes.
- Distinguir consumo de recepciones, transferencias, devoluciones y ajustes.
- Existencias, mínimos y vencimientos por producto y lote.
- Historial individual de entregas con acceso restringido.
- Exportación a Excel y PDF con filtros, sede, zona horaria, fecha de generación y estado de sincronización.
- Marcar consolidados como provisionales cuando falten operaciones de sedes desconectadas; establecer política para movimientos sincronizados después de un cierre.
- Configurar moneda por sede; no sumar importes de monedas diferentes sin una política explícita de conversión.

## Alcance médico y normativo

Los controles anteriores son requisitos de diseño, no una certificación de cumplimiento médico o legal. Antes de uso con pacientes reales deben validarse los formularios, permisos, conservación de registros, privacidad, consentimiento cuando aplique y requisitos locales de cada país con los responsables correspondientes.

La primera implementación no debe recomendar dosis ni tomar decisiones clínicas automáticamente. El manejo de medicamentos sujetos a control especial, cadena de frío, firma clínica y otras obligaciones específicas requiere definir y validar sus procesos antes de habilitarlos.

## Primer flujo a implementar

Con datos ficticios: crear dos sedes y usuarios con distintos roles; recibir un lote; registrar paciente y atención; registrar indicación y entrega; comprobar el descuento y el historial; generar el reporte diario y mensual. Después verificar continuidad durante un corte de internet y sincronización sin duplicaciones.

## Decisiones pendientes

1. Sistema operativo y capacidad de la computadora pequeña dedicada; condiciones de energía y respaldo. Se confirma que también podrá funcionar como puesto de trabajo.
2. Cantidad aproximada de sedes, usuarios simultáneos y atenciones diarias.
3. Alcance de formularios clínicos y autorización para consultar pacientes de otras sedes.
4. Productos sujetos a controles especiales y necesidades de almacenamiento.
5. Formato requerido de reportes, política de costos y cierres.

## Criterios de aceptación principales

- Una entrega confirmada reduce una única vez el lote de la sede correcta y aparece en el historial del paciente.
- Un despacho inválido no modifica inventario ni genera una entrega confirmada.
- Las correcciones conservan trazabilidad del registro original.
- Dos usuarios de la misma sede no pueden despachar la misma última unidad.
- El corte de internet no impide operar en la red local propuesta.
- Computadoras, celulares y tabletas conectados a la misma sede observan los movimientos confirmados del mismo inventario.
- Las tareas principales funcionan en pantallas pequeñas y con controles táctiles.
- La pérdida de conexión con el servicio local se comunica claramente y no produce confirmaciones falsas.
- La computadora anfitriona permite trabajar desde su navegador mientras atiende a los demás dispositivos.
- Cerrar el navegador de la computadora anfitriona no detiene el servicio; tras reiniciar el equipo, el servicio se inicia automáticamente.
- Reconectar y reintentar sincronización no duplica pacientes, entregas ni movimientos.
- Cada rol accede solo a funciones y datos autorizados.
- Los reportes distinguen períodos, unidades, sedes y consolidaciones incompletas.
