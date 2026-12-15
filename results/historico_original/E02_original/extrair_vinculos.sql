SET default_transaction_read_only = on;
WITH records AS (
  SELECT gwk_id, 'reach_v1'::text AS source_table, first_published_on AS published_on FROM registry.reach_v1
  UNION ALL
  SELECT gwk_id, 'public_incidents'::text AS source_table, published_on FROM registry.public_incidents
), mapped AS (
  SELECT oc.company_ref, r.source_table, r.published_on
  FROM records r JOIN registry.observed_companies oc USING (gwk_id)
)
SELECT company_ref,
       count(*) FILTER (WHERE source_table='reach_v1'),
       count(*) FILTER (WHERE source_table='public_incidents'),
       count(*) FILTER (WHERE published_on IS NULL),
       min(published_on), max(published_on)
FROM mapped GROUP BY company_ref ORDER BY company_ref;
