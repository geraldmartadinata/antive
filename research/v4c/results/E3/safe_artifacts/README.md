# V4c E3 safe export (rejected development model)

This archive is for reproducibility only, not a deployed or release-ready model. Exact three names: `background_v4c.json`, `manifest.json`, `model_v4c.json`. No text datasets, validation IDs, per-row predictions, credentials, receipts or logs. Independently reviewed A6: strict threshold-only diff and archive 14/14, all 36,870 recorded vocabulary keys unchanged relative to E1, zero new patterns identified; no claim scanning detects any conceivable personal data.

- ZIP byte size: 1400785
- ZIP SHA-256: `a90fe78acbb0747c20b3058903c66f2c87d96ebe8ee7dfd80b3b4201fad4bdef`
- Git blob: `5efeca2b9ee85d7979fcf349f209690e65d3e2fe`
- Model SHA: `b3e330a76f92680829e4d4a6c521317eda5285f1cc848bbdca843cf87bf9ef69`
- Background SHA: `7c258b7375b72a917870d08e47b480d5bf8b908d9922c4a39c1062b5c63881d3`
- Training manifest SHA: `7ac3484fa293af6aa3a03a885370e61818fb801faae3961003044d32a7db10f9`
- Selection full report SHA: `075ec56be7764d37e41396c0281e31ad35c2576108f75d414edead5212388aaa`; gzip SHA `ba50512947b043170268ff7d235c108a221e5d35278243adacbf6149de9f29fd`

Extract only in an isolated local candidate directory after verifying the ZIP SHA, require exact member names and verify all member hashes against [archive manifest](archive_manifest.json); do not replace production. Recreate using [E3 export script](../../../export_e3.py) and original E1 exact [safe artifacts](../../E1/safe_artifacts/final-safe.zip) with verified SHA and [selection proof](../selection.json.gz). See [E3 assessment](../README.md).

Deployment is rejected due to recall and false-expense gates. No fifth experiment; no training or deployment.
