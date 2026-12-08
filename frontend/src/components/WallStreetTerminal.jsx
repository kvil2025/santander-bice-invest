import React, { useState, useEffect, useCallback } from 'react'
import {
  Search,
  Download,
  RefreshCw,
  TrendingUp,
  TrendingDown,
  Calculator,
  Shield,
  BarChart3,
  AlertTriangle,
  Sparkles,
} from 'lucide-react'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from 'recharts'
import { api, fmtPrice, fmtCompact, fmtPct } from '../api'
import MarkdownRenderer from './MarkdownRenderer'

const QUICK_TICKERS = [
  { ticker: 'BSANTANDER.SN', label: 'Santander Chile', dot: '#EC0000' },
  { ticker: 'BICE.SN', label: 'Banco BICE', dot: '#0A84FF' },
  { ticker: 'BSAC', label: 'Santander ADR', dot: '#EC0000' },
  { ticker: 'CHILE.SN', label: 'Banco de Chile', dot: '#64D2FF' },
  { ticker: 'BCI.SN', label: 'BCI', dot: '#64D2FF' },
  { ticker: 'SQM-B.SN', label: 'SQM-B', dot: '#FF9F0A' },
  { ticker: 'COPEC.SN', label: 'Copec', dot: '#FF9F0A' },
  { ticker: 'FALABELLA.SN', label: 'Falabella', dot: '#FF9F0A' },
  { ticker: 'LTM.SN', label: 'LATAM', dot: '#FF9F0A' },
  { ticker: 'NVDA', label: 'NVIDIA', dot: '#30D158' },
  { ticker: 'AAPL', label: 'Apple', dot: '#30D158' },
  { ticker: 'MELI', label: 'MercadoLibre', dot: '#30D158' },
]

const MODULES_META = [
  { id: 1, short: 'Integral', title: 'Análisis Bursátil Integral (Wall Street)' },
  { id: 2, short: 'Estados 5A', title: 'Análisis Financiero Detallado (5 Años)' },
  { id: 3, short: 'Foso 1-10', title: 'Ventaja Competitiva (Foso / Moat)' },
  { id: 4, short: 'Valuación FCD', title: 'Valoración de Acciones (Banca de Inversión)' },
  { id: 5, short: 'Riesgos', title: 'Análisis de Riesgos Rankeado' },
  { id: 6, short: 'Crecimiento', title: 'Potencial de Crecimiento (5–10 Años)' },
  { id: 7, short: 'Hedge Fund', title: 'Perspectiva del Inversor Institucional' },
  { id: 8, short: 'Bull vs Bear', title: 'Debate Alcista vs. Bajista' },
  { id: 9, short: 'Resultados', title: 'Análisis del Informe de Resultados' },
]

