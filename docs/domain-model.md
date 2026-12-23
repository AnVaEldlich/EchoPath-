# Modelo de dominio — EchoPath

Tablas en PostgreSQL. Claves primarias `uuid` (v7, ordenables por tiempo). Todas las tablas tienen `created_at` y `updated_at` en UTC salvo que se indique otra cosa. El módulo dueño de cada tabla aparece entre corchetes; solo ese módulo escribe en ella.

## identity

- **users** [identity]: `id`, `email` (único, minúsculas), `password_hash`, `display_name`, `timezone` (IANA, ej. `America/Bogota`), `pending_timezone` y `pending_timezone_from` (un cambio de zona espera al siguiente día local para no romper ni regalar el streak; antes de la ubicación aplica de inmediato), `explanation_language` (`en` | `es`), `status` (`active` | `pending_placement` | `not_admitted` | `deleted`), `role` (`learner` | `admin`; solo lo asigna `echopath users set-role`, [ADR 0015](decisions/0015-rol-admin.md)), `last_seen_at`.
- **refresh_tokens** [identity]: `id`, `user_id`, `token_hash`, `family_id`, `expires_at`, `revoked_at`.

## onboarding

- **learner_profiles** [onboarding]: `user_id` (PK), `domain_id` (ej. `it`), `subdomain` (ej. `backend`), `goal` (texto corto), `target_level` (`C1` | `C2`, por defecto `C1`), `daily_goal_minutes` (10 | 20 | 30 | 45 | 60), `reminder_time` (hora local), `current_stage_id`. El usuario lo edita desde `/profile`; ver [ADR 0006](decisions/0006-ruta-c2.md).
- **placement_tests** [onboarding]: `id`, `user_id`, `status`, `listening_score`, `speaking_scores` (jsonb, por criterio), `result_level` (`A2` | `B1` | `B1+` | `B2` | `B2+` | `C1`; C1 significa "C1 o más" y entra al tramo C2), `completed_at`.

## curriculum (cargado desde `content/`)

Solo las escribe `echopath content sync` ([ADR 0007](decisions/0007-carga-del-curriculo.md)). Todas tienen `archived_at`: lo que desaparece del YAML se archiva, nunca se borra. El `order` del YAML se guarda como `position`.

- **stages**: `id` (slug, ej. `stage-1-foundations`), `position`, `track` (`c1` | `c2`), `level` (`B1` … `C2`), `title`, `target_hours`, `checkpoint_min_score` (0–5), `planned_lessons` (meta de [sizing.md](sizing.md#2-contenido-por-área)).
- **units**: `id`, `stage_id`, `position`, `title`, `domain_id` (nullable = todas las áreas).
- **lessons**: `id`, `unit_id`, `position`, `title`, `kind` (`regular` | `speak_up` | `review` | `checkpoint`), `estimated_minutes`, `xp_reward`, `content_version` (hash del YAML de la lección).
- **exercises**: `id` (`<lección>--<posición>`), `lesson_id`, `position`, `type` (ver metodología §6), `payload` (jsonb validado por el esquema de su tipo), `media` (jsonb: claves de audio en almacenamiento, marcas de tiempo por palabra).
- **domain_packs**: `id` (ej. `it`), `title`, `subdomains` (jsonb), `scenarios` (jsonb), `vocabulary` (jsonb).

## learning

- **lesson_progress** [learning]: `user_id`, `lesson_id`, `status` (`in_progress` | `completed`), `current_exercise_index`, `best_score`, `last_score`, `times_completed`, `started_at`, `first_completed_at`, `last_completed_at`. PK `(user_id, lesson_id)`.
  - Sin fila, la lección está bloqueada o disponible: el API lo calcula (una lección abre cuando la anterior está completada).
  - Los intentos posteriores a `last_completed_at` forman una nueva pasada (repetir la lección).
- **exercise_attempts** [learning]: `id`, `user_id`, `exercise_id`, `lesson_id`, `client_attempt_id` (único por usuario → idempotencia), `answer` (jsonb), `score` (0–1), `correct`, `feedback` (jsonb), `speaking_seconds`, `listening_seconds` (acotados por ejercicio en el API), `run` (1 la primera vez por la lección, 2 en la primera repetición…). `recording_id` llega con E08.
- **stage_progress** [learning]: `user_id`, `stage_id`, `speaking_seconds`, `listening_seconds`, `checkpoint_passed_at`.

## speech

- **recordings** [speech]: `id`, `user_id`, `kind` (`attempt` | `free_talk` | `placement` | `tutor`), `storage_key`, `mime_type`, `duration_seconds`, `size_bytes`, `upload_status` (`uploading` | `uploaded` | `failed`), `multipart_upload_id`, `retain_until`.
  - Hoy solo existe `kind = attempt`. `title`, `prompt`, `exercise_type`, `lesson_id` y `exercise_id` son texto plano (sin clave foránea) para mostrar la grabación en el perfil aunque cambie el contenido. `multipart_upload_id` llega con E08 y `failed` con la Fase 2.
  - Un trabajo del worker borra cada hora las que pasaron `retain_until` y las subidas que nunca se confirmaron.
- **transcripts** [speech]: `id`, `recording_id`, `provider`, `text`, `words` (jsonb: `[{w, start, end, confidence}]`), `language`, `status`.

## feedback

- **session_reports** [feedback]: `id`, `user_id`, `recording_id`, `topic`, `metrics` (jsonb: wpm, pausas, muletillas, mtld…), `rubric` (jsonb, 0–5 por criterio), `corrections` (jsonb), `vocabulary_upgrades` (jsonb), `focus_points` (jsonb), `llm_model`, `status`.
- **mistakes** [feedback]: `id`, `user_id`, `source` (`attempt` | `report`), `source_id`, `category` (`grammar` | `vocabulary` | `pronunciation` | `fluency`), `pattern` (ej. `present_perfect_for_vs_since`), `original`, `corrected`, `explanation`, `srs_state` (jsonb FSRS), `due_at`.

## gamification

- **daily_activity** [gamification]: `user_id`, `local_date`, `speaking_seconds`, `listening_seconds`, `practice_seconds` (lo que cuenta para la meta diaria), `xp`, `lessons_completed`, `goal_met_at`, `freeze_used`. PK `(user_id, local_date)`.
- **streaks** [gamification]: `user_id` (PK), `current_length`, `longest_length`, `last_active_date`, `freezes_available`.
- **xp_ledger** [gamification]: `id`, `user_id`, `amount`, `reason`, `source_id` (ej. `<lección>#<pasada>`), único por `(user_id, reason, source_id)`. El total se suma desde aquí (nunca un contador suelto sin historia).
- **achievements** / **user_achievements** [gamification].

## tutor

- **tutor_conversations** [tutor]: `id`, `user_id`, `context` (jsonb: lección/ejercicio/reporte de origen).
- **tutor_messages** [tutor]: `id`, `conversation_id`, `role` (`user` | `assistant`), `content`, `input_tokens`, `output_tokens`.

## Índices importantes

- `exercise_attempts (user_id, client_attempt_id)` único.
- `mistakes (user_id, due_at)` para el repaso.
- `daily_activity (user_id, local_date desc)` para el streak.
- `lesson_progress` por su PK `(user_id, lesson_id)` para el mapa.
