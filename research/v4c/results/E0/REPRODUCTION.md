# E0 no-fit reproduction

Date: 2026-12-30. E0 uses exact V4fix PR head `c359c31559994da42b400b2b0e9afc6de024addc`, no training. Research checkout: `2dddd0cfcc95f2c3ef1199c11b90dc2d0b1cc994`. Committed/local protocol SHA256 `42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12`.

On separate clean detached checkouts (RUNTIME path denotes the exact V4fix checkout):

    PYTHONDONTWRITEBYTECODE=1 python -m unittest research.v4c.src.test_train
    PYTHONDONTWRITEBYTECODE=1 python -m research.v4c.src.train --experiment E0 --stage baseline \
      --protocol-sha 42975a1329a0190bcad4f7f071547e06fcd2c6e0af8b93b80f6cae15a5005b12 \
      --protocol-commit 2dddd0cfcc95f2c3ef1199c11b90dc2d0b1cc994 \
      --runtime-root "$RUNTIME" --runtime-commit c359c31559994da42b400b2b0e9afc6de024addc \
      --output research/v4c/results/E0

- Exit 0, 4/4 static runner tests passed.
- Baseline command exit 0, status completed. Identical second invocation exit 0, status verified_cached.
- baseline.json 431 bytes, SHA256 dc27615d5a9b4e20c60f23848ec2a0ce8e77c2a1b2a8a8a06239683cae97faf0.
- manifest.json 845 bytes, SHA256 53a857240cadfa280a373080a065940f5aafc126a964657e0a5611e3680a2f22.
- Original V4 model/background hashes and thresholds expense=.55/purchase=.70 unchanged. No model fitting, raw human data read, validation scoring, or HTTP evaluation performed by this runner. A5 evaluates actual E0 HTTP separately; these files are identity/reproducibility proof only.
