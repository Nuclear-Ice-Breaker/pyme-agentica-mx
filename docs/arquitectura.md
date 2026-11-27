# Constituir una SAS facturable con agentes

**Objetivo:** que cualquier persona en México pueda pasar de una idea a una empresa que emite facturas
con el menor costo y el menor número de vueltas posible. La persona interviene solo donde la ley o la
seguridad lo exigen: firmar con su e.firma, resolver captchas, pagar y acudir en persona cuando no hay
alternativa. Todo lo demás lo preparan los agentes, con cada dato capturado una sola vez.

**Principio rector:** un solo expediente con todos los datos, un orquestador que lleva el estado y
un playbook por trámite. La persona nunca repite un dato ni vuelve a llenar un formulario que ya se llenó.

**Por qué es open source:** los portales de gobierno cambian sin aviso. Ningún equipo pequeño puede
mantener a mano siete integraciones. Lo que sí escala es una comunidad que, cada vez que alguien
constituye su empresa, actualiza el playbook que se rompió y la regla que cambió. Por eso los requisitos
viven en archivos versionados con su fuente, y cada playbook dice cuándo se verificó por última vez.

> Esto no es asesoría legal ni fiscal. Es una herramienta para preparar trámites que la persona revisa,
> firma y presenta bajo su propia responsabilidad, idealmente con apoyo de un contador.

---

## 1. Alcance de la versión base

**Incluye:** una SAS de uno o más socios personas físicas, con actividades no reguladas (software,
consultoría, servicios profesionales, comercio en línea, diseño, educación no formal, etc.), hasta dejarla
**facturando**.

**No incluye (por ahora):**
- COFEPRIS y cualquier giro con permisos sectoriales (salud, alimentos, bebidas, financiero, transporte,
  seguridad, armas, etc.). Se pueden agregar como extensiones con su propio playbook.
- Sociedades con socios personas morales o extranjeros (la SAS no lo permite).
- Otras figuras (S.A. de C.V., S. de R.L.). Están fuera del portal gratuito de la SE.

**¿SAS o persona física?** Antes de constituir, vale la pena preguntar si basta con darse de alta como
persona física en RESICO, que desde 2027 permite ingresos de hasta 5 millones. Este proyecto se enfoca en la SAS
porque separa el patrimonio personal del de la empresa y facilita tener socios, marca y cuenta empresarial.

---

## 2. El expediente único

Un archivo `expediente.json` (esquema en `schemas/expediente.schema.json`) que todos los agentes leen y
actualizan, más una carpeta `evidencia/` con los acuses. **Vive en la máquina de la persona y nunca se
sube al repositorio** (`.gitignore` lo excluye).

| Bloque | Contenido |
|---|---|
| Accionistas | Nombre, CURP, RFC, domicilio, correo, teléfono, porcentaje, si controla otra sociedad, vigencia de la e.firma (solo la fecha) |
| Empresa | Denominaciones en orden de preferencia, objeto social, actividades **del catálogo SAT** (SCIAN solo como referencia), domicilio fiscal, régimen, ingresos estimados |
| Marca | Signo, tipo, clases de Niza, titular |
| Dominios | Nombres y prioridad |
| Banco y contador | Institución elegida y contacto del contador |

**Regla de oro:** `pyme validar` devuelve la lista exacta de lo que falta. El orquestador lo pregunta
una vez, lo guarda y sigue. Ningún agente le pide a la persona un dato que ya está en el expediente.

**Lo que el expediente nunca contiene:** archivos `.key`/`.cer`, contraseñas ni tokens. El validador
rechaza el expediente si detecta algo así.

---

## 3. Arquitectura

```
                ┌───────────────────────────┐
  persona  ◄──► │       Orquestador         │ ◄── requisitos/2027.yaml (reglas versionadas)
                │  (único que habla con la  │ ◄── requisitos/pipeline-sas.yaml (pasos y dependencias)
                │   persona; lleva estado)  │
                └──────┬──────────┬─────────┘
                       │          │  estado.json + evidencia/  (persistente, reanudable)
         ┌─────────────┘          └───────────────┐
         ▼                                        ▼
  Herramientas deterministas              Agente de navegador + playbooks
  (CLI `pyme`, sin navegador)             (un solo copiloto en vivo)
  · validar expediente                    · tuempresa (denominación, constitución)
  · búsqueda de marcas (API Marcanet 2.0) · SAT (RFC, e.firma, régimen, CSD)
  · calendario de obligaciones (.ics)     · IMPI Marca en Línea, dominios, banco
```

