-- Restricted intermediate. Run with psql -XqAt -v ON_ERROR_STOP=1.
SET default_transaction_read_only = on;
WITH p AS (
    SELECT gwk_id, count(*) AS n, count(*) FILTER (WHERE published_on IS NULL) AS undated,
           min(published_on) AS earliest, max(published_on) AS latest,
           string_agg(DISTINCT source, ',' ORDER BY source) AS sources,
           bool_or(source IN ('ca_ag','de_ag','tx_ag','vt_ag','wa_ag')
                   AND match_via = 'dominio_titulo') AS state_domain
    FROM registry.public_incidents GROUP BY gwk_id
)
SELECT company_ref, gwk_id, (r.gwk_id IS NOT NULL)::int,
       coalesce(p.n, 0), coalesce(p.undated, 0)
         + (r.gwk_id IS NOT NULL AND r.first_published_on IS NULL)::int,
       least(p.earliest, r.first_published_on), greatest(p.latest, r.first_published_on),
       p.sources, coalesce(p.state_domain, false)::int
FROM registry.observed_companies
FULL JOIN p USING (gwk_id)
FULL JOIN registry.reach_v1 r USING (gwk_id)
ORDER BY company_ref;