export default function WallStreetTerminal({
  initialTicker = 'BSANTANDER.SN',
  initialModule = 1,
  aiConfig = { provider: 'gemini', model: '', apiKey: '' },
  onOpenSettings,
}) {
  const [ticker, setTicker] = useState(initialTicker)
  const [searchText, setSearchText] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [chartRange, setChartRange] = useState('1y')
  const [profile, setProfile] = useState(null)
  const [chart, setChart] = useState(null)
  const [loadingProfile, setLoadingProfile] = useState(false)
  const [error, setError] = useState('')

  const [activeModule, setActiveModule] = useState(initialModule)
  const [analysesCache, setAnalysesCache] = useState({})
  const [loadingAnalysis, setLoadingAnalysis] = useState(false)
  const [useAi, setUseAi] = useState(true)
  const [exportingAll, setExportingAll] = useState(false)

  const [dcfWacc, setDcfWacc] = useState(11.2)
  const [dcfGrowth, setDcfGrowth] = useState(8.0)
  const [dcfTgr, setDcfTgr] = useState(3.5)
  const [liveDcf, setLiveDcf] = useState(null)

  const aiReady = Boolean(aiConfig?.apiKey)
  const aiLabel =
    aiConfig?.provider === 'claude' ? 'Claude' : aiConfig?.provider === 'openai' ? 'OpenAI' : 'Gemini'

  useEffect(() => {
    setTicker(initialTicker)
  }, [initialTicker])

  useEffect(() => {
    setActiveModule(initialModule)
  }, [initialModule])

  const loadStock = useCallback(
    async (tk, range = chartRange) => {
      setLoadingProfile(true)
      setError('')
      try {
        const interval = range === '1mo' ? '1d' : range === '5y' ? '1mo' : '1wk'
        const [prof, ch] = await Promise.all([
          api.stockProfile(tk),
          api.stockChart(tk, range, interval),
        ])
        setProfile(prof)
        setChart(ch)
        if (prof?.dcf?.assumptions) {
          setDcfWacc(prof.dcf.assumptions.waccPct)
          setDcfGrowth(prof.dcf.assumptions.growth5YPct)
          setDcfTgr(prof.dcf.assumptions.terminalGrowthPct)
          setLiveDcf(prof.dcf)
        }
      } catch (e) {
        setError(e.message)
      } finally {
        setLoadingProfile(false)
      }
    },
    [chartRange]
  )

  useEffect(() => {
    loadStock(ticker, chartRange)
  }, [ticker, chartRange, loadStock])

  const cacheKeyFor = (modId) =>
    `${ticker.toUpperCase()}:${modId}:${useAi && aiReady ? `${aiConfig.provider}:${aiConfig.model}` : 'quant'}`

  const runModule = useCallback(
    async (modId, force = false) => {
      const tkUp = ticker.trim().toUpperCase()
      const key = `${tkUp}:${modId}:${useAi && aiReady ? `${aiConfig.provider}:${aiConfig.model}` : 'quant'}`
      if (!force && analysesCache[key]) return
      setLoadingAnalysis(true)
      setError('')
      try {
        const hasMatchingProfile =
          profile?.fundamentals?.ticker?.toUpperCase() === tkUp
        const res = await api.runAnalysis({
          ticker: tkUp,
          module_id: modId,
          use_ai: useAi && aiReady,
          wacc_pct: dcfWacc,
          growth_5y_pct: dcfGrowth,
          terminal_growth_pct: dcfTgr,
          prefetched_fundamentals: hasMatchingProfile ? profile.fundamentals : null,
          prefetched_peers: hasMatchingProfile ? profile.peers : null,
        })
        setAnalysesCache((prev) => ({ ...prev, [key]: res }))
      } catch (e) {
        setError(`No se pudo cargar el Marco ${modId}: ${e.message}`)
      } finally {
        setLoadingAnalysis(false)
      }
    },
    [ticker, useAi, aiReady, aiConfig, analysesCache, dcfWacc, dcfGrowth, dcfTgr, profile]
  )

  useEffect(() => {
    if (!loadingProfile) {
      runModule(activeModule, false)
    }
  }, [activeModule, ticker, loadingProfile, runModule])

  useEffect(() => {
    const q = searchText.trim()
    if (!q) {
      setSearchResults([])
      return
    }
    const timer = setTimeout(async () => {
      try {
        const res = await api.searchStocks(q)
        setSearchResults(res.results || [])
      } catch {
        setSearchResults([])
      }
    }, 300)
    return () => clearTimeout(timer)
  }, [searchText])

  const handleRecalcDcf = async () => {
    try {
      const res = await api.recalculateDcf({
        ticker,
        wacc_pct: Number(dcfWacc),
        growth_5y_pct: Number(dcfGrowth),
        terminal_growth_pct: Number(dcfTgr),
      })
      setLiveDcf(res)
    } catch (e) {
      setError(e.message)
    }
  }

  const handleExportFullReport = async () => {
    setExportingAll(true)
    try {
      const sections = []
      for (const m of MODULES_META) {
        const key = cacheKeyFor(m.id)
        let data = analysesCache[key]
        if (!data) {
          const hasMatching = profile?.fundamentals?.ticker?.toUpperCase() === ticker.toUpperCase()
          data = await api.runAnalysis({
            ticker: ticker.toUpperCase(),
            module_id: m.id,
            use_ai: useAi && aiReady,
            wacc_pct: dcfWacc,
            growth_5y_pct: dcfGrowth,
            terminal_growth_pct: dcfTgr,
            prefetched_fundamentals: hasMatching ? profile.fundamentals : null,
            prefetched_peers: hasMatching ? profile.peers : null,
          })
          setAnalysesCache((prev) => ({ ...prev, [key]: data }))
        }
        sections.push(`# ${m.id}. ${m.title}\n\n${data.markdown}`)
      }
      const header = `# INFORME WALL STREET (9/9) — ${profile?.fundamentals?.name || ticker} (${ticker})\nFecha: ${new Date().toLocaleString('es-CL')}\n\n---\n\n`
      const blob = new Blob([header + sections.join('\n\n---\n\n')], { type: 'text/markdown;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `Informe_WallStreet_9_Modulos_${ticker.replace('.', '_')}.md`
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setError(e.message)
    } finally {
      setExportingAll(false)
    }
  }

  const currentAnalysis = analysesCache[cacheKeyFor(activeModule)]
  const f = profile?.fundamentals
  const q = f?.quote || {}
  const val = f?.valuation || {}
  const fh = f?.financialHealth || {}
  const moat = profile?.moat
  const peers = profile?.peers || []
  const dcf = liveDcf || profile?.dcf
  const positive = (q.changePct || 0) >= 0

  return (
    <div className="space-y-6 animate-apple">
      {/* Apple Search & Quick Pill Bar */}
      <div className="apple-glass p-5 space-y-4">
        <div className="flex flex-col lg:flex-row gap-3 items-stretch lg:items-center justify-between">
          <div className="relative flex-1 max-w-xl">
            <Search className="w-4 h-4 text-white/40 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && searchText.trim()) {
                  setTicker(searchText.trim().toUpperCase())
                  setSearchText('')
                  setSearchResults([])
                }
              }}
              placeholder="Buscar ticker Chile (.SN) o Global (BSANTANDER.SN, BICE.SN, SQM-B.SN, NVDA)..."
              className="w-full pl-10 pr-4 py-2.5 apple-input text-[13px] placeholder-white/35"
            />
            {searchResults.length > 0 && (
              <div className="absolute z-40 mt-2 w-full rounded-2xl bg-[#1C1C1E]/95 backdrop-blur-2xl border border-white/[0.12] shadow-2xl overflow-hidden max-h-72 overflow-y-auto">
                {searchResults.map((item) => (
                  <button
                    key={item.ticker}
                    onClick={() => {
                      setTicker(item.ticker)
                      setSearchText('')
                      setSearchResults([])
                    }}
                    className="w-full px-4 py-3 text-left hover:bg-white/[0.06] flex items-center justify-between border-b border-white/[0.06] last:border-0"
                  >
                    <div>
                      <span className="font-mono font-semibold text-[#0A84FF] text-xs mr-2">{item.ticker}</span>
                      <span className="text-[13px] text-white">{item.name}</span>
                    </div>
                    <span className="text-[11px] text-white/45">{item.market}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => (aiReady ? setUseAi((v) => !v) : onOpenSettings())}
              className={`px-3.5 py-2 rounded-xl text-[12px] font-medium border inline-flex items-center gap-1.5 transition-all ${
                aiReady && useAi
                  ? 'bg-[#30D158]/12 border-[#30D158]/35 text-[#30D158]'
                  : 'apple-btn-secondary'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              {aiReady ? (useAi ? `${aiLabel} Activo (Local)` : 'Modo Cuantitativo') : 'Conectar Gemini / Claude'}
            </button>

            <button
              onClick={handleExportFullReport}
              disabled={exportingAll || !f}
              className="px-4 py-2 apple-btn-primary text-[12px] inline-flex items-center gap-1.5 disabled:opacity-40"
            >
              <Download className="w-3.5 h-3.5" />
              {exportingAll ? 'Compilando 9/9...' : 'Exportar 9/9 (.md)'}
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {QUICK_TICKERS.map((qt) => {
            const selected = ticker === qt.ticker
            return (
              <button
                key={qt.ticker}
                onClick={() => setTicker(qt.ticker)}
                className={`px-3 py-1.5 rounded-full text-[12px] font-medium inline-flex items-center gap-1.5 border transition-all ${
                  selected
                    ? 'bg-[#0A84FF] text-white border-[#0A84FF] shadow-sm'
                    : 'bg-white/[0.04] border-white/[0.08] text-white/75 hover:bg-white/[0.09] hover:text-white'
                }`}
              >
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: qt.dot }} />
                <span>{qt.label}</span>
              </button>
            )
          })}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-[#FF453A]/10 border border-[#FF453A]/30 text-[#FF453A] text-[13px] flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Apple Stocks Main Chart + Snapshot */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-8 apple-glass p-6">
          <div className="flex flex-wrap items-start justify-between gap-4 mb-5">
            <div>
              <div className="flex items-center gap-2 text-[12px] text-white/50">
                <span className="font-mono font-semibold text-[#0A84FF]">{ticker}</span>
                <span>·</span>
                <span>{f?.exchange}</span>
                {f?.sector && (
                  <>
                    <span>·</span>
                    <span>{f.sector}</span>
                  </>
                )}
              </div>
              <h2 className="mt-1 text-[26px] font-display font-bold text-white leading-tight">
                {f?.name || (loadingProfile ? 'Cargando datos en vivo...' : ticker)}
              </h2>
            </div>

            <div className="text-right">
              <div className="text-[30px] font-display font-semibold text-white tabular-nums leading-none">
                {fmtPrice(q.price, f?.currency)}
              </div>
              <div className="flex items-center justify-end gap-2 mt-2">
                <span
                  className={`inline-flex items-center gap-1 text-[12px] font-medium tabular-nums px-2.5 py-0.5 rounded-full ${
                    positive ? 'bg-[#30D158]/15 text-[#30D158]' : 'bg-[#FF453A]/15 text-[#FF453A]'
                  }`}
                >
                  {positive ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
                  {fmtPct(q.changePct, true)}
                </span>
                <span className="text-[12px] text-white/50 tabular-nums">
                  12M <strong className="text-white">{fmtPct(q.periodReturn1YPct, true)}</strong>
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between mb-4">
            <div className="inline-flex apple-segmented">
              {[
                { k: '1mo', label: '1M' },
                { k: '6mo', label: '6M' },
                { k: '1y', label: '1A' },
                { k: '5y', label: '5A' },
              ].map((r) => (
                <button
                  key={r.k}
                  onClick={() => setChartRange(r.k)}
                  className={`px-3 py-1 rounded-[10px] text-[12px] font-medium transition-all ${
                    chartRange === r.k ? 'bg-[#2C2C2E] text-white' : 'text-white/50 hover:text-white'
                  }`}
                >
                  {r.label}
                </button>
              ))}
            </div>
            <div className="text-[11px] text-white/45 tabular-nums">
              Rango 52S: {fmtPrice(q.fiftyTwoWeekLow, f?.currency)} – {fmtPrice(q.fiftyTwoWeekHigh, f?.currency)}
            </div>
          </div>

          <div className="h-64 w-full">
            {chart?.series?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chart.series}>
                  <defs>
                    <linearGradient id="applePriceGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={positive ? '#30D158' : '#0A84FF'} stopOpacity={0.32} />
                      <stop offset="95%" stopColor={positive ? '#30D158' : '#0A84FF'} stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                  <XAxis dataKey="date" tick={{ fill: 'rgba(235,235,245,0.45)', fontSize: 11 }} minTickGap={30} axisLine={false} tickLine={false} />
                  <YAxis domain={['auto', 'auto']} tick={{ fill: 'rgba(235,235,245,0.45)', fontSize: 11 }} width={58} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(28,28,30,0.95)',
                      border: '0.5px solid rgba(255,255,255,0.14)',
                      borderRadius: '14px',
                      fontSize: '12px',
                      color: '#fff',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="close"
                    stroke={positive ? '#30D158' : '#0A84FF'}
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#applePriceGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-white/40 text-sm">
                {loadingProfile ? 'Cargando serie histórica...' : 'Sin datos de gráfico'}
              </div>
            )}
          </div>
        </div>

        {/* Quantitative Metrics Card */}
        <div className="xl:col-span-4 apple-glass p-6 flex flex-col justify-between gap-4">
          <div>
            <h3 className="text-[13px] font-medium uppercase tracking-wider text-white/45 mb-3">
              Métricas Fundamentales
            </h3>
            <div className="grid grid-cols-2 gap-2.5">
              {[
                { label: 'Cap. Bursátil', v: fmtCompact(q.marketCap, f?.currency) },
                { label: 'P/E Trailing', v: val.trailingPE ? `${val.trailingPE.toFixed(2)}x` : 'N/D' },
                { label: 'Precio / Libro', v: val.priceToBook ? `${val.priceToBook.toFixed(2)}x` : 'N/D' },
                { label: 'ROE', v: fmtPct(fh.returnOnEquityPct), accent: 'text-[#64D2FF]' },
                { label: 'Margen Neto', v: fmtPct(fh.profitMarginsPct) },
                { label: 'Dividend Yield', v: fmtPct(q.dividendYieldPct), accent: 'text-[#30D158]' },
                { label: 'Volatilidad 1A', v: fmtPct(q.volatilityPct) },
                { label: 'Max Drawdown', v: fmtPct(q.maxDrawdownPct), accent: 'text-[#FF9F0A]' },
              ].map((item) => (
                <div key={item.label} className="apple-tile p-3">
                  <div className="text-[11px] text-white/45">{item.label}</div>
                  <div className={`mt-0.5 text-[14px] font-semibold tabular-nums ${item.accent || 'text-white'}`}>
                    {item.v}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="apple-tile p-4 space-y-2.5 text-[12px]">
            <div className="flex items-center justify-between">
              <span className="text-white/55">Foso Competitivo</span>
              <span className="font-semibold text-[#FF9F0A] tabular-nums">
                {moat ? `${moat.overallScore} / 10` : '—'}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-white/55">Valor Intrínseco FCD</span>
              <span className="font-semibold text-white tabular-nums">
                {dcf?.intrinsicValue ? fmtPrice(dcf.intrinsicValue, f?.currency) : 'N/D'}
              </span>
            </div>
            <div className="flex items-center justify-between pt-2 border-t border-white/[0.07]">
              <span className="text-white/55">Veredicto</span>
              <span
                className={`font-semibold tabular-nums ${
                  dcf?.verdict === 'INFRAVALORADA'
                    ? 'text-[#30D158]'
                    : dcf?.verdict === 'SOBREVALORADA'
                    ? 'text-[#FF453A]'
                    : 'text-[#64D2FF]'
                }`}
              >
                {dcf?.verdict || '—'} ({fmtPct(dcf?.upsidePct, true)})
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* 9-Module Apple Segmented Strip */}
      <div className="apple-glass p-2.5">
        <div className="grid grid-cols-3 sm:grid-cols-5 lg:grid-cols-9 gap-1.5">
          {MODULES_META.map((m) => {
            const active = activeModule === m.id
            return (
              <button
                key={m.id}
                onClick={() => setActiveModule(m.id)}
                className={`px-2.5 py-2.5 rounded-[14px] text-center transition-all ${
                  active
                    ? 'bg-[#0A84FF] text-white shadow-sm'
                    : 'text-white/60 hover:text-white hover:bg-white/[0.06]'
                }`}
              >
                <div className={`text-[10px] font-mono font-semibold ${active ? 'text-white/90' : 'text-white/40'}`}>
                  0{m.id}
                </div>
                <div className="text-[12px] font-medium truncate mt-0.5">{m.short}</div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Active Analysis + Right Visuals */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-8 apple-glass p-7">
          <div className="flex flex-wrap items-start justify-between gap-3 pb-5 border-b border-white/[0.08]">
            <div>
              <div className="flex items-center gap-2 text-[11px] font-medium">
                <span className="px-2.5 py-0.5 rounded-full bg-[#0A84FF]/15 text-[#0A84FF]">
                  Marco {activeModule} de 9
                </span>
                <span className="text-white/45">{currentAnalysis?.modelUsed || 'Cargando...'}</span>
              </div>
              <h3 className="mt-2 text-[22px] font-display font-bold text-white">
                {MODULES_META.find((m) => m.id === activeModule)?.title}
              </h3>
            </div>

            <button
              onClick={() => runModule(activeModule, true)}
              disabled={loadingAnalysis}
              className="px-3.5 py-2 apple-btn-secondary text-[12px] inline-flex items-center gap-1.5"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingAnalysis ? 'animate-spin' : ''}`} />
              Regenerar
            </button>
          </div>

          {currentAnalysis?.aiWarning && (
            <div className="mt-4 p-3 rounded-xl bg-[#FF9F0A]/10 border border-[#FF9F0A]/25 text-[12px] text-[#FF9F0A]">
              {currentAnalysis.aiWarning}
            </div>
          )}

          {currentAnalysis?.highlights?.length > 0 && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 my-5">
              {currentAnalysis.highlights.map((h) => (
                <div key={h.label} className="apple-tile p-3.5">
                  <div className="text-[11px] text-white/45">{h.label}</div>
                  <div className="mt-1 text-[14px] font-semibold text-white tabular-nums">{h.value}</div>
                </div>
              ))}
            </div>
          )}

          {loadingAnalysis || (loadingProfile && !currentAnalysis) ? (
            <div className="py-16 flex flex-col items-center justify-center gap-3 text-white/50">
              <RefreshCw className="w-6 h-6 animate-spin text-[#0A84FF]" />
              <div className="text-[13px]">Ejecutando análisis #{activeModule} sobre {ticker}...</div>
            </div>
          ) : currentAnalysis?.markdown ? (
            <div className="mt-4">
              <MarkdownRenderer content={currentAnalysis.markdown} />
            </div>
          ) : (
            <div className="py-14 flex flex-col items-center justify-center gap-3 text-center">
              <div className="text-[13px] text-white/55">
                No se cargó el contenido del Marco #{activeModule}. No necesitas IA para verlo (funciona con datos en vivo).
              </div>
              <button
                onClick={() => runModule(activeModule, true)}
                className="px-4 py-2 apple-btn-primary text-[12px] inline-flex items-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Cargar Marco #{activeModule} ahora
              </button>
            </div>
          )}
        </div>

        {/* Right Analytics Sidebar */}
        <div className="xl:col-span-4 space-y-6">
          {/* Interactive DCF Calculator */}
          <div className={`apple-glass p-6 ${activeModule === 4 ? 'ring-1 ring-[#0A84FF]' : ''}`}>
            <div className="flex items-center gap-2 mb-4">
              <Calculator className="w-4 h-4 text-[#0A84FF]" />
              <h4 className="font-display font-semibold text-white text-[15px]">
                Calculadora FCD (DCF)
              </h4>
            </div>
            <div className="space-y-4 text-[12px]">
              <div>
                <div className="flex justify-between mb-1.5">
                  <span className="text-white/55">Tasa Descuento (WACC/Ke)</span>
                  <span className="font-semibold text-white tabular-nums">{dcfWacc}%</span>
                </div>
                <input
                  type="range"
                  min="6"
                  max="18"
                  step="0.2"
                  value={dcfWacc}
                  onChange={(e) => setDcfWacc(Number(e.target.value))}
                  className="w-full accent-[#0A84FF]"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1.5">
                  <span className="text-white/55">Crecimiento Anual 5A</span>
                  <span className="font-semibold text-white tabular-nums">{dcfGrowth}%</span>
                </div>
                <input
                  type="range"
                  min="1"
                  max="25"
                  step="0.5"
                  value={dcfGrowth}
                  onChange={(e) => setDcfGrowth(Number(e.target.value))}
                  className="w-full accent-[#FF9F0A]"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1.5">
                  <span className="text-white/55">Crecimiento Terminal (g)</span>
                  <span className="font-semibold text-white tabular-nums">{dcfTgr}%</span>
                </div>
                <input
                  type="range"
                  min="1.5"
                  max="5.5"
                  step="0.1"
                  value={dcfTgr}
                  onChange={(e) => setDcfTgr(Number(e.target.value))}
                  className="w-full accent-[#30D158]"
                />
              </div>

              <button onClick={handleRecalcDcf} className="w-full py-2.5 apple-btn-primary text-[13px]">
                Recalcular Valor Intrínseco
              </button>

              {dcf?.available && (
                <div className="grid grid-cols-3 gap-2 pt-2">
                  <div className="apple-tile p-2.5 text-center">
                    <div className="text-[10px] text-[#FF453A] font-medium">BAJISTA</div>
                    <div className="font-semibold text-[12px] text-white tabular-nums mt-0.5">
                      {fmtPrice(dcf.scenarios?.bear, f?.currency)}
                    </div>
                  </div>
                  <div className="apple-tile p-2.5 text-center border-[#0A84FF]/40">
                    <div className="text-[10px] text-[#0A84FF] font-medium">BASE</div>
                    <div className="font-semibold text-[12px] text-white tabular-nums mt-0.5">
                      {fmtPrice(dcf.scenarios?.base, f?.currency)}
                    </div>
                  </div>
                  <div className="apple-tile p-2.5 text-center">
                    <div className="text-[10px] text-[#30D158] font-medium">ALCISTA</div>
                    <div className="font-semibold text-[12px] text-white tabular-nums mt-0.5">
                      {fmtPrice(dcf.scenarios?.bull, f?.currency)}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Moat Radar */}
          {moat?.pillars && (
            <div className={`apple-glass p-6 ${activeModule === 3 ? 'ring-1 ring-[#FF9F0A]' : ''}`}>
              <div className="flex items-center justify-between mb-2">
                <h4 className="font-display font-semibold text-white text-[15px] flex items-center gap-2">
                  <Shield className="w-4 h-4 text-[#FF9F0A]" />
                  Foso Competitivo
                </h4>
                <span className="text-[13px] font-semibold text-[#FF9F0A] tabular-nums">{moat.overallScore}/10</span>
              </div>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart
                    outerRadius="64%"
                    data={moat.pillars.map((p) => ({
                      ...p,
                      shortLabel: p.pillar
                        .replace('Fortaleza de Marca', 'Marca')
                        .replace('Efectos de Red', 'Efecto Red')
                        .replace('Costos de Cambio', 'Costos Cambio')
                        .replace('Ventaja de Costos', 'Escala')
                        .replace('Tecnología / Patentes', 'Tecnología'),
                    }))}
                  >
                    <PolarGrid stroke="rgba(255,255,255,0.12)" />
                    <PolarAngleAxis dataKey="shortLabel" tick={{ fill: 'rgba(235,235,245,0.75)', fontSize: 11 }} />
                    <PolarRadiusAxis domain={[0, 10]} tick={false} axisLine={false} />
                    <Radar dataKey="score" stroke="#FF9F0A" fill="#FF9F0A" fillOpacity={0.3} isAnimationActive={false} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Peer ROE Comparison */}
          {peers.length > 0 && (
            <div className="apple-glass p-6">
              <h4 className="font-display font-semibold text-white text-[15px] flex items-center gap-2 mb-3">
                <BarChart3 className="w-4 h-4 text-[#64D2FF]" />
                ROE (%) frente a Pares
              </h4>
              <div className="h-44 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={peers}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                    <XAxis dataKey="ticker" tick={{ fill: 'rgba(235,235,245,0.55)', fontSize: 10 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: 'rgba(235,235,245,0.55)', fontSize: 10 }} width={34} axisLine={false} tickLine={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgba(28,28,30,0.95)',
                        border: '0.5px solid rgba(255,255,255,0.14)',
                        borderRadius: '12px',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="roePct" name="ROE %" fill="#0A84FF" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