**Decisión clave respecto a la versión anterior:** en lugar de siete agentes autónomos, uno por portal,
hay **un solo agente de navegador que trabaja en vivo junto a la persona** y carga el playbook del paso en
curso. La constitución se hace una vez por empresa. Mantener siete integraciones robustas cuesta más de
lo que ahorra, mientras que un copiloto con buenos playbooks se adapta cuando el portal cambia. Lo que sí
se automatiza por completo, sin navegador, es lo determinista: validar datos, buscar marcas y generar el
calendario.

**Estado persistente.** `estado.json` registra cada paso (`pendiente`, `en_curso`, `esperando_persona`,
`bloqueado`, `hecho`, `omitido`), con folio, evidencia e historial. Si el agente se interrumpe, cualquier
otro retoma desde el último paso completado, nunca desde cero.

**Resultado estructurado.** Cada paso devuelve `hecho + folio + evidencia` o `bloqueado + motivo + qué se
necesita`. Si lo que falta es un dato, el orquestador lo pregunta.

---

## 4. El pipeline

| # | Paso | Dónde | Lo hace el agente | Lo hace la persona |
|---|---|---|---|---|
| 0 | Prerrequisitos | local | Valida el expediente y la vigencia de la e.firma | Responder lo que falte, una vez |
| 1 | Búsqueda de marca | Marcanet 2.0 (API) | Antecedentes + semejanza fonética de cada candidata; semáforo | Elegir denominación |
| 2 | Denominación | gob.mx/tuempresa | Captura; si una se rechaza, prueba la siguiente | Captcha + firma |
| 3 | Constitución | gob.mx/tuempresa | Captura socios, objeto y domicilio; descarga contrato y boleta del RPC | Revisar el contrato + firma de **cada** socio |
| 4 | RFC de la sociedad | SAT | Prepara el .xlsx de socios, documentos y propuesta de actividades SAT; llena la cita hasta el captcha | Captcha + firma; **cita presencial** si aplica |
| 5 | e.firma de la sociedad | tuempresa / SAT | Verifica la modalidad; prepara documentos | Generar la llave en su equipo + firma; presencial si aplica |
| 6 | Régimen e IVA | SAT | Comparativo RESICO vs general e IVA 7% vs 16% como insumo | Decidir con su contador + firma |
| 7 | Facturación | SAT | Prepara la solicitud de CSD y un CFDI de prueba | Firma con la e.firma de la sociedad |
| 8 | Dominios | registrador | Disponibilidad y precios de alta y renovación; llena el carrito | Pago (puede hacerse desde el día 1) |
| 9 | Banco | banco elegido | Paquete de documentos y comparativo de cuentas | Onboarding (identificación, biometría, sucursal) |
| 10 | Solicitud de marca | IMPI Marca en Línea | Arma la solicitud por clase y genera la hoja de pago | Pago de derechos + firma |
| 11 | Recordatorios | local | Calendario `.ics` de obligaciones | Importarlo a su calendario |

Las dependencias exactas están en `requisitos/pipeline-sas.yaml`. Los pasos 1 y 8 no dependen de nada
y conviene hacerlos primero.

**Intervenciones de la persona:** entre 8 y 12 acciones puntuales (firmas, captchas, pagos) y **una o dos
visitas presenciales** (SAT, según la modalidad vigente, y quizá el banco). Es lo honesto: hoy no hay
forma legítima de eliminarlas.

---

## 5. La e.firma

**Cómo funciona realmente.** Los portales del SAT, la SE y el IMPI firman en el navegador: en cada
trámite piden seleccionar el `.cer` y la `.key` desde el sistema de archivos y teclear la contraseña. No
hay un almacén del navegador que guarde la e.firma para que un agente "la use". Y si un agente controla el
navegador, también controla esos campos.

