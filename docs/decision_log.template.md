# Decision log

Each choice was committed to Git before the labels were used to score it. `unlock_labels` in `beans/common.py` refuses to load labels until the choices for Parts A, B, D and E are all committed. The first scores for Parts B, D and E were committed in {{ score_commit }}.

| Part | Choice | Evidence | Committed |
|---|---|---|---|
{% for p in 'abde' %}
| {{ p|upper }} | {{ dec[p].choice }} | {{ dec[p].evidence }} | {{ commits[p] }}, before labels |
{% endfor %}
| F | {{ dec.f.choice }} Predicted harder variety: Sira. | {{ dec.f.evidence }} | {{ commits.f }}, before any Part F result ({{ f_commit }}) |
| G | Logistic regression with default regularisation on the Part A representation; 20 seeds. | Fixed in the script before its first run. Same classifier for every strategy, as the handout requires. | First run together with the B, D and E scores |

**Notes**

- {{ dec.b.note }}
- {{ dec.e.note }}
- {{ dec.b.preregistered_diagnostic }}
- {{ dec.d.noise_policy }}
- The BIC and AIC check beyond 15 components was added after scoring. It uses no labels and changed no choice.
- No committed choice was changed after its score was seen.
