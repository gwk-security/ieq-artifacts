-- Observed link-patterns among existing Sentinela matches; no data collection or matching rerun.
-- Keep HIBP as a semantically distinct third source. Matching is the frozen `casamentos.parquet` output.
WITH matches AS (
  SELECT DISTINCT slug, fonte, via
  FROM read_parquet('<local-path>')
  WHERE data_publicacao BETWEEN DATE '2021-09-01' AND DATE '2026-12-11'
    AND empresas_no_dominio = 1
    AND (via IN ('dominio_titulo','dominio_descricao','nome','rotulo_dominio','nome_prefixo') OR fonte='hibp')
), flags AS (
  SELECT slug,
    bool_or(fonte IN ('ransomlook','ransomwatch')) AS extorsao,
    bool_or(fonte IN ('ca_ag','wa_ag','vt_ag','tx_ag','de_ag')) AS oficial,
    bool_or(fonte='hibp' AND via='hibp') AS hibp
  FROM matches GROUP BY slug
)
SELECT extorsao, oficial, hibp, count(*) AS empresas
FROM flags
GROUP BY ALL
ORDER BY extorsao DESC, oficial DESC, hibp DESC;
