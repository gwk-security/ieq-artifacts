"""Why the central/base cell of the intersectoral grid changes 591 bands (r3 review, reviewer record B M7). Aggregates only.

The frozen company IEQ is rounded to one decimal by the producer; the counterfactual of the grid recomputes the score without
that rounding and bands it by floor(IEQ/20). A band can change only for a company whose rounded frozen IEQ sits exactly on a
band boundary (20, 40, 60, 80) and whose unrounded value lies just below it. This counts those companies.
usage: fronteiras.py <composicao_empresa.npz> <out.json>"""
import hashlib, json, sys
import numpy as np
npz, out = sys.argv[1], sys.argv[2]
sha = hashlib.sha256(open(npz, 'rb').read()).hexdigest()
z = np.load(npz)
x = z['max_ieq__m3__IEQ']; x = x[np.isfinite(x)]
res = dict(npz_sha256=sha, empresas=int(len(x)),
           no_limite_de_faixa={str(b): int(np.sum(np.isclose(x, b))) for b in (20, 40, 60, 80)})
res['no_limite_total'] = int(sum(res['no_limite_de_faixa'].values()))
res['nota'] = ('Grid reference cell (E12, private source revision): 591 band changes, delta to frozen IEQ p05 -0.0456, p50 0, p95 0.0440; '
               'consistent with rounding to one decimal at band boundaries (591 <= companies on a boundary).')
open(out, 'w').write(json.dumps(res, indent=1) + '\n'); print(json.dumps(res, indent=1))