**El modelo correcto:**
- El agente prepara todo hasta el diálogo de firma y **se detiene**.
- La persona carga sus archivos y teclea su contraseña, una vez por trámite.
- El agente retoma con el acuse.
- El expediente guarda solo la **vigencia** de la e.firma, para avisar antes de que caduque.

**Por qué no se automatiza la firma.** La e.firma equivale a la firma autógrafa. Cada uso crea una
obligación jurídica. Un agente que firma solo estaría firmando por la persona. Además, la contraseña y la
llave privada nunca deben pasar por un modelo, un log ni un archivo del proyecto.

**La e.firma de la sociedad** es distinta de la personal. La llave privada se genera en el equipo de la
persona con Certifica del SAT. A partir de que existe, los trámites de la sociedad (CSD, marca a su
nombre, banco) usan la de la sociedad.

---

## 6. Captchas, pagos y presencia física

- **Captchas:** los resuelve la persona en el navegador en vivo. El agente avisa ("estoy en el captcha de
  citas del SAT, te toca") y retoma desde ahí. No se usan servicios para romper captchas.
- **Pagos:** el agente llena hasta el botón de pago y muestra concepto, monto y comprobante esperado.
  La persona paga.
- **Presencial:** el agente prepara la cita, la lista de documentos y una hoja con los datos a dictar en
  ventanilla.
- **Sesión expirada o portal caído:** se reintenta el paso con los datos guardados, nunca desde cero.

---

## 7. Requisitos vigentes y reforma fiscal 2027

Todo lo que cambia por ley vive en `requisitos/2027.yaml`, con fuente y estado (`verificado`,
`secundaria`, `por_confirmar`). `pyme requisitos` lista lo que falta confirmar. Resumen en
[reforma-fiscal-2027.md](reforma-fiscal-2027.md). Lo más relevante para una SAS nueva:

- **RESICO PM deja de ser obligatorio** desde el 1 de enero de 2027 y su tope sube de 35 a 50 millones.
- **IVA opcional al 7%** sobre lo cobrado para RESICO, sin acreditamiento.
- **Deducción de inversiones** duplicada en RESICO PM; equipo de cómputo al 100%.
- **Anticipos y pagos al extranjero:** nuevas reglas de deducción (afectan a cualquier startup que paga SaaS o nube).
- **Inscripción al RFC de la SAS:** en 2026 las fuentes indican que pasó a ser presencial con cita.
  Hay contradicción con la página del SAT, así que el playbook verifica en vivo.
- **Límite de ingresos de la SAS:** $7,678,849.94 en 2026. El de 2027 se publica en diciembre.
- **Marcanet 2.0** sustituye a Marcanet y MARCia a partir del 31 de diciembre de 2026.
- **Pendiente:** RMF 2027 (forma de optar por RESICO PM, fichas de trámite). Se actualiza al publicarse.

---

## 8. Riesgos y límites

- **Los portales cambian.** Mitigación: playbooks orientados a objetivos, fecha de última verificación y
  contribuciones de la comunidad después de cada uso real.
- **API de Marcanet no documentada.** Mitigación: `docs/marcas.md` explica cómo redescubrirla desde el
  navegador; pruebas `live` separadas de las unitarias.
- **Normas que cambian.** Mitigación: requisitos versionados por año con fuente; PR sin fuente no se acepta.
- **Responsabilidad legal.** Las declaraciones y firmas son de la persona. El proyecto prepara; la persona
  revisa y presenta.
- **Datos personales.** El expediente es local. El cliente de marcas descarta teléfonos, correos y
  domicilios de terceros que la API del IMPI devuelve.

---

## 9. Hoja de ruta

**v0.1 (esta versión):** expediente y validador, pipeline con estado, búsqueda de marcas en Marcanet 2.0
(antecedentes + fonética), calendario de obligaciones, playbooks de todos los pasos base y requisitos 2027.

**v0.2:** búsqueda figurativa (logotipo), generador del `.xlsx` de socios para el SAT, verificación RDAP
de dominios, comparativo RESICO vs general, actualización con la RMF 2027 y el límite SAS 2027.

**v0.3:** playbooks verificados en vivo por la comunidad (con capturas), extensiones por giro regulado
(COFEPRIS, etc.) como módulos opcionales, y soporte para otras entidades y figuras.
