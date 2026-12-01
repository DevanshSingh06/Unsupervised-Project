# CrisisMMD v2.0 event TSV inspection

- Repository: `QCRI/CrisisMMD`
- Dataset card: https://huggingface.co/datasets/QCRI/CrisisMMD/blob/10a5626ba112ab9c50369c473a2062bcf205d708/README.md
- Revision: `10a5626ba112ab9c50369c473a2062bcf205d708`
- Acquired at (UTC): `2026-11-18T09:35:38+00:00`
- License: CC BY-NC-SA 4.0 (https://huggingface.co/datasets/QCRI/CrisisMMD/blob/10a5626ba112ab9c50369c473a2062bcf205d708/licenses_by-nc-sa_4.0_legalcode.txt)

The selected files are event-wise, but the inspected TSVs do not contain an `event_name` column. Event names below are taken from the documented event-specific filenames. All TSV columns were loaded as strings to preserve source IDs and tokens; this is the inspection parser dtype, not a source-declared type schema.

## Event distribution

| Event (documented filename) | Rows |
| --- | ---: |
| `hurricane_harvey` | 4434 |
| `hurricane_irma` | 4504 |
| `hurricane_maria` | 4556 |
| `srilanka_floods` | 1022 |

## Per-event quality and schema

### hurricane_harvey

- File: `hurricane_harvey_final_data.tsv`
- Rows: 4434
- Columns: 15
- Duplicate tweet-ID rows after first occurrence: 442 (252 duplicate-ID groups; 3992 unique IDs)
- Exact duplicate text rows after first occurrence: 442 (252 text groups)

#### Actual columns and parser dtypes

| Column | Parser dtype | Missing values |
| --- | --- | ---: |
| `tweet_id` | `string` | 0 |
| `image_id` | `string` | 0 |
| `text_info` | `string` | 0 |
| `text_info_conf` | `string` | 0 |
| `image_info` | `string` | 0 |
| `image_info_conf` | `string` | 0 |
| `text_human` | `string` | 0 |
| `text_human_conf` | `string` | 0 |
| `image_human` | `string` | 0 |
| `image_human_conf` | `string` | 0 |
| `image_damage` | `string` | 3520 |
| `image_damage_conf` | `string` | 3520 |
| `tweet_text` | `string` | 0 |
| `image_url` | `string` | 0 |
| `image_path` | `string` | 0 |

#### Report text lengths (characters)

- Non-empty texts: 4434
- Minimum: 41; median: 119.0; mean: 115.55480378890393; maximum: 176

#### Annotation label distributions

**`text_info`**

| Value | Count |
| --- | ---: |
| "informative" | 3329 |
| "not_informative" | 1105 |

**`image_info`**

| Value | Count |
| --- | ---: |
| "informative" | 2457 |
| "not_informative" | 1977 |

**`text_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 166 |
| "infrastructure_and_utility_damage" | 377 |
| "injured_or_dead_people" | 71 |
| "missing_or_found_people" | 1 |
| "not_humanitarian" | 1105 |
| "other_relevant_information" | 1537 |
| "rescue_volunteering_or_donation_effort" | 1152 |
| "vehicle_damage" | 25 |

**`image_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 188 |
| "infrastructure_and_utility_damage" | 914 |
| "injured_or_dead_people" | 4 |
| "missing_or_found_people" | 1 |
| "not_humanitarian" | 1977 |
| "other_relevant_information" | 569 |
| "rescue_volunteering_or_donation_effort" | 666 |
| "vehicle_damage" | 115 |

**`image_damage`**

| Value | Count |
| --- | ---: |
| "dont_know_or_cant_judge" | 22 |
| "little_or_no_damage" | 116 |
| "mild_damage" | 220 |
| "severe_damage" | 556 |

#### Five distinct source-order sample texts

1. "CONGRATS ON HITTING YOIR GOAL GUYS, I'm sure the victims of Harvey will appreciate it greatly https://t.co/daPhXZvhuY"
2. "RT @ajwamood: #ajwamood : Harvey the first major hurricane to strike the #US since 2005 , causes at least 1 fatality https://t.co/RvDkebyAAC"
3. "RT @yIIeza: When we get back to SCHS after Harvey hits : https://t.co/kHMnnURUAA"
4. "Not always good when your city shows up on a severe weather map. á¼²7â›ˆá¼²A #HurricaneHarvey #ItAintOverYet https://t.co/rnuOd4zZ1o"
5. "RT @MSNBC: Side by side satellite images compare the size of Hurricane Harvey to Hurricane Katrina in 2005. https://t.co/8LemA9Ju1v"

### hurricane_irma

- File: `hurricane_irma_final_data.tsv`
- Rows: 4504
- Columns: 15
- Duplicate tweet-ID rows after first occurrence: 483 (293 duplicate-ID groups; 4021 unique IDs)
- Exact duplicate text rows after first occurrence: 483 (293 text groups)

#### Actual columns and parser dtypes

| Column | Parser dtype | Missing values |
| --- | --- | ---: |
| `tweet_id` | `string` | 0 |
| `image_id` | `string` | 0 |
| `text_info` | `string` | 0 |
| `text_info_conf` | `string` | 0 |
| `image_info` | `string` | 0 |
| `image_info_conf` | `string` | 0 |
| `text_human` | `string` | 0 |
| `text_human_conf` | `string` | 0 |
| `image_human` | `string` | 0 |
| `image_human_conf` | `string` | 0 |
| `image_damage` | `string` | 3690 |
| `image_damage_conf` | `string` | 3690 |
| `tweet_text` | `string` | 0 |
| `image_url` | `string` | 0 |
| `image_path` | `string` | 0 |

#### Report text lengths (characters)

- Non-empty texts: 4504
- Minimum: 38; median: 126.0; mean: 120.05417406749557; maximum: 154

#### Annotation label distributions

**`text_info`**

| Value | Count |
| --- | ---: |
| "informative" | 3548 |
| "not_informative" | 956 |

**`image_info`**

| Value | Count |
| --- | ---: |
| "informative" | 2208 |
| "not_informative" | 2296 |

**`text_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 100 |
| "infrastructure_and_utility_damage" | 416 |
| "injured_or_dead_people" | 62 |
| "missing_or_found_people" | 6 |
| "not_humanitarian" | 956 |
| "other_relevant_information" | 2116 |
| "rescue_volunteering_or_donation_effort" | 824 |
| "vehicle_damage" | 24 |

**`image_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 58 |
| "infrastructure_and_utility_damage" | 814 |
| "injured_or_dead_people" | 4 |
| "not_humanitarian" | 2296 |
| "other_relevant_information" | 903 |
| "rescue_volunteering_or_donation_effort" | 362 |
| "vehicle_damage" | 67 |

**`image_damage`**

| Value | Count |
| --- | ---: |
| "dont_know_or_cant_judge" | 19 |
| "little_or_no_damage" | 250 |
| "mild_damage" | 229 |
| "severe_damage" | 316 |

#### Five distinct source-order sample texts

1. "RT @MSN: Island of Barbuda 'literally under water' after Hurricane Irma https://t.co/4XRoLfTGz7 https://t.co/26F4D8W0DN"
2. "RT @Reuters: Hurricane Irma threatens luxury Trump properties https://t.co/PadMreVxLu https://t.co/hxsycD0s2V"
3. "RT @TheAnonJournal: BREAKING NEWS: Hurricane Irma now big enough to cover the entire state of Florida. #Irma2017 https://t.co/w04JkaLg3C"
4. "JUST IN: 11PM #Hurricane #Irma update. @ABC7News #weather https://t.co/MFlgIKNbYY"
5. "RT @cnnbrk: Hurricane Irma destroys \"upwards of 90%\" of Barbuda, official tells local media. https://t.co/XmwdBzxCVz https://t.co/2PJVuoE53X"

### hurricane_maria

- File: `hurricane_maria_final_data.tsv`
- Rows: 4556
- Columns: 15
- Duplicate tweet-ID rows after first occurrence: 561 (322 duplicate-ID groups; 3995 unique IDs)
- Exact duplicate text rows after first occurrence: 561 (322 text groups)

#### Actual columns and parser dtypes

| Column | Parser dtype | Missing values |
| --- | --- | ---: |
| `tweet_id` | `string` | 0 |
| `image_id` | `string` | 0 |
| `text_info` | `string` | 0 |
| `text_info_conf` | `string` | 0 |
| `image_info` | `string` | 0 |
| `image_info_conf` | `string` | 0 |
| `text_human` | `string` | 0 |
| `text_human_conf` | `string` | 0 |
| `image_human` | `string` | 0 |
| `image_human_conf` | `string` | 0 |
| `image_damage` | `string` | 3653 |
| `image_damage_conf` | `string` | 3653 |
| `tweet_text` | `string` | 0 |
| `image_url` | `string` | 0 |
| `image_path` | `string` | 0 |

#### Report text lengths (characters)

- Non-empty texts: 4556
- Minimum: 44; median: 122.0; mean: 117.98244073748903; maximum: 179

#### Annotation label distributions

**`text_info`**

| Value | Count |
| --- | ---: |
| "informative" | 2843 |
| "not_informative" | 1713 |

**`image_info`**

| Value | Count |
| --- | ---: |
| "informative" | 2231 |
| "not_informative" | 2325 |

**`text_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 89 |
| "infrastructure_and_utility_damage" | 290 |
| "injured_or_dead_people" | 34 |
| "missing_or_found_people" | 9 |
| "not_humanitarian" | 1713 |
| "other_relevant_information" | 1382 |
| "rescue_volunteering_or_donation_effort" | 1031 |
| "vehicle_damage" | 8 |

**`image_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 138 |
| "infrastructure_and_utility_damage" | 900 |
| "injured_or_dead_people" | 15 |
| "missing_or_found_people" | 5 |
| "not_humanitarian" | 2325 |
| "other_relevant_information" | 711 |
| "rescue_volunteering_or_donation_effort" | 439 |
| "vehicle_damage" | 23 |

**`image_damage`**

| Value | Count |
| --- | ---: |
| "dont_know_or_cant_judge" | 41 |
| "little_or_no_damage" | 80 |
| "mild_damage" | 273 |
| "severe_damage" | 509 |

#### Five distinct source-order sample texts

1. "Puerto Rico Olympic Gold Medalist Monica Puig Delivers Supplies, Support to Island https://t.co/oyskOpzylq https://t.co/QC9V1sCpGA"
2. "After a hurricane, there are still dangers, sometimes inside your own refrigerator. @USDAFoodSafety tips- #Maria https://t.co/1gYBGRtX6p"
3. "Inside @ASPCA Emergency Shelter for ὃEὃE animal victims of #HurricaneMaria https://t.co/41rhAyqX0x https://t.co/xjJhaSdAjV #cats #dogs #family"
4. "Postal Service Asks Employees to Volunteer to Relocate to Puerto Rico https://t.co/rHUCr0occ8 https://t.co/BkR1k760ey"
5. "Hurricane Maria hits Puerto Rico after slamming Dominica https://t.co/vSayZNlbPs https://t.co/Sa5FiNnFqU"

### srilanka_floods

- File: `srilanka_floods_final_data.tsv`
- Rows: 1022
- Columns: 15
- Duplicate tweet-ID rows after first occurrence: 192 (99 duplicate-ID groups; 830 unique IDs)
- Exact duplicate text rows after first occurrence: 192 (99 text groups)

#### Actual columns and parser dtypes

| Column | Parser dtype | Missing values |
| --- | --- | ---: |
| `tweet_id` | `string` | 0 |
| `image_id` | `string` | 0 |
| `text_info` | `string` | 0 |
| `text_info_conf` | `string` | 0 |
| `image_info` | `string` | 0 |
| `image_info_conf` | `string` | 0 |
| `text_human` | `string` | 0 |
| `text_human_conf` | `string` | 0 |
| `image_human` | `string` | 0 |
| `image_human_conf` | `string` | 0 |
| `image_damage` | `string` | 926 |
| `image_damage_conf` | `string` | 926 |
| `tweet_text` | `string` | 0 |
| `image_url` | `string` | 0 |
| `image_path` | `string` | 0 |

#### Report text lengths (characters)

- Non-empty texts: 1022
- Minimum: 38; median: 113.0; mean: 108.7133072407045; maximum: 156

#### Annotation label distributions

**`text_info`**

| Value | Count |
| --- | ---: |
| "informative" | 367 |
| "not_informative" | 655 |

**`image_info`**

| Value | Count |
| --- | ---: |
| "informative" | 252 |
| "not_informative" | 770 |

**`text_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 14 |
| "infrastructure_and_utility_damage" | 46 |
| "injured_or_dead_people" | 24 |
| "missing_or_found_people" | 6 |
| "not_humanitarian" | 655 |
| "other_relevant_information" | 107 |
| "rescue_volunteering_or_donation_effort" | 170 |

**`image_human`**

| Value | Count |
| --- | ---: |
| "affected_individuals" | 50 |
| "infrastructure_and_utility_damage" | 96 |
| "injured_or_dead_people" | 1 |
| "not_humanitarian" | 770 |
| "other_relevant_information" | 31 |
| "rescue_volunteering_or_donation_effort" | 69 |
| "vehicle_damage" | 5 |

**`image_damage`**

| Value | Count |
| --- | ---: |
| "dont_know_or_cant_judge" | 1 |
| "little_or_no_damage" | 5 |
| "mild_damage" | 30 |
| "severe_damage" | 60 |

#### Five distinct source-order sample texts

1. "RT @irane_Azad: #Iran #News #Us Foreign aid arrives in as Sri Lanka flood toll exceeds 200 https://t.co/9yRvhLhNSC https://t.co/6nVBpaKa92"
2. "#FloodSL They still need our help #Flood2017 #srilanka #FloodReliefLKA photo courtesy :Shehan Gunasekara https://t.co/SBh8rLpnhl"
3. "RT @IndiaToday: Death toll from Sri Lanka's worst flood since 2003 rises to 151 https://t.co/vL9JK5Vn2e https://t.co/T66G2Jidba"
4. "open our hands for them along with prayer. https://t.co/6biZvLkkNl https://t.co/ehvVVfziDv"
5. "#FloodSL Response: State vs. Private https://t.co/k1Dwek30kD https://t.co/zPhSej19pk"

## Interpretation notes

- Source annotations include informativeness, humanitarian categories, and image damage. They are not ocean-hazard labels and are retained only as source annotation metadata.
- Duplicate tweet IDs/texts are reported but not removed. The files contain multiple rows per tweet ID, consistent with multiple associated image records; the normalized output preserves every TSV row.
- The `image_damage` and `image_damage_conf` fields use the literal `nan` token for missing annotation values; these are counted as missing in reports and mapped to blank processed metadata. Raw TSV bytes remain unchanged.
