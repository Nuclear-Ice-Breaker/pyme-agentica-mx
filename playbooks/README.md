# Playbooks

Un playbook por paso del pipeline (`requisitos/pipeline-sas.yaml`). Cada uno le dice a un agente
de navegador (Claude in Chrome, Playwright + LLM, etc.) **qué lograr**, no qué píxel tocar:
los portales cambian sin aviso y un guion grabado se rompe. El agente verifica el flujo real en el
momento de ejecutarlo.

Formato de cada playbook:

- **Objetivo** y **resultado esperado** (folio, PDF, acuse).
- **Datos del expediente** que usa (rutas JSON). Nunca pide otros a la persona: si falta algo, se detiene
  y devuelve `faltante` al orquestador.
- **Intervención humana**: dónde se detiene y le pasa el control a la persona.
- **Errores conocidos** y cómo recuperarse sin empezar desde cero.
- **Última verificación**: fecha y quién la hizo. Si tiene más de 90 días, el agente avisa.

Reglas comunes, que ningún playbook puede saltarse, en [AGENTS.md](../AGENTS.md).
