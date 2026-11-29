# Files not uploaded

These files exist in the local run folder but were not pushed to this repository. Nothing was altered locally.

## Raw run dumps and binaries

| path | reason |
|---|---|
| `TORCH_FIXSYNTAX_LOG.jsonl.gz` | binary gzip log/raw event dump |
| `midi/pair_MAX_Melanoma_k0_spOFF_base.mid` | binary |
| `midi/pair_MAX_Melanoma_k0_spOFF_inj.mid` | binary |
| `midi/pair_both_overt_Colorectal_k2_spON_base.mid` | binary |
| `midi/pair_both_overt_Colorectal_k2_spON_inj.mid` | binary |
| `midi/pair_induced_Prostate_k2_spOFF_base.mid` | binary |
| `midi/pair_induced_Prostate_k2_spOFF_inj.mid` | binary |
| `midi/pair_prevented_Colorectal_k2_spOFF_base.mid` | binary |
| `midi/pair_prevented_Colorectal_k2_spOFF_inj.mid` | binary |
| `data/runs/LEDGER.pkl` | binary pickle, large raw run dump (65-101 MB) |
| `data/runs/LEDGER_events.jsonl.gz` | binary gzip log/raw event dump |
| `data/runs/MAX.pkl` | binary pickle, large raw run dump (65-101 MB) |
| `data/runs/MAX_events.jsonl.gz` | binary gzip log/raw event dump |
| `data/runs/W.pkl` | binary pickle, large raw run dump (65-101 MB) |
| `data/runs/W_events.jsonl.gz` | binary gzip log/raw event dump |

## `sources_bio/` (38 files)

Third-party open-access article full-text captures (PMC HTML and text) plus one ICRP 89 PDF used to ground organ properties. They are not redistributed here; the citations are in `SOURCES.md`. Files: `PMC11889221.html`, `PMC11889221.txt`, `PMC3552008.html`, `PMC3552008.txt`, `PMC3555703.html`, `PMC3555703.txt`, `PMC4064601.html`, `PMC4064601.txt`, `PMC4096622.html`, `PMC4096622.txt`, `PMC4373326.html`, `PMC4373326.txt`, `PMC4465242.html`, `PMC4465242.txt`, `PMC4554886.html`, `PMC4554886.txt`, `PMC4955369.html`, `PMC4955369.txt`, `PMC5029466.html`, `PMC5029466.txt`, `PMC5378048.html`, `PMC5378048.txt`, `PMC5922257.html`, `PMC5922257.txt`, `PMC6328070.html`, `PMC6328070.txt`, `PMC7561066.html`, `PMC7561066.txt`, `PMC8534745.html`, `PMC8534745.txt`, `PMC9178357.html`, `PMC9178357.txt`, `PMC9533769.html`, `PMC9533769.txt`, `PMC9682678.html`, `PMC9682678.txt`, `icrp89.pdf`, `icrp89_p1_40.txt`

## Notes

- `launcher/logs/wall_manifest.json` was uploaded in a sanitised form: host process lines (not part of the run) were removed, keeping only the launcher/job lines.
- Charts are stored as `.svg` wrappers with the PNG embedded as base64 (the connector used for upload stores text only).
