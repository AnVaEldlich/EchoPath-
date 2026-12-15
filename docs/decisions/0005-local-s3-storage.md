# ADR 0005 — Almacenamiento S3 local con SeaweedFS

- **Estado:** Aceptado
- **Fecha:** 2026-12-07

## Contexto

El plan usaba MinIO como S3 de desarrollo. Al montar la Fase 0, las imágenes `minio/minio` (Docker Hub) y `quay.io/minio/minio` ya no se pueden descargar sin cuenta: MinIO dejó de publicar imágenes de la edición comunitaria.

## Decisión

- En desarrollo se usa **SeaweedFS** (`chrislusf/seaweedfs`, Apache-2.0) con su pasarela S3, expuesta en `localhost:9000` para no cambiar `S3_ENDPOINT_URL`.
- Credenciales de desarrollo en `infra/seaweedfs/s3.json`; el servicio `storage-init` crea el bucket `echopath-audio`.
- Producción no cambia: **Cloudflare R2**.
- El código usa solo la API S3 a través de `integrations/storage/port.py`, así que el proveedor local es intercambiable.

## Consecuencias

- Las URLs prefirmadas y la subida multiparte deben probarse contra SeaweedFS en la Fase 1 (son parte de la API S3 que implementa).
