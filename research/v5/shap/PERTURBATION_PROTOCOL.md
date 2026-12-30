# V4 perturbation audit (before running)

No fit or hyperparameter choice, no held-out/locked test access; these are
new model-authored fictional development pairs, 50 each type. V5 needs
a separate run after G1. Hypotheses:
- Deleting the one token linked to the largest positive original
  interventional SHAP margin attribution lowers the original winner-vs-
  runner margin more than a random one-token deletion.
- Replacing only product or amount should keep intent and margin more
  stable than altering negation or time. Test rather than assume.

Generate 10 authored grammatical templates x 5 fictitious products;
for each base construct distinct item-only, price-only and negation pairs.
Time pairs use directed past/future cues with otherwise fixed sentence.
Each input is tiny fiction; no real history is included. Fixed templates,
not independent language families; inferential intervals are descriptive.
No cases discarded or tuned after inspecting results.

The ranking does not select by observed margin drop. For every
single-token deletion, determine which feature coordinates active in the
original vector disappear entirely. Sum their original signed SHAP
contributions to the original winning class vs runner-up. Choose largest
sum (ties choose earliest). Compare actual raw-margin drop after deletion
to mean drop across all *other* one-token deletions, i.e. exact uniform
control expectation. No score from perturbed text is used when selecting.
Renormalization and overlapping regex/character/word groups may introduce
new features, so the result may contradict the ranking. Text deletion can
create unnatural phrasing. This is an operational perturbation check, not
causal attribution or proof the model is right.

Pair target/foil always fixed to the original raw top two. Record raw
argmax, final extractor labels, absolute raw-margin difference, and L1
difference in signed block-family contributions. For each negation/time
pair also record raw and final label-change indicators. Report counts,
means and descriptive paired 95% normal interval (n=50); do not claim
semantic robustness from synthetic templates or from exact reconstruction.

Source: Lundberg & Lee (2017), [A Unified Approach to Interpreting Model Predictions](https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html).
SHAP is an additive decomposition; the attribution masking procedure
does not assume independence of regex/lexical coordinates in actual user
data. No model weights, rules or production app change in this experiment.
