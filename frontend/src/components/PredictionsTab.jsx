import React, { useState, useEffect, useCallback } from 'react'
import {
  Target,
  RefreshCw,
  CheckCircle2,
  XCircle,
  Clock,
  Sparkles,
  History,
  Trash2,
  Download,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts'
import {
  api,
  fmtPrice,
  fmtPct,
  getLocalPredictions,
  saveLocalPredictions,
} from '../api'

const MONTHLY_PACK = ['BSANTANDER.SN', 'BICE.SN', 'CHILE.SN', 'BCI.SN', 'SQM-B.SN']

export default function PredictionsTab({ aiConfig, onOpenStock }) {
  const [predictions, setPredictions] = useState(getLocalPredictions)
  const [livePrices, setLivePrices] = useState({})
  const [tickerInput, setTickerInput] = useState('BSANTANDER.SN')
  const [generating, setGenerating] = useState(false)
  const [verifying, setVerifying] = useState(false)
  const [error, setError] = useState('')

  const aiReady = Boolean(aiConfig?.apiKey)

  const verifyAll = useCallback(async (items) => {
    const tks = [...new Set(items.map((p) => p.ticker))]
    if (!tks.length) return
    setVerifying(true)
    try {
      const res = await api.batchQuotes(tks)
      setLivePrices(res.prices || {})
    } catch {
      // ignore
    } finally {
      setVerifying(false)
    }
  }, [])

  useEffect(() => {
    verifyAll(predictions)
  }, [predictions.length, verifyAll])

  const handleGenerateOne = async (tk = tickerInput, backtest = false) => {
    const clean = tk.trim().toUpperCase()
    if (!clean) return
    setGenerating(true)
    setError('')
    try {
      const pred = await api.generatePrediction({
        ticker: clean,
        horizon_days: 30,
        backtest_mode: backtest,
      })
      const updated = [pred, ...predictions]
      setPredictions(updated)
      saveLocalPredictions(updated)
      await verifyAll(updated)
    } catch (e) {
      setError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  const handleGeneratePack = async (backtest = false) => {
    setGenerating(true)
    setError('')
    try {
      const created = []
      for (const tk of MONTHLY_PACK) {
        try {
          const pred = await api.generatePrediction({
            ticker: tk,
            horizon_days: 30,
            backtest_mode: backtest,
          })
          created.push(pred)
        } catch {
          // continue others
        }
      }
      const updated = [...created, ...predictions]
      setPredictions(updated)
      saveLocalPredictions(updated)
      await verifyAll(updated)
    } finally {
      setGenerating(false)
    }
  }

  const handleDelete = (id) => {
    const updated = predictions.filter((p) => p.id !== id)
    setPredictions(updated)
    saveLocalPredictions(updated)
  }

  const handleExportJson = () => {
    const blob = new Blob([JSON.stringify(predictions, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `Aurea_Predicciones_Asertividad_${new Date().toISOString().slice(0, 10)}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  // Evaluate accuracy live for every stored prediction
  const todayStr = new Date().toISOString().slice(0, 10)
  const evaluated = predictions.map((p) => {
    const curPrice = livePrices[p.ticker]?.price ?? null
    const actualReturnPct =
      curPrice !== null && p.startPrice > 0
        ? ((curPrice - p.startPrice) / p.startPrice) * 100
        : null

    let actualDir = null
    if (actualReturnPct !== null) {
      actualDir = actualReturnPct >= 1.0 ? 'ALCISTA' : actualReturnPct <= -1.0 ? 'BAJISTA' : 'NEUTRAL'
    }

    const isMatured = p.isBacktest || p.targetDate <= todayStr
    const directionHit =
      actualDir !== null
        ? p.direction === actualDir ||
          (p.direction === 'ALCISTA' && actualReturnPct > 0) ||
          (p.direction === 'BAJISTA' && actualReturnPct < 0)
        : null

    const inBand =
      curPrice !== null && p.rangeLow && p.rangeHigh
        ? curPrice >= p.rangeLow && curPrice <= p.rangeHigh
        : null

    const errorPct =
      curPrice !== null && p.targetPrice > 0
        ? Math.abs((curPrice - p.targetPrice) / curPrice) * 100
        : null

    return {
      ...p,
      currentPrice: curPrice,
      actualReturnPct,
      isMatured,
      directionHit,
      inBand,
      errorPct,
    }
  })

  const scored = evaluated.filter((e) => e.currentPrice !== null)
  const dirHitRate =
    scored.length > 0
      ? (scored.filter((e) => e.directionHit).length / scored.length) * 100
      : null
  const bandHitRate =
    scored.length > 0
      ? (scored.filter((e) => e.inBand).length / scored.length) * 100
      : null
  const avgMape =
    scored.length > 0
      ? scored.reduce((acc, e) => acc + (e.errorPct || 0), 0) / scored.length
      : null

  const chartData = evaluated.slice(0, 8).map((e) => ({
    name: e.ticker.replace('.SN', ''),
    Predicho: Number(e.expectedReturnPct?.toFixed(2) || 0),
    Real: Number(e.actualReturnPct?.toFixed(2) || 0),
  }))

  return (
    <div className="space-y-6 animate-apple">
      {/* Header & Actions */}
      <div className="apple-glass p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 text-[12px] font-medium text-[#0A84FF]">
              <Target className="w-4 h-4" />
              Seguimiento Objetivo de Asertividad · Horizonte 30 Días
            </div>
            <h2 className="mt-1 text-[26px] font-display font-bold text-white">
              Predicciones Mensuales &amp; Scorecard
            </h2>
            <p className="text-[13px] text-white/50 mt-0.5">
              Registra predicciones mensuales con precio objetivo, dirección y rango de confianza, y audita en vivo qué tan acertado es {aiReady ? 'tu modelo IA' : 'el motor cuantitativo'}.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => handleGeneratePack(false)}
              disabled={generating}
              className="px-4 py-2.5 apple-btn-primary text-[12px] inline-flex items-center gap-1.5 disabled:opacity-40"
            >
              <Sparkles className="w-3.5 h-3.5" />
              {generating ? 'Generando...' : 'Generar Pack Mensual (Bancos + IPSA)'}
            </button>
            <button
              onClick={() => handleGeneratePack(true)}
              disabled={generating}
              className="px-4 py-2.5 apple-btn-secondary text-[12px] inline-flex items-center gap-1.5 disabled:opacity-40"
              title="Simula predicciones ancladas hace 30 días usando precios reales para probar el Scorecard hoy mismo"
            >
              <History className="w-3.5 h-3.5 text-[#FF9F0A]" />
              Backtest 30D (Probar Ahora)
            </button>
          </div>
        </div>

        {/* Custom Single Ticker Generator */}
        <div className="flex flex-wrap items-center gap-2.5 pt-3 border-t border-white/[0.07]">
          <input
            type="text"
            value={tickerInput}
            onChange={(e) => setTickerInput(e.target.value)}
            placeholder="Ticker (ej. BSANTANDER.SN, BICE.SN, NVDA)"
            className="w-56 px-3.5 py-2 apple-input font-mono text-[13px]"
          />
          <button
            onClick={() => handleGenerateOne(tickerInput, false)}
            disabled={generating}
            className="px-4 py-2 apple-btn-secondary text-[12px]"
          >
            + Predecir 30 Días
          </button>
          <button
            onClick={() => verifyAll(predictions)}
            disabled={verifying || predictions.length === 0}
            className="px-3.5 py-2 apple-btn-secondary text-[12px] inline-flex items-center gap-1.5 text-[#64D2FF]"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${verifying ? 'animate-spin' : ''}`} />
            Verificar Asertividad
          </button>
          {predictions.length > 0 && (
            <button
              onClick={handleExportJson}
              className="ml-auto px-3.5 py-2 apple-btn-secondary text-[12px] inline-flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              Respaldar Historial
            </button>
          )}
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-[#FF453A]/10 border border-[#FF453A]/30 text-[12px] text-[#FF453A]">
            {error}
          </div>
        )}
      </div>

      {/* Accuracy Scorecard KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="apple-glass p-5">
          <div className="text-[11px] text-white/45">Asertividad Direccional</div>
          <div className="mt-1.5 text-[28px] font-display font-bold text-[#30D158] tabular-nums">
            {dirHitRate !== null ? `${dirHitRate.toFixed(1)}%` : '—'}
          </div>
          <div className="text-[11px] text-white/40 mt-0.5">
            {scored.filter((e) => e.directionHit).length} de {scored.length} aciertos
          </div>
        </div>
        <div className="apple-glass p-5">
          <div className="text-[11px] text-white/45">Dentro del Rango 30D</div>
          <div className="mt-1.5 text-[28px] font-display font-bold text-[#0A84FF] tabular-nums">
            {bandHitRate !== null ? `${bandHitRate.toFixed(1)}%` : '—'}
          </div>
          <div className="text-[11px] text-white/40 mt-0.5">Precio real dentro de banda esperada</div>
        </div>
        <div className="apple-glass p-5">
          <div className="text-[11px] text-white/45">Error Precio Objetivo (MAPE)</div>
          <div className="mt-1.5 text-[28px] font-display font-bold text-[#FF9F0A] tabular-nums">
            {avgMape !== null ? `±${avgMape.toFixed(2)}%` : '—'}
          </div>
          <div className="text-[11px] text-white/40 mt-0.5">Menor error = mayor precisión</div>
        </div>
        <div className="apple-glass p-5">
          <div className="text-[11px] text-white/45">Predicciones Registradas</div>
          <div className="mt-1.5 text-[28px] font-display font-bold text-white tabular-nums">
            {predictions.length}
          </div>
          <div className="text-[11px] text-white/40 mt-0.5">Guardadas en tu navegador local</div>
        </div>
      </div>

      {/* Predicho vs Real Chart */}
      {chartData.length > 0 && (
        <div className="apple-glass p-6">
          <h3 className="font-display font-semibold text-white text-[16px] mb-4">
            Retorno Predicho (%) vs. Retorno Real (%)
          </h3>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: 'rgba(235,235,245,0.6)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tickFormatter={(v) => `${v}%`} tick={{ fill: 'rgba(235,235,245,0.5)', fontSize: 11 }} width={42} axisLine={false} tickLine={false} />
                <Tooltip
                  formatter={(v) => `${v}%`}
                  contentStyle={{
                    backgroundColor: 'rgba(28,28,30,0.95)',
                    border: '0.5px solid rgba(255,255,255,0.14)',
                    borderRadius: '12px',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="Predicho" fill="#0A84FF" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Real" fill="#30D158" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Tracking Table */}
      <div className="apple-glass overflow-hidden">
        <div className="px-6 py-4 border-b border-white/[0.07] flex items-center justify-between">
          <h3 className="font-display font-semibold text-white text-[16px]">
            Bitácora de Predicciones &amp; Auditoría en Vivo
          </h3>
          <span className="text-[11px] text-white/40">Haz clic en un ticker para ver sus 9 análisis</span>
        </div>

        {evaluated.length === 0 ? (
          <div className="py-14 px-6 text-center space-y-3">
            <p className="text-white/60 text-[14px]">
              Aún no tienes predicciones mensuales registradas.
            </p>
            <p className="text-white/40 text-[12px]">
              Haz clic en <strong className="text-white">Generar Pack Mensual</strong> para iniciar el seguimiento real de este mes, o en <strong className="text-[#FF9F0A]">Backtest 30D</strong> para probar el sistema de asertividad ahora mismo con datos de los últimos 30 días.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-white/[0.06]">
            {evaluated.map((p) => (
              <div key={p.id} className="p-5 hover:bg-white/[0.025] transition-colors space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        onClick={() => onOpenStock(p.ticker, 1)}
                        className="font-mono font-bold text-[#0A84FF] hover:underline text-[14px]"
                      >
                        {p.ticker}
                      </button>
                      <span className="text-[14px] font-medium text-white">{p.name}</span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                          p.direction === 'ALCISTA'
                            ? 'bg-[#30D158]/15 text-[#30D158]'
                            : p.direction === 'BAJISTA'
                            ? 'bg-[#FF453A]/15 text-[#FF453A]'
                            : 'bg-white/10 text-white/75'
                        }`}
                      >
                        {p.direction} ({fmtPct(p.expectedReturnPct, true)})
                      </span>
                      {p.isBacktest && (
                        <span className="px-2 py-0.5 rounded-full text-[10px] bg-[#FF9F0A]/15 text-[#FF9F0A]">
                          Backtest 30D
                        </span>
                      )}
                      <span className="text-[11px] text-white/40">{p.engine}</span>
                    </div>
                    <p className="text-[12px] text-white/60 mt-1.5 leading-relaxed">{p.thesis}</p>
                  </div>

                  <div className="flex items-center gap-2">
                    {p.directionHit === true ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-[#30D158]/15 text-[#30D158]">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        {p.isMatured ? 'Acertó Dirección' : 'En Dirección Correcta'}
                      </span>
                    ) : p.directionHit === false ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-[#FF453A]/15 text-[#FF453A]">
                        <XCircle className="w-3.5 h-3.5" />
                        {p.isMatured ? 'Desviada' : 'Contra Tendencia'}
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-white/10 text-white/60">
                        <Clock className="w-3.5 h-3.5" />
                        Pendiente
                      </span>
                    )}
                    <button
                      onClick={() => handleDelete(p.id)}
                      className="p-1.5 rounded-lg bg-white/[0.05] hover:bg-[#FF453A]/20 text-white/45 hover:text-[#FF453A]"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 text-[12px]">
                  <div className="apple-tile p-2.5">
                    <div className="text-[10px] text-white/40">Inicio ({p.createdDate})</div>
                    <div className="font-semibold text-white tabular-nums mt-0.5">
                      {fmtPrice(p.startPrice, p.currency)}
                    </div>
                  </div>
                  <div className="apple-tile p-2.5">
                    <div className="text-[10px] text-white/40">Objetivo ({p.targetDate})</div>
                    <div className="font-semibold text-[#0A84FF] tabular-nums mt-0.5">
                      {fmtPrice(p.targetPrice, p.currency)}
                    </div>
                  </div>
                  <div className="apple-tile p-2.5">
                    <div className="text-[10px] text-white/40">Precio Real Hoy</div>
                    <div className="font-semibold text-white tabular-nums mt-0.5">
                      {p.currentPrice !== null ? fmtPrice(p.currentPrice, p.currency) : '...'}
                    </div>
                  </div>
                  <div className="apple-tile p-2.5">
                    <div className="text-[10px] text-white/40">Retorno Real vs Pred.</div>
                    <div
                      className={`font-semibold tabular-nums mt-0.5 ${
                        (p.actualReturnPct || 0) >= 0 ? 'text-[#30D158]' : 'text-[#FF453A]'
                      }`}
                    >
                      {fmtPct(p.actualReturnPct, true)} <span className="text-white/35">/ {fmtPct(p.expectedReturnPct, true)}</span>
                    </div>
                  </div>
                  <div className="apple-tile p-2.5">
                    <div className="text-[10px] text-white/40">Rango 30D · Error</div>
                    <div className="font-semibold text-white/85 tabular-nums mt-0.5">
                      {p.rangeLow}–{p.rangeHigh} <span className="text-[#FF9F0A]">{p.errorPct !== null ? `(±${p.errorPct.toFixed(1)}%)` : ''}</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
