# content/ — currículo como código

Reglas: `.cursor/rules/content.mdc`. Se carga con `uv run echopath content sync` (Fase 1).

```text
content/
├── domains/<área>.yaml                         # packs por área (escenarios, vocabulario, subáreas)
└── stages/<etapa>/
    ├── stage.yaml                              # orden, tramo (c1|c2), nivel, meta de horas, mínimo del checkpoint
    └── units/<unidad>/
        ├── unit.yaml
        └── lessons/<lección>.yaml              # ejercicios con type + payload
```

Las 7 etapas (`stage-1-foundations` … `stage-7-mastery`) ya tienen su `stage.yaml`: son la fuente de verdad de las metas de horas y de los umbrales de checkpoint (ver `docs/learning-methodology.md` §4). La unidad y la lección de `stage-1-foundations` son un **ejemplo de referencia** del formato, no contenido final.

Cuánto contenido hace falta por etapa: `docs/sizing.md` §2. La Etapa 2 (IT) está completa: ver [docs/etapa-2-fluent-routines.md](../docs/etapa-2-fluent-routines.md).
