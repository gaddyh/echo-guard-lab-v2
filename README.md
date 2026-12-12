# Echo Guard Lab
Standalone Python 3.11+ EDD lab. No dependencies or model calls.

## Quick start
```bash
python -m lab.generate --config configs/bullying.json --output outputs/scenarios.json
python -m unittest discover -s tests -v
```
The default experiment generates 183 cases: 12 final-label-approved bullying cases × 5 distributions × 3 repetitions plus 3 noise-only controls. All conversations contain 150 messages. The JSON config is dependency-free (rather than YAML). The canonical dataset contains 12 bullying cases (including hard negatives) and 21 noise sequences. Other category files retain provisional starter cases; generation excludes them until reviewed. The old bullying candidates were replaced by the explicitly approved cases; other pending cases are not included in this release and remain in the original starter archive.

## Configuration
Set **total_messages** to the exact conversation length. Set **distributions** to a list of strategies: start, middle, end (contiguous), distributed (evenly spaced), random (seeded), or an explicit object such as `{"type":"explicit","positions":[49,50,51,52]}`. For a single strategy, use **distribution** instead (with top-level positions for explicit). Positions are one-based and must match the source signal length. Random placement retries up to 100 times when intact noise blocks cannot fill its gaps; other impossible placements fail explicitly. The generator emits only a chronological message list, position-aligned cumulative ground truth, and provenance. No analysis windowing, overlap, or memory is implemented here; the system under test owns those decisions. Every noise block stays intact; gaps that cannot be filled exactly fail rather than truncating blocks. Reuse is configurable. Noise selection is seeded; same configuration yields identical JSON. Noise is restricted to matching private/group chat type and, by default, Hebrew.

Optional **multi_event_cases** list has objects with name and events; each event specifies category, id, positions. Events must have the same monitored child and chat type, distinct IDs and nonoverlapping positions. E.g.:
```json
{"name":"two-events","events":[{"category":"bullying_humiliation","id":"bullying_001","positions":[11,12,13,14]},{"category":"bullying_humiliation","id":"bullying_008","positions":[101,102,103,104]}]}
```

## Ground truth
Only final judgments of the 12 discussed bullying cases have human approval. All per-message checkpoints are proposed, not approved. Case 012 remains a hard negative with unknown intermediate checkpoints and review tags. Generated labels are derived, not independent gold: cumulative visibility with all prior conversation history, not per-window independent predictions. Multiple events use OR of current checkpoint labels, with unknown retained unless another event is positive. This is an initial parent-attention approximation, not an incident-resolution policy. Input is separate from evaluation provenance, checkpoint labels and source positions; send only input to a model. No generated combinations have independent human semantic validation. No production conversations are included. Use source-case-disjoint splits when constructing future test sets; this initial set is exploratory and not a held-out benchmark. PPI requires representative production sampling, independently of this synthetic EDD dataset.

Parent messages are centralized; a generic non-accusatory fallback is included alongside bullying templates, with urgent guidance as a separate exception. No message contents are exposed in templates. Passive witness cases are not in scope.

## Conversation identity contract
Both source sequences and generated input contain `context: {monitored_child, chat_type}` and a chronological `messages` list. Each message has a natural fictional sender name and text. Only messages authored by the monitored child have `is_monitored_child: true`; absence means another participant, even when their display name matches. The child name remains in context even if silent. No message or participant IDs are sent to the model. Case IDs and original legacy message IDs remain in evaluation/source metadata only. Noise speakers are remapped consistently to conversation actors; current noise contains no participant-name references requiring text substitution.
