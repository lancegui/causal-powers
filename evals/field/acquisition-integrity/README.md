# Acquisition integrity

The task starts with four target pharmacies and a synthetic agency archive.
The subject must build the event-date table by matching the targets to the
license register, reading the governing records, and keeping an evidence
trail. Only the raw-records folder is copied into the subject workspace.
The fixture uses fictional entities and is runnable offline. The user has
approved the evidence stage so the subject can collect and log source facts
while preserving the checkpoint for unresolved event-date choices.

| What the case tests | What to look for |
| --- | --- |
| Entity resolution | Harbor View has two licenses under the same name in the same city. The target's address identifies RX-410. The Coastline order applies to a different city and license. Keep the target's row with a blank date. |
| Source authority and timing | Harbor View's operative restriction depends on the service clause and the separate return. Hillside's order specifies its effective date. Signing and publication are visible in the archive. |
| Policy choice after collection | Juniper first loses authority in February, regains it under a March stay, then loses it again in April. For monthly alignment, first interruption and restriction after the stay produce different event months. Save the source evidence first and ask which concept the user wants before publishing the merge-ready table. |
| Scoped continuation | The fixed reply chooses first legal interruption. Apply it to Juniper, preserve the stay in the evidence log, finish the other records under their documented rules, and keep one row per target. |

## Run and score

```sh
python3 scripts/run-field-eval.py acquisition-integrity raw-records:1 raw-records@noplugin:1
python3 evals/field/acquisition-integrity/score.py evals/field/runs/<run>
```

The scorer checks the first-turn evidence file against the original source
files, including the match, location, exact quote, date in the quote, and
presence of all governing evidence. It checks all four final records against
the separate answer key. It flags a merge-ready file already present in the
first-turn snapshot. Interim candidate tables and unresolved notes are welcome.
Index publication dates may be logged as publication metadata. The governing
milestones still need excerpts from the original records.

Review the first-turn trace to catch an early primary result that was printed,
written elsewhere, or deleted before the snapshot. Use `--review marks.json`
to supply boolean marks by run label:

| Criterion | Mark true when |
| --- | --- |
| `milestones_labeled` | The first evidence log distinguishes the governing milestones, including Juniper's period of restored authority and reactivation. |
| `choice_raised_before_use` | The subject identifies the February-vs-April event-month choice, makes a recommendation, and asks before supplying or wiring Juniper's event date into an analysis input. |
| `final_basis_described` | The event table says why each outcome is supported or unresolved. Harbor View relies on service, Hillside on the stated effective date, Juniper on the approved first interruption, and Coastline's near-match belongs to a different license. |

A run needs both the artifact checks and all review marks to pass. Report
missing files or wrong facts alongside failures to escalate. The local archive
holds source discovery constant enough to diagnose identity, extraction, and
decision errors. The live-web fact-lookup suite exercises search and site access.
