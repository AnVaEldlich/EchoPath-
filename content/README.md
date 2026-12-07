# content/ — currículo como código

Reglas: `.cursor/rules/content.mdc`. Se carga con `uv run echopath content sync` (Fase 1).

```text
content/
├── domains/<área>.yaml                         # packs por área (escenarios, vocabulario, subáreas)
└── stages/<etapa>/
    ├── stage.yaml                              # nivel, meta de horas, orden
    └── units/<unidad>/
        ├── unit.yaml
        └── lessons/<lección>.yaml              # ejercicios con type + payload
```

Los archivos de `stage-1-foundations` son un **ejemplo de referencia** del formato, no contenido final.
