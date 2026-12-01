# CrisisMMD v2.0 schema mapping

## Source and provenance

- Repository: [QCRI/CrisisMMD](https://huggingface.co/datasets/QCRI/CrisisMMD)
- Dataset card: [README at the acquired revision](https://huggingface.co/datasets/QCRI/CrisisMMD/blob/10a5626ba112ab9c50369c473a2062bcf205d708/README.md)
- Acquired revision: `10a5626ba112ab9c50369c473a2062bcf205d708`
- Source directory: `files_individual_events/`
- Local originals: `data/raw/crisismmd/`
- Exact files, acquisition date, source links, sizes, and SHA-256 values are in `data/raw/crisismmd/acquisition_manifest.json`.

The source card describes CrisisMMD as manually annotated Twitter posts and
images from disaster events. The four inspected TSV files do not include an
`event_name` column. The documented event-specific file names provide the
event names used below; this association is evaluation metadata only and is
not an ocean-hazard label.

## Field mapping

| Normalized field | CrisisMMD source | Mapping |
| --- | --- | --- |
| `report_id` | `tweet_id` | Copied as text, preserving leading zeros. Repeated tweet IDs are preserved because the source has multiple image-associated rows. |
| `report_text` | `tweet_text` | Copied as supplied. No text cleaning or normalization is performed. |
| `timestamp` | Not present | Blank. No timestamp is inferred from event dates or IDs. |
| `location` | Not present | Blank. No location is inferred from event name or text. |
| `platform` | Not a TSV field | Blank. The card describes the collection as Twitter data, but no per-row platform value is created. |
| `hazard_category` | Not present | Blank. Humanitarian/informativeness/damage annotations are not ocean-hazard categories. |
| `verified_event_id` | Documented event-specific filename; source `event_name` if present | Event association such as `hurricane_harvey`, used only for external evaluation and event-wise reporting. It is not a verified hazard label. |
| `source_dataset` | Repository provenance | `QCRI/CrisisMMD@<commit>` for every row. |
| `source_url` | Selected source TSV URL | Revision-pinned URL for the original event TSV. |
| `language` | Not present | Blank. The repository card's English tag is dataset-level metadata, not a row-level language field. |

Other source fields are retained in the normalized CSV with explicit prefixes:

- `image_id`, `image_url`, and `image_path` become `source_image_id`,
  `source_image_url`, and `source_image_path`.
- Annotation columns become `source_annotation_<column>`, including
  `text_info`, `image_info`, `text_human`, `image_human`, `image_damage`, and
  their confidence fields.
- Annotation columns are for research documentation or possible external
  evaluation only. They must not be used as clustering features or relabeled
  as ocean-hazard categories.

The literal `nan` in `image_damage` and `image_damage_conf` is treated as
missing in the processed representation. The raw TSV bytes remain unchanged.
No rows are removed or deduplicated.

## Reproducible local outputs

Run the inspection and mapping once after acquisition:

```powershell
python -m scripts.inspect_crisismmd
```

The command refuses to overwrite existing derived outputs. It creates:

- `data/processed/crisismmd/crisismmd_normalized.csv`
- `data/processed/crisismmd/crisismmd_ocean_hazard_candidates.csv`
- `outputs/reports/crisismmd_event_inspection.md`
- `outputs/reports/crisismmd_ocean_hazard_candidates.md`
- `outputs/reports/crisismmd_validation.md`

The candidate CSV uses `relevance_review=pending_manual_review`. Keyword
matches are leads for human review, not confirmed classifications.
