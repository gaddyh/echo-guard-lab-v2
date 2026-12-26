# Lab instructions
Keep the lab independent of production. Prefer simple, dependency-free code. Preserve exact source provenance; never silently edit message text or legacy labels. New category/role annotations require human review before gold promotion. Keep ambiguous cases outside active signal/noise sets. Preserve source-family split boundaries and avoid train/test leakage. Never commit real child messages, secrets, or personal data. Keep PPI sampling separate from synthetic EDD generation. Run tests before committing.

## Mandatory root-cause investigation before suppression (EDD)

**Never suppress unexplained data.** Before filtering, ignoring, dropping,
or classifying an unexpected input as contentless, investigate its
original payload and trace it across the entire processing pipeline.
Suppression must be evidence-based, never a workaround for an unsupported
format or an unexplained processing failure.

- Verify what the upstream provider actually emitted (event type,
  envelope, content fields, and relevant metadata), then compare each
  normalization, pseudonymization, persistence, enrichment, and analysis
  boundary. Distinguish genuinely content-free protocol traffic from
  content that was lost, unsupported, or not yet retrieved.
- Investigate representative examples and quantify affected and
  unaffected cases. Do not treat an `OTHER` type, null/empty text, a
  missing field, or a downstream error as proof that there is no relevant
  content. Check edits, replies, structured messages, media, and
  provider-specific formats wherever applicable, including other
  providers and chat types that share the mechanism.
- Document the root cause, evidence, scope, expected treatment, and any
  unresolved cases. If a format is unknown or a stage failed, distinguish
  that explicitly from a verified contentless event or successful
  no-alert outcome. Preserve existing durable retry/diagnostic paths;
  do not silently discard potentially relevant information.
- Fix information loss in the responsible layer and add regression
  coverage (and EDD evaluations when AI behavior is affected). Verify
  both that legitimate content reaches the consumer and that confirmed
  irrelevant protocol traffic does not produce duplicate analyses or
  spurious alerts. A decrease in error counts alone is not evidence of
  correctness.
- Investigate production read-only by default, using redacted metadata,
  authorized evidence, and synthetic fixtures. Never commit raw child
  messages, secrets, or personal data, or change production filtering,
  retention, replay, or deployment behavior without the required
  authorization. Existing evidence-backed suppression policies remain
  valid; re-open them if new evidence contradicts their assumptions.
