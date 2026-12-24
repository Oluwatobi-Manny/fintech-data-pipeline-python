SELECT
    wallet_id,
    asset,
    (
    COALESCE(SUM(amount_minor) FILTER (WHERE LOWER(type) = 'deposit'), 0)
    - COALESCE(SUM(amount_minor) FILTER (WHERE LOWER(type) = 'withdrawal'), 0)
    )::BIGINT AS balance_minor
FROM transactions
WHERE status = 'completed'
    AND wallet_id IS DISTINCT FROM 'EXTERNAL'
GROUP BY wallet_id, asset
ORDER BY wallet_id, asset;