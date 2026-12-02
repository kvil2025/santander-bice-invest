-- ============================================================================
-- AUREA CAPITAL — Santander & BICE Collective Intelligence Schema (Supabase)
-- Privacidad: 100% anónimo (NO almacena API keys, RUT, emails ni montos personales)
-- ============================================================================

-- 1. Libro Colectivo de Predicciones Mensuales y Auditoría de Asertividad
CREATE TABLE IF NOT EXISTS public.predictions_ledger (
    id TEXT PRIMARY KEY,
    ticker TEXT NOT NULL,
    name TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'CLP',
    created_date DATE NOT NULL,
    target_date DATE NOT NULL,
    horizon_days INTEGER NOT NULL DEFAULT 30,
    start_price DOUBLE PRECISION NOT NULL,
    target_price DOUBLE PRECISION NOT NULL,
    expected_return_pct DOUBLE PRECISION NOT NULL,
    range_low DOUBLE PRECISION,
    range_high DOUBLE PRECISION,
    direction TEXT NOT NULL CHECK (direction IN ('ALCISTA', 'NEUTRAL', 'BAJISTA')),
    confidence_pct INTEGER,
    thesis TEXT,
    engine TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'quant', -- 'gemini' | 'claude' | 'openai' | 'quant'
    is_backtest BOOLEAN NOT NULL DEFAULT FALSE,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'verified')),
    final_price DOUBLE PRECISION,
    actual_return_pct DOUBLE PRECISION,
    direction_hit BOOLEAN,
    in_band BOOLEAN,
    error_mape_pct DOUBLE PRECISION,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_predictions_ticker ON public.predictions_ledger (ticker);
CREATE INDEX IF NOT EXISTS idx_predictions_status_target ON public.predictions_ledger (status, target_date);
CREATE INDEX IF NOT EXISTS idx_predictions_provider ON public.predictions_ledger (provider);

-- 2. Pulso Anónimo de Interés del Mercado (qué acciones y fondos buscan los usuarios)
CREATE TABLE IF NOT EXISTS public.market_interest_events (
    id BIGSERIAL PRIMARY KEY,
    event_type TEXT NOT NULL,     -- 'stock_view' | 'wallstreet_analysis' | 'fund_eval' | 'chat_query' | 'prediction'
    subject_type TEXT NOT NULL,   -- 'stock' | 'fund' | 'macro'
    subject_id TEXT NOT NULL,     -- ticker (ej. BSANTANDER.SN) o RUN CMF (ej. 8385-2)
    subject_name TEXT,
    bank TEXT,                    -- 'Santander' | 'BICE' | 'IPSA' | 'Global'
    topic TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_interest_created ON public.market_interest_events (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interest_subject ON public.market_interest_events (subject_type, subject_id);

-- 3. Vista: Ranking de Asertividad Real por Motor / Proveedor de IA
CREATE OR REPLACE VIEW public.v_model_accuracy_ranking AS
SELECT
    provider,
    engine,
    COUNT(*)::INT AS total_predictions,
    COUNT(*) FILTER (WHERE status = 'verified')::INT AS verified_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE status = 'verified' AND direction_hit = TRUE)
        / NULLIF(COUNT(*) FILTER (WHERE status = 'verified'), 0),
        1
    ) AS directional_hit_rate_pct,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE status = 'verified' AND in_band = TRUE)
        / NULLIF(COUNT(*) FILTER (WHERE status = 'verified'), 0),
        1
    ) AS in_band_rate_pct,
    ROUND(AVG(error_mape_pct) FILTER (WHERE status = 'verified')::NUMERIC, 2) AS avg_mape_pct,
    ROUND(AVG(expected_return_pct - actual_return_pct) FILTER (WHERE status = 'verified')::NUMERIC, 2) AS avg_bias_pct
FROM public.predictions_ledger
GROUP BY provider, engine
ORDER BY directional_hit_rate_pct DESC NULLS LAST, verified_count DESC;

-- 4. Vista: Calibración Histórica por Ticker (alimenta el feedback loop de nuevas predicciones)
CREATE OR REPLACE VIEW public.v_ticker_calibration AS
SELECT
    ticker,
    MAX(name) AS name,
    COUNT(*)::INT AS total_predictions,
    COUNT(*) FILTER (WHERE status = 'verified')::INT AS verified_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE status = 'verified' AND direction_hit = TRUE)
        / NULLIF(COUNT(*) FILTER (WHERE status = 'verified'), 0),
        1
    ) AS hit_rate_pct,
    ROUND(AVG(error_mape_pct) FILTER (WHERE status = 'verified')::NUMERIC, 2) AS avg_mape_pct,
    ROUND(AVG(expected_return_pct - actual_return_pct) FILTER (WHERE status = 'verified')::NUMERIC, 2) AS avg_bias_pct,
    MAX(verified_at) AS last_verified_at
FROM public.predictions_ledger
GROUP BY ticker
ORDER BY verified_count DESC, total_predictions DESC;

-- 5. Vista: Top Acciones y Fondos Mutuos más Consultados (últimos 30 días)
CREATE OR REPLACE VIEW public.v_trending_interests AS
SELECT
    subject_type,
    subject_id,
    MAX(subject_name) AS subject_name,
    MAX(bank) AS bank,
    COUNT(*)::INT AS hits_30d,
    MAX(created_at) AS last_seen_at
FROM public.market_interest_events
WHERE created_at >= NOW() - INTERVAL '30 days'
GROUP BY subject_type, subject_id
ORDER BY hits_30d DESC, last_seen_at DESC;

-- 6. Seguridad: Row Level Security (Deny-by-default para anon; solo backend service_role opera)
ALTER TABLE public.predictions_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.market_interest_events ENABLE ROW LEVEL SECURITY;

-- Sin políticas permisivas para anon/authenticated => acceso directo bloqueado;
-- el backend FastAPI en Vercel usa SUPABASE_SERVICE_ROLE_KEY (bypass controlado en servidor).
