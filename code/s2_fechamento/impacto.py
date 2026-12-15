"""Impact check (no GPU): E of every host with the frozen M3, V from the registry KEX state (book ch. 8 rule,
connection timeout strict = unmeasured), company x = max over hosts with V of V*sqrt(E); saturation vs number of hosts.
Old-rule reference: production Sobol E on the elected host (R = max(V,E))."""
import io, json, sys
import numpy as np, pyarrow as pa, pyarrow.csv as pc, yaml
sys.path.insert(0, "<local-path>"); sys.path.insert(0, "<local-path>")
import ML_postgres as M
op = M.opcoes_conexao(None)
fz = json.load(open("<local-path>"))
nomes = fz["sinais"]; k = len(nomes)
defs = dict(M._linhas(M.copiar("SELECT internal_name, signal_id FROM registry.signal_definitions", op)))
sid, ordem = M._linhas(M.copiar("SELECT set_id, signal_ids FROM registry.signal_value_sets WHERE completed_at IS NOT NULL ORDER BY set_id DESC LIMIT 1", op))[0]
ordem = ordem.strip("{}").split(",")
pos = [ordem.index(defs[n]) + 1 for n in nomes]
v = ",".join(f'"values"[{p}]' for p in pos); r = ",".join(f"read[{p}]" for p in pos)
def ler(sql, cols, tipos):
    d = M.copiar(sql, op)
    return pc.read_csv(io.BytesIO(d), read_options=pc.ReadOptions(column_names=cols),
                       parse_options=pc.ParseOptions(delimiter="\x02", quote_char=False),
                       convert_options=pc.ConvertOptions(column_types=tipos, true_values=["t"], false_values=["f"], null_values=[""]))
cols = ["ref", "host"] + [f"v{i}" for i in range(k)] + [f"r{i}" for i in range(k)]
t = ler(f"SELECT company_ref, host, {v}, {r} FROM registry.signal_values WHERE set_id = {sid}", cols,
        {"ref": pa.int64(), "host": pa.string(), **{f"v{i}": pa.float64() for i in range(k)}, **{f"r{i}": pa.bool_() for i in range(k)}})
ref = t.column("ref").to_numpy(); host = t.column("host").to_pylist()
X = np.column_stack([t.column(f"v{i}").to_numpy(zero_copy_only=False) for i in range(k)])
O = np.column_stack([t.column(f"r{i}").to_numpy(zero_copy_only=False) for i in range(k)]) & np.isfinite(X)
del t
# M3 standardised design -> S, then book ch.5 scale E = clamp((S-L)/(U-L), 0.05, 1)
mu, esc, th = np.array(fz["media_fatia"]), np.array(fz["escala_fatia"]), np.array(fz["theta_padronizado"])
gr = [[nomes.index(n) for n in g] for g in fz["grupos_leitura"]]
c = th[:k] / esc[:k]
S = (np.where(O, X - mu, 0.0) * c).sum(1)
L = U = 0.0
for gi, js in enumerate(gr):
    ind = th[k + gi] / esc[k + gi]
    S += (~O[:, js[0]]) * ind
    a = sum(min(c[j] * (0 - mu[j]), c[j] * (1 - mu[j])) for j in js); b = sum(max(c[j] * (0 - mu[j]), c[j] * (1 - mu[j])) for j in js)
    L += min(a, ind); U += max(b, ind)
E = np.clip((S - L) / (U - L), 0.05, 1.0)
# old E: production Sobol weighted sum over read signals
w = yaml.safe_load(open("<local-path>"))["signals_v2"]
E_old = (np.where(O, X, 0.0) * np.array([w[n]["weight"] for n in nomes])).sum(1) / np.array([w[n]["weight"] for n in nomes]).sum()
del X, O
# V from the registry
kq = """SELECT t.company_ref, t.host,
  max(CASE WHEN o.operation='tls_kex:443' AND o.state='value' THEN (CASE WHEN o.value->>'group'='X25519MLKEM768' THEN 2 ELSE 1 END) END),
  max(CASE WHEN o.operation='tcp_connect:443' AND o.value->>'status' IN ('refused','unreachable') THEN 1 END)
 FROM registry.observations o JOIN registry.targets t USING (target_id)
 WHERE o.superseded_at IS NULL AND o.operation IN ('tls_kex:443','tcp_connect:443') GROUP BY 1,2"""
kt = ler(kq, ["ref", "host", "kex", "fechada"], {"ref": pa.int64(), "host": pa.string(), "kex": pa.float64(), "fechada": pa.float64()})
kd = {(a, h): (kx, f) for a, h, kx, f in zip(kt.column("ref").to_pylist(), kt.column("host").to_pylist(), kt.column("kex").to_pylist(), kt.column("fechada").to_pylist())}
del kt
V = np.full(len(ref), np.nan)
for i, (a, h) in enumerate(zip(ref.tolist(), host)):
    kx, f = kd.get((a, h), (None, None))
    if kx == 2: V[i] = 0.35
    elif kx == 1 or f == 1: V[i] = 1.0
ids, comp = np.unique(ref, return_inverse=True); N = len(ids)
nh = np.bincount(comp, minlength=N)
tem = ~np.isnan(V)
x = np.where(tem, V * np.sqrt(E), -1.0)
xc = np.full(N, -1.0); np.maximum.at(xc, comp, x)
Ec = np.full(N, -1.0); np.maximum.at(Ec, comp, E)
# old rule: elected host by R = max(V, E_old) among hosts with V; company x_old = V*sqrt(E_old) of that host
R = np.where(tem, np.maximum(V, E_old), -1.0)
Rc = np.full(N, -1.0); np.maximum.at(Rc, comp, R)
eleito = tem & (R == Rc[comp])
xo = np.where(eleito, V * np.sqrt(np.maximum(E_old, 0.05)), -1.0)
xoc = np.full(N, -1.0); np.maximum.at(xoc, comp, xo)
ok = xc >= 0
out = {"empresas": int(N), "empresas_com_V": int(ok.sum()), "hosts": int(len(ref)), "hosts_com_V": int(tem.sum()),
       "hosts_V_035": int((V == 0.35).sum()),
       "E_host_quantis": np.percentile(E, [1, 10, 50, 90, 99]).round(3).tolist(),
       "x_empresa_novo_quantis": np.percentile(xc[ok], [1, 10, 25, 50, 75, 90, 99]).round(3).tolist(),
       "x_empresa_antigo_quantis": np.percentile(xoc[ok], [1, 10, 25, 50, 75, 90, 99]).round(3).tolist(),
       "frac_x_novo_ge_0_95": float((xc[ok] >= 0.95).mean()), "frac_x_novo_eq_1": float((xc[ok] >= 0.999).mean()),
       "frac_x_antigo_ge_0_95": float((xoc[ok] >= 0.95).mean()),
       "valores_distintos_x_novo_3casas": int(len(np.unique(xc[ok].round(3)))),
       "por_n_hosts": {}}
for lo, hi in ((1, 1), (2, 5), (6, 20), (21, 100), (101, 1000), (1001, 10**9)):
    m = ok & (nh >= lo) & (nh <= hi)
    if m.sum():
        out["por_n_hosts"][f"{lo}-{hi}"] = {"empresas": int(m.sum()), "x_novo_mediana": float(np.median(xc[m])), "x_novo_p90": float(np.percentile(xc[m], 90)),
            "frac_x_novo_ge_0_95": float((xc[m] >= 0.95).mean()), "x_antigo_mediana": float(np.median(xoc[m])), "E_max_mediana": float(np.median(Ec[m]))}
json.dump(out, open("<local-path>", "w"), indent=1)
print(json.dumps(out, indent=1))
