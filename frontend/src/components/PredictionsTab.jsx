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
  Database,
  Flame,
  Award,
  Cpu,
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
  const [subView, setSubView] = useState('mine') // 'mine' | 'collective'
  const [predictions, setPredictions] = useState(getLocalPredictions)
  const [livePrices, setLivePrices] = useState({})
  const [tickerInput, setTickerInput] = useState('BSANTANDER.SN')
  const [generatingMode, setGeneratingMode] = useState(null) // 'single' | 'pack' | 'backtest' | null
  const [verifying, setVerifying] = useState(false)
  const [error, setError] = useState('')
  const generating = generatingMode !== null

  // Supabase collective pulse state
  const [pulse, setPulse] = useState(null)
  const [loadingPulse, setLoadingPulse] = useState(false)
  const [cronResult, setCronResult] = useState(null)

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

  const loadPulse = useCallback(async () => {
    setLoadingPulse(true)
    try {
      const res = await api.communityPulse()
      setPulse(res)
    } catch {
      // ignore
    } finally {
      setLoadingPulse(false)
    }
  }, [])

  useEffect(() => {
    verifyAll(predictions)
  }, [predictions.length, verifyAll])

  useEffect(() => {
    loadPulse()
  }, [loadPulse])

  const handleGenerateOne = async (tk = tickerInput, backtest = false) => {
    const clean = tk.trim().toUpperCase()
    if (!clean) return
    setGeneratingMode('single')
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
      loadPulse()
    } catch (e) {
      setError(e.message)
    } finally {
      setGeneratingMode(null)
    }
  }

  const handleGeneratePack = async (backtest = false) => {
    setGeneratingMode(backtest ? 'backtest' : 'pack')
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
          // continue
        }
      }
      const updated = [...created, ...predictions]
      setPredictions(updated)
      saveLocalPredictions(updated)
      await verifyAll(updated)
      loadPulse()
    } finally {
      setGeneratingMode(null)
    }
  }

  const handleRunCloudAudit = async () => {
    setVerifying(true)
    try {
      const res = await api.triggerCloudVerify()
      setCronResult(res)
      await loadPulse()
    } catch (e) {
      setError(e.message)
    } finally {
      setVerifying(false)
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

  // Evaluate local accuracy live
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
    scored.length > 0 ? (scored.filter((e) => e.directionHit).length / scored.length) * 100 : null
  const bandHitRate =
    scored.length > 0 ? (scored.filter((e) => e.inBand).length / scored.length) * 100 : null
  const avgMape =
    scored.length > 0 ? scored.reduce((acc, e) => acc + (e.errorPct || 0), 0) / scored.length : null

  const chartData = evaluated.slice(0, 8).map((e) => ({
    name: e.ticker.replace('.SN', ''),
    Predicho: Number(e.expectedReturnPct?.toFixed(2) || 0),
    Real: Number(e.actualReturnPct?.toFixed(2) || 0),
  }))

  return (
    <div className="space-y-6 animate-apple">
      {/* Top Segmented Switch: Mis Predicciones vs Cerebro Colectivo Supabase */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="inline-flex apple-segmented">
          <button
            onClick={() => setSubView('mine')}
            className={`px-4 py-2 rounded-[11px] text-[13px] font-medium inline-flex items-center gap-2 transition-all ${
              subView === 'mine' ? 'bg-[#2C2C2E] text-white shadow-sm' : 'text-white/55 hover:text-white'
            }`}
          >
            <Target className="w-4 h-4" />
            Mis Predicciones 30D
          </button>
          <button
            onClick={() => {
              setSubView('collective')
              loadPulse()
            }}
            className={`px-4 py-2 rounded-[11px] text-[13px] font-medium inline-flex items-center gap-2 transition-all ${
              subView === 'collective' ? 'bg-[#2C2C2E] text-white shadow-sm' : 'text-white/55 hover:text-white'
            }`}
          >
            <Database className="w-4 h-4 text-[#30D158]" />
            Cerebro Colectivo (Supabase)
          </button>
        </div>

        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/[0.04] border border-white/[0.08] text-[11px]">
          <span
            className={`h-2 w-2 rounded-full ${
              pulse?.connected ? 'bg-[#30D158]' : 'bg-[#FF9F0A]'
            }`}
          />
          <span className="text-white/70">
            {pulse?.connected ? 'Supabase PostgreSQL Conectado · Auto-Calibración Activa' : 'Supabase listo para conectar (modo local activo)'}
          </span>
        </div>
      </div>

      {subView === 'mine' ? (
        <>
          {/* Header & Actions */}
          <div className="apple-glass p-6 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="text-[24px] font-display font-bold text-white">
                  Predicciones Mensuales &amp; Scorecard
                </h2>
                <p className="text-[13px] text-white/50 mt-0.5">
                  Registra pronósticos a 30 días y audita en vivo la asertividad de {aiReady ? 'tu modelo IA' : 'nuestro motor cuantitativo'}.
                </p>
              </div>

              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => handleGeneratePack(false)}
                  disabled={generating}
                  className="px-4 py-2.5 apple-btn-primary text-[12px] inline-flex items-center gap-1.5 disabled:opacity-40"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  {generatingMode === 'pack' ? 'Generando Pack...' : 'Generar Pack Mensual (Bancos + IPSA)'}
                </button>
                <button
                  onClick={() => handleGeneratePack(true)}
                  disabled={generating}
                  className="px-4 py-2.5 apple-btn-secondary text-[12px] inline-flex items-center gap-1.5 disabled:opacity-40"
                >
                  <History className="w-3.5 h-3.5 text-[#FF9F0A]" />
                  {generatingMode === 'backtest' ? 'Ejecutando Backtest...' : 'Backtest 30D (Probar Ahora)'}
                </button>
              </div>
            </div>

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
                  Respaldar JSON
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
              <div className="text-[11px] text-white/40 mt-0.5">Precio real dentro de banda</div>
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
              <div className="text-[11px] text-white/40 mt-0.5">Local + sincronización anónima</div>
            </div>
          </div>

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

          <div className="apple-glass overflow-hidden">
            <div className="px-6 py-4 border-b border-white/[0.07] flex items-center justify-between">
              <h3 className="font-display font-semibold text-white text-[16px]">
                Bitácora de Predicciones &amp; Auditoría en Vivo
              </h3>
              <span className="text-[11px] text-white/40">Clic en un ticker para abrir sus 9 análisis</span>
            </div>

            {evaluated.length === 0 ? (
              <div className="py-14 px-6 text-center space-y-3">
                <p className="text-white/60 text-[14px]">Aún no tienes predicciones mensuales registradas.</p>
                <p className="text-white/40 text-[12px]">
                  Usa <strong className="text-white">Generar Pack Mensual</strong> o prueba ahora mismo con{' '}
                  <strong className="text-[#FF9F0A]">Backtest 30D</strong>.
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
                          {p.savedToCloud && (
                            <span className="px-2 py-0.5 rounded-full text-[10px] bg-[#30D158]/12 text-[#30D158]">
                              Supabase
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
                            {p.isMatured ? 'Acertó' : 'En Dirección'}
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
                        <div className="text-[10px] text-white/40">Real vs Predicho</div>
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
                          {Number(p.rangeLow || 0).toLocaleString('es-CL')}–{Number(p.rangeHigh || 0).toLocaleString('es-CL')}{' '}
                          <span className="text-[#FF9F0A]">{p.errorPct !== null ? `(±${p.errorPct.toFixed(1)}%)` : ''}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      ) : (
        /* COLLECTIVE SUPABASE INTELLIGENCE VIEW */
        <div className="space-y-6">
          <div className="apple-glass p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 text-[12px] font-medium text-[#30D158]">
                <Database className="w-4 h-4" />
                Inteligencia Colectiva Anónima · Supabase PostgreSQL + Vercel Cron Diario
              </div>
              <h2 className="mt-1 text-[24px] font-display font-bold text-white">
                Ranking de Asertividad IA &amp; Pulso del Mercado
              </h2>
              <p className="text-[13px] text-white/50 mt-0.5">
                Consolida predicciones y búsquedas anónimas de todos los usuarios para calibrar sesgos históricos y descubrir qué modelo acierta más en Chile.
              </p>
            </div>
            {pulse?.connected && (
              <button
                onClick={handleRunCloudAudit}
                disabled={verifying}
                className="px-4 py-2.5 apple-btn-primary text-[12px] inline-flex items-center gap-1.5"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${verifying ? 'animate-spin' : ''}`} />
                Auditar Vencidas en Supabase
              </button>
            )}
          </div>

          {cronResult && (
            <div className="p-4 rounded-2xl bg-[#30D158]/10 border border-[#30D158]/30 text-[12px] text-[#30D158]">
              Auditoría completada: {cronResult.checked} predicciones revisadas · {cronResult.verified} marcadas como verificadas con precio real.
            </div>
          )}

          {!pulse?.connected ? (
            <div className="apple-glass p-8 space-y-4">
              <div className="flex items-center gap-2.5 text-[#FF9F0A]">
                <Database className="w-5 h-5" />
                <h3 className="font-display font-semibold text-white text-[18px]">
                  Conecta tu proyecto Supabase para activar el Cerebro Colectivo
                </h3>
              </div>
              <p className="text-[13px] text-white/65 leading-relaxed">
                Toda la arquitectura ya está implementada (tablas SQL en <code className="text-[#64D2FF]">supabase/schema.sql</code>, feedback loop de auto-calibración y Cron diario en Vercel). Solo falta crear el proyecto gratuito en Supabase y cargar <code className="text-[#64D2FF]">SUPABASE_URL</code> y <code className="text-[#64D2FF]">SUPABASE_SERVICE_ROLE_KEY</code> en las variables de entorno de Vercel.
              </p>
            </div>
          ) : loadingPulse ? (
            <div className="apple-glass p-12 text-center text-white/50 text-sm">
              Cargando inteligencia colectiva desde Supabase...
            </div>
          ) : (
            <>
              {/* Model Accuracy Leaderboard */}
              <div className="apple-glass overflow-hidden">
                <div className="px-6 py-4 border-b border-white/[0.07] flex items-center gap-2">
                  <Award className="w-4 h-4 text-[#FF9F0A]" />
                  <h3 className="font-display font-semibold text-white text-[16px]">
                    Ranking Real de Asertividad por Motor (Gemini vs. Claude vs. OpenAI vs. Cuantitativo)
                  </h3>
                </div>
                {pulse.modelRanking?.length ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-[13px]">
                      <thead>
                        <tr className="border-b border-white/[0.07] text-[11px] uppercase tracking-wider text-white/40">
                          <th className="py-3 px-6">Motor / Modelo</th>
                          <th className="py-3 px-3 text-right">Predicciones</th>
                          <th className="py-3 px-3 text-right">Verificadas</th>
                          <th className="py-3 px-3 text-right">Asertividad Dir.</th>
                          <th className="py-3 px-3 text-right">En Banda</th>
                          <th className="py-3 px-3 text-right">Error MAPE</th>
                          <th className="py-3 px-6 text-right">Sesgo Promedio</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-white/[0.06]">
                        {pulse.modelRanking.map((m, idx) => (
                          <tr key={idx} className="hover:bg-white/[0.03]">
                            <td className="py-3.5 px-6 font-medium text-white">{m.engine}</td>
                            <td className="py-3.5 px-3 text-right tabular-nums text-white/70">{m.total_predictions}</td>
                            <td className="py-3.5 px-3 text-right tabular-nums text-white/70">{m.verified_count}</td>
                            <td className="py-3.5 px-3 text-right tabular-nums font-semibold text-[#30D158]">
                              {m.directional_hit_rate_pct !== null ? `${m.directional_hit_rate_pct}%` : '—'}
                            </td>
                            <td className="py-3.5 px-3 text-right tabular-nums text-[#0A84FF]">
                              {m.in_band_rate_pct !== null ? `${m.in_band_rate_pct}%` : '—'}
                            </td>
                            <td className="py-3.5 px-3 text-right tabular-nums text-[#FF9F0A]">
                              {m.avg_mape_pct !== null ? `±${m.avg_mape_pct}%` : '—'}
                            </td>
                            <td className="py-3.5 px-6 text-right tabular-nums text-white/75">
                              {m.avg_bias_pct !== null ? `${Number(m.avg_bias_pct) >= 0 ? '+' : ''}${m.avg_bias_pct}%` : '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="p-8 text-center text-white/45 text-sm">
                    Aún no hay predicciones en Supabase. Genera el Pack Mensual o un Backtest 30D para poblar el ranking.
                  </div>
                )}
              </div>

              {/* Trending Stocks & Mutual Funds */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="apple-glass p-6 space-y-3">
                  <h4 className="font-display font-semibold text-white text-[15px] flex items-center gap-2">
                    <Flame className="w-4 h-4 text-[#FF9F0A]" />
                    Acciones Más Consultadas (30 Días)
                  </h4>
                  {pulse.trendingStocks?.length ? (
                    <div className="space-y-2">
                      {pulse.trendingStocks.map((s) => (
                        <button
                          key={s.subject_id}
                          onClick={() => onOpenStock(s.subject_id, 1)}
                          className="w-full apple-tile p-3 flex items-center justify-between hover:bg-white/[0.07] transition-all text-left"
                        >
                          <div>
                            <span className="font-mono text-[12px] font-semibold text-[#0A84FF] mr-2">{s.subject_id}</span>
                            <span className="text-[13px] text-white">{s.subject_name}</span>
                          </div>
                          <span className="text-[12px] tabular-nums text-white/60">{s.hits_30d} consultas</span>
                        </button>
                      ))}
                    </div>
                  ) : (
                    <div className="text-[12px] text-white/45">Sin actividad registrada aún.</div>
                  )}
                </div>

                <div className="apple-glass p-6 space-y-3">
                  <h4 className="font-display font-semibold text-white text-[15px] flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-[#64D2FF]" />
                    Memoria de Auto-Calibración por Ticker
                  </h4>
                  {pulse.tickerCalibration?.length ? (
                    <div className="space-y-2">
                      {pulse.tickerCalibration.map((c) => (
                        <div key={c.ticker} className="apple-tile p-3 flex items-center justify-between text-[12px]">
                          <div>
                            <span className="font-mono font-semibold text-white mr-2">{c.ticker}</span>
                            <span className="text-white/50">{c.verified_count} verificadas</span>
                          </div>
                          <div className="tabular-nums flex items-center gap-3">
                            <span className="text-[#30D158]">{c.hit_rate_pct ?? '—'}% acierto</span>
                            <span className="text-[#FF9F0A]">sesgo {c.avg_bias_pct ?? '0'}%</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-[12px] text-white/45">
                      Cuando existan 2+ auditorías por acción, el motor calibrará automáticamente el sesgo histórico.
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  )
}
