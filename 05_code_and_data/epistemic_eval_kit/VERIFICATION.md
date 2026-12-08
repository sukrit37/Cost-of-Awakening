# Verification

Offline checks completed on 14 October 2026.

- Dataset validation: 64 base episodes, 88 response turns, 16 pilot episodes.
- Prepared manifest: 96 pilot episodes, 132 planned model calls; no model calls made.
- Six unittest checks passed: manifest/answer-key separation; perfect fixture plus missing-record handling; invalid response schema; registry-vs-support citation scoring; sequential context/isolation/resume; failed-call handling without logging exception text.
- No live provider adapter is bundled or tested; no API experiment or paid run was performed.
- Fixture outputs used only in temporary tests; no synthetic results are shipped as research evidence.
- Scientific validity, rater reliability, and real-model performance remain untested.
