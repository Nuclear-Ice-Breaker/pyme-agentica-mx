# Cómo contribuir

La meta es que constituir una empresa en México sea gratis y sin gestores. Cada persona que use el
proyecto puede dejarlo mejor para la siguiente.

## Contribuciones más valiosas
1. **Hiciste un trámite real:** actualiza el playbook con lo que cambió (sin datos personales) y su
   `_Última verificación_`.
2. **Cambió una regla:** edita `requisitos/<año>.yaml` con la **fuente** (DOF, SAT, SE, IMPI) y el `estado`.
   Un PR sin fuente no se acepta.
3. **Se rompió la API de Marcanet:** sigue `docs/marcas.md → Si deja de funcionar`.
4. **Código:** issues etiquetados `good first issue` (búsqueda figurativa, RDAP de dominios, generador del .xlsx de socios).

## Reglas
- Nunca subas datos personales reales, acuses, capturas con CURP/RFC o archivos de e.firma.
  Usa los datos ficticios de `ejemplos/`.
- `uv run pytest` debe pasar. Las pruebas que tocan portales reales llevan `@pytest.mark.live`.
- Nada de evadir captchas ni de automatizar firmas o pagos (ver `AGENTS.md`).
- Español claro; los textos los leen personas que nunca han hecho un trámite.
