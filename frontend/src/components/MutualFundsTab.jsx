import React, { useState, useEffect, useCallback } from 'react'
import {
  Search,
  ExternalLink,
  CheckCircle2,
  AlertTriangle,
  SlidersHorizontal,
  PlusCircle,
  Scale,
  X,
} from 'lucide-react'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts'
import { api } from '../api'

export default function MutualFundsTab({ initialBank = 'all', onAddToPortfolio }) {
  const [bankFilter, setBankFilter] = useState(initialBank)
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [query, setQuery] = useState('')
  const [funds, setFunds] = useState([])
  const [bankSummary, setBankSummary] = useState([])
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(false)

  const [selectedFund, setSelectedFund] = useState(null)
  const [compareFund, setCompareFund] = useState(null)
  const [evaluation, setEvaluation] = useState(null)
  const [comparison, setComparison] = useState(null)
  const [loadingEval, setLoadingEval] = useState(false)

  const [investmentClp, setInvestmentClp] = useState(10000000)
  const [horizonYears, setHorizonYears] = useState(5)
  const [customTac, setCustomTac] = useState('')
  const [customGross, setCustomGross] = useState('')

  useEffect(() => {
    setBankFilter(initialBank)
  }, [initialBank])

  const loadFunds = useCallback(async () => {
    setLoading(true)
    try {
      const res = await api.listFunds({ bank: bankFilter, asset_class: categoryFilter, q: query })
      setFunds(res.funds || [])
      if (res.categories?.length) setCategories(res.categories)
      if (res.summary?.byBank?.length) setBankSummary(res.summary.byBank)
      if (!selectedFund && res.funds?.length) setSelectedFund(res.funds[0])
    } catch {
      // ignore
    } finally {
      setLoading(false)
    }
  }, [bankFilter, categoryFilter, query, selectedFund])

  useEffect(() => {
    const t = setTimeout(() => {
      loadFunds()
    }, 180)
    return () => clearTimeout(t)
  }, [bankFilter, categoryFilter, query])

  const runEval = useCallback(
    async (fundObj) => {
      if (!fundObj) return
      setLoadingEval(true)
      try {
        const res = await api.evaluateFund({
          fund_id: fundObj.id,
          investment_clp: Number(investmentClp) || 10000000,
          horizon_years: Number(horizonYears) || 5,
          custom_tac_pct: customTac !== '' ? Number(customTac) : null,
          expected_gross_return_pct: customGross !== '' ? Number(customGross) : null,
        })
        setEvaluation(res)
      } catch {
        // ignore
      } finally {
        setLoadingEval(false)
      }
    },
    [investmentClp, horizonYears, customTac, customGross]
  )

  const runCompare = useCallback(
    async (fundA, fundB) => {
      if (!fundA || !fundB) {
        setComparison(null)
        return
      }
      try {
        const res = await api.compareFunds({
          fund_id_a: fundA.id,
          fund_id_b: fundB.id,
          investment_clp: Number(investmentClp) || 10000000,
          horizon_years: Number(horizonYears) || 5,
        })
        setComparison(res)
      } catch {
        setComparison(null)
      }
    },
    [investmentClp, horizonYears]
  )

  useEffect(() => {
    if (selectedFund) runEval(selectedFund)
  }, [selectedFund])

  useEffect(() => {
    if (selectedFund && compareFund) runCompare(selectedFund, compareFund)
    else setComparison(null)
  }, [selectedFund, compareFund, runCompare])

  const riskBadge = (lvl) => {
    if (lvl <= 2) return 'bg-[#30D158]/15 text-[#30D158]'
    if (lvl <= 4) return 'bg-[#FF9F0A]/15 text-[#FF9F0A]'
    return 'bg-[#FF453A]/15 text-[#FF453A]'
  }

  return (
    <div className="space-y-6 animate-apple">
      <div className="apple-glass p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-[24px] font-display font-bold text-white">
              Fondos Mutuos &amp; Inversión — Toda la Plaza Chile (CMF)
            </h2>
            <p className="text-[13px] text-white/50 mt-0.5">
              Catálogo oficial de los 10 principales bancos y AGFs de Chile · Simulador de comisiones (TAC) y comparador lado a lado
            </p>
          </div>
          {compareFund && (
            <button
              onClick={() => setCompareFund(null)}
              className="px-3.5 py-2 rounded-full bg-[#0A84FF]/15 border border-[#0A84FF]/40 text-[#0A84FF] text-[12px] font-medium inline-flex items-center gap-1.5"
            >
              <Scale className="w-3.5 h-3.5" />
              Comparando vs {compareFund.bank} ({compareFund.run})
              <X className="w-3.5 h-3.5 ml-1" />
            </button>
          )}
        </div>

        {/* All 10 Chilean Bank / AGF Filter Pills */}
        <div className="flex flex-wrap gap-1.5">
          <button
            onClick={() => setBankFilter('all')}
            className={`px-3 py-1.5 rounded-full text-[12px] font-medium border transition-all ${
              bankFilter === 'all'
                ? 'bg-[#0A84FF] border-[#0A84FF] text-white'
                : 'bg-white/[0.04] border-white/[0.08] text-white/65 hover:text-white'
            }`}
          >
            Todos ({bankSummary.reduce((a, b) => a + b.count, 0) || funds.length})
          </button>
          {bankSummary.map((b) => (
            <button
              key={b.bank}
              onClick={() => setBankFilter(b.bank)}
              className={`px-3 py-1.5 rounded-full text-[12px] font-medium border inline-flex items-center gap-1.5 transition-all ${
                bankFilter === b.bank
                  ? 'bg-[#0A84FF] border-[#0A84FF] text-white'
                  : 'bg-white/[0.04] border-white/[0.08] text-white/70 hover:text-white'
              }`}
            >
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: bankFilter === b.bank ? '#FFFFFF' : b.color }}
              />
              {b.bank}
              <span className="text-[10px] opacity-70 tabular-nums">{b.count}</span>
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="md:col-span-7 relative">
            <Search className="w-4 h-4 text-white/40 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Buscar por banco, nombre, RUN CMF o estrategia (ej. Money Market, UF, Acciones, Banchile, BCI, 8385)..."
              className="w-full pl-10 pr-4 py-2.5 apple-input text-[13px] placeholder-white/35"
            />
          </div>
          <div className="md:col-span-5">
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="w-full px-3.5 py-2.5 apple-input text-[13px] bg-[#1C1C1E]"
            >
              <option value="all" className="bg-[#1C1C1E]">
                Todas las categorías ({funds.length} fondos mostrados)
              </option>
              {categories.map((cat) => (
                <option key={cat} value={cat} className="bg-[#1C1C1E]">
                  {cat}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Multi-Bank Side-by-Side Comparison Banner (when active) */}
      {comparison && (
        <div className="apple-glass p-6 space-y-4 border border-[#0A84FF]/40">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Scale className="w-5 h-5 text-[#0A84FF]" />
              <h3 className="font-display font-bold text-white text-[18px]">
                Comparador Multi-Banco: {comparison.evalA.fund.bank} vs. {comparison.evalB.fund.bank}
              </h3>
            </div>
            <button onClick={() => setCompareFund(null)} className="text-[12px] text-white/55 hover:text-white">
              Cerrar comparador
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-[12px]">
            <div className="apple-tile p-4">
              <div className="text-[10px] uppercase text-[#0A84FF] font-semibold">Fondo A · {comparison.evalA.fund.bank}</div>
              <div className="mt-1 font-semibold text-white">{comparison.evalA.fund.name}</div>
              <div className="mt-2 space-y-1 text-white/70 tabular-nums">
                <div>TAC est.: <strong className="text-white">{comparison.evalA.assumptions.tacPct}%</strong> · Riesgo {comparison.evalA.fund.riskLevel}/7</div>
                <div>Valor Final Neto: <strong className="text-[#30D158]">${comparison.evalA.metrics.finalNetCLP.toLocaleString('es-CL')}</strong></div>
                <div>Costo TAC {horizonYears}A: <strong className="text-[#FF453A]">-${comparison.evalA.metrics.totalFeeDragCLP.toLocaleString('es-CL')}</strong></div>
              </div>
            </div>

            <div className="apple-tile p-4">
              <div className="text-[10px] uppercase text-[#FF9F0A] font-semibold">Fondo B · {comparison.evalB.fund.bank}</div>
              <div className="mt-1 font-semibold text-white">{comparison.evalB.fund.name}</div>
              <div className="mt-2 space-y-1 text-white/70 tabular-nums">
                <div>TAC est.: <strong className="text-white">{comparison.evalB.assumptions.tacPct}%</strong> · Riesgo {comparison.evalB.fund.riskLevel}/7</div>
                <div>Valor Final Neto: <strong className="text-[#30D158]">${comparison.evalB.metrics.finalNetCLP.toLocaleString('es-CL')}</strong></div>
                <div>Costo TAC {horizonYears}A: <strong className="text-[#FF453A]">-${comparison.evalB.metrics.totalFeeDragCLP.toLocaleString('es-CL')}</strong></div>
              </div>
            </div>

            <div className="apple-tile p-4 flex flex-col justify-between bg-[#0A84FF]/10 border-[#0A84FF]/30">
              <div className="text-[10px] uppercase text-[#64D2FF] font-semibold">Diferencia en {horizonYears} Años</div>
              <div className="my-2">
                <div className="text-[22px] font-display font-bold text-[#30D158] tabular-nums">
                  +${comparison.comparison.netAdvantageCLP.toLocaleString('es-CL')} CLP
                </div>
                <div className="text-[11px] text-white/65 mt-0.5">
                  Ventaja estimada de <strong className="text-white">{comparison.comparison.higherNetFund}</strong> (menor TAC: {comparison.comparison.lowerFeeBank})
                </div>
              </div>
              <div className="text-[11px] text-white/50">
                Ahorro directo en comisiones: ${comparison.comparison.feeSavingsCLP.toLocaleString('es-CL')} CLP
              </div>
            </div>
          </div>

          <div className="h-44 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={comparison.projection}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="year" tickFormatter={(v) => `Año ${v}`} tick={{ fill: 'rgba(235,235,245,0.5)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tickFormatter={(v) => `${(v / 1e6).toFixed(1)}M`} tick={{ fill: 'rgba(235,235,245,0.5)', fontSize: 11 }} width={48} axisLine={false} tickLine={false} />
                <Tooltip formatter={(val) => `$${Number(val).toLocaleString('es-CL')} CLP`} contentStyle={{ backgroundColor: 'rgba(28,28,30,0.95)', border: '0.5px solid rgba(255,255,255,0.14)', borderRadius: '12px', fontSize: '12px' }} />
                <Area type="monotone" dataKey="fundANet" name={`A: ${comparison.evalA.fund.bank}`} stroke="#0A84FF" fill="#0A84FF" fillOpacity={0.16} isAnimationActive={false} />
                <Area type="monotone" dataKey="fundBNet" name={`B: ${comparison.evalB.fund.bank}`} stroke="#FF9F0A" fill="#FF9F0A" fillOpacity={0.16} isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-6 apple-glass p-3.5 max-h-[760px] overflow-y-auto space-y-2">
          {loading ? (
            <div className="py-12 text-center text-white/45 text-sm">Cargando catálogo oficial CMF (10 bancos/AGF)...</div>
          ) : funds.length === 0 ? (
            <div className="py-12 text-center text-white/45 text-sm">No se encontraron fondos.</div>
          ) : (
            funds.slice(0, 150).map((f) => {
              const active = selectedFund?.id === f.id
              const isCompared = compareFund?.id === f.id
              return (
                <div
                  key={f.id}
                  onClick={() => {
                    setSelectedFund(f)
                    setCustomTac('')
                    setCustomGross('')
                  }}
                  className={`w-full text-left p-4 rounded-2xl border transition-all cursor-pointer ${
                    active
                      ? 'bg-white/[0.10] border-[#0A84FF]/70'
                      : isCompared
                      ? 'bg-[#FF9F0A]/10 border-[#FF9F0A]/50'
                      : 'bg-white/[0.025] border-white/[0.06] hover:bg-white/[0.05]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-white/70">
                      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: f.bankColor || '#0A84FF' }} />
                      {f.bank} · RUN {f.run}
                    </span>
                    <div className="flex items-center gap-1.5">
                      {!active && selectedFund && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation()
                            setCompareFund(isCompared ? null : f)
                          }}
                          className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-white/[0.07] hover:bg-[#0A84FF] text-white/75 hover:text-white transition-all"
                        >
                          {isCompared ? 'Comparando ✓' : 'Comparar'}
                        </button>
                      )}
                      <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${riskBadge(f.riskLevel)}`}>
                        Riesgo {f.riskLevel}/7
                      </span>
                    </div>
                  </div>
                  <div className="mt-2 font-display font-semibold text-[14px] text-white leading-snug">
                    {f.name}
                  </div>
                  <div className="mt-1.5 flex flex-wrap items-center gap-2.5 text-[11px] text-white/45 tabular-nums">
                    <span>{f.assetClass}</span>
                    <span>·</span>
                    <span>{f.currency}</span>
                    <span>·</span>
                    <span>TAC ref. {f.typicalTacMin}%–{f.typicalTacMax}%</span>
                  </div>
                </div>
              )
            })
          )}
          {funds.length > 150 && (
            <div className="py-3 text-center text-[11px] text-white/45">
              Mostrando 150 de {funds.length} fondos — usa el buscador o filtros por banco/categoría para afinar.
            </div>
          )}
        </div>

        <div className="xl:col-span-6">
          {selectedFund ? (
            <div className="apple-glass p-6 space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 pb-4 border-b border-white/[0.08]">
                <div>
                  <div className="text-[11px] font-mono text-[#0A84FF]">
                    {selectedFund.agf} · RUN {selectedFund.run}
                  </div>
                  <h3 className="mt-1 text-[19px] font-display font-bold text-white leading-snug">
                    {selectedFund.name}
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-white/60">
                    <span className="px-2.5 py-0.5 rounded-full bg-white/[0.06]">{selectedFund.assetClass}</span>
                    <span className="px-2.5 py-0.5 rounded-full bg-white/[0.06]">{selectedFund.currency}</span>
                    <span className="px-2.5 py-0.5 rounded-full bg-white/[0.06]">{selectedFund.liquidity}</span>
                  </div>
                </div>
                <div className="flex gap-2">
                  <a
                    href={selectedFund.cmfUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="px-3 py-1.5 apple-btn-secondary text-[12px] inline-flex items-center gap-1"
                  >
                    CMF
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                  <button
                    onClick={() =>
                      onAddToPortfolio({
                        bank: selectedFund.bank,
                        asset_type: 'fondo_mutuo',
                        symbol_or_run: selectedFund.run,
                        name: selectedFund.name,
                        currency: selectedFund.currency === 'USD' ? 'USD' : 'CLP',
                      })
                    }
                    className="px-3.5 py-1.5 apple-btn-primary text-[12px] inline-flex items-center gap-1"
                  >
                    <PlusCircle className="w-3.5 h-3.5" />
                    Agregar
                  </button>
                </div>
              </div>

              <div className="apple-tile p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[12px] font-medium text-white/80 flex items-center gap-1.5">
                    <SlidersHorizontal className="w-3.5 h-3.5 text-[#0A84FF]" />
                    Simulador de Comisiones (TAC)
                  </span>
                  <button onClick={() => runEval(selectedFund)} className="px-3 py-1 apple-btn-primary text-[11px]">
                    Simular
                  </button>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-[12px]">
                  <div>
                    <label className="text-white/45 text-[11px] block mb-1">Monto (CLP)</label>
                    <input
                      type="number"
                      value={investmentClp}
                      onChange={(e) => setInvestmentClp(e.target.value)}
                      className="w-full px-2.5 py-1.5 apple-input tabular-nums text-[12px]"
                    />
                  </div>
                  <div>
                    <label className="text-white/45 text-[11px] block mb-1">Años</label>
                    <input
                      type="number"
                      min="1"
                      max="25"
                      value={horizonYears}
                      onChange={(e) => setHorizonYears(e.target.value)}
                      className="w-full px-2.5 py-1.5 apple-input tabular-nums text-[12px]"
                    />
                  </div>
                  <div>
                    <label className="text-white/45 text-[11px] block mb-1">TAC Serie (%)</label>
                    <input
                      type="number"
                      step="0.05"
                      placeholder={String(evaluation?.assumptions?.tacPct || '')}
                      value={customTac}
                      onChange={(e) => setCustomTac(e.target.value)}
                      className="w-full px-2.5 py-1.5 apple-input tabular-nums text-[12px]"
                    />
                  </div>
                  <div>
                    <label className="text-white/45 text-[11px] block mb-1">Retorno Bruto %</label>
                    <input
                      type="number"
                      step="0.2"
                      placeholder={String(evaluation?.assumptions?.expectedGrossReturnPct || '')}
                      value={customGross}
                      onChange={(e) => setCustomGross(e.target.value)}
                      className="w-full px-2.5 py-1.5 apple-input tabular-nums text-[12px]"
                    />
                  </div>
                </div>
              </div>

              {evaluation && !loadingEval && (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                    <div className="apple-tile p-3">
                      <div className="text-[10px] text-white/45">Valor Final Neto</div>
                      <div className="mt-1 text-[13px] font-semibold text-[#30D158] tabular-nums">
                        ${evaluation.metrics.finalNetCLP.toLocaleString('es-CL')}
                      </div>
                    </div>
                    <div className="apple-tile p-3">
                      <div className="text-[10px] text-white/45">Costo TAC</div>
                      <div className="mt-1 text-[13px] font-semibold text-[#FF453A] tabular-nums">
                        -${evaluation.metrics.totalFeeDragCLP.toLocaleString('es-CL')}
                      </div>
                    </div>
                    <div className="apple-tile p-3">
                      <div className="text-[10px] text-white/45">% Ganancia en Fee</div>
                      <div className="mt-1 text-[13px] font-semibold text-[#FF9F0A] tabular-nums">
                        {evaluation.metrics.feeShareOfGrossProfitPct}%
                      </div>
                    </div>
                    <div className="apple-tile p-3">
                      <div className="text-[10px] text-white/45">Eficiencia</div>
                      <div className="mt-1 text-[13px] font-semibold text-[#64D2FF] tabular-nums">
                        {evaluation.metrics.efficiencyScore}/10
                      </div>
                    </div>
                  </div>

                  <div className="h-52 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={evaluation.projection}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                        <XAxis dataKey="year" tickFormatter={(v) => `Año ${v}`} tick={{ fill: 'rgba(235,235,245,0.45)', fontSize: 11 }} axisLine={false} tickLine={false} />
                        <YAxis tickFormatter={(v) => `${(v / 1e6).toFixed(1)}M`} tick={{ fill: 'rgba(235,235,245,0.45)', fontSize: 11 }} width={48} axisLine={false} tickLine={false} />
                        <Tooltip
                          formatter={(val) => `$${Number(val).toLocaleString('es-CL')} CLP`}
                          contentStyle={{
                            backgroundColor: 'rgba(28,28,30,0.95)',
                            border: '0.5px solid rgba(255,255,255,0.14)',
                            borderRadius: '12px',
                            fontSize: '12px',
                          }}
                        />
                        <Area type="monotone" dataKey="grossCLP" name="Sin Comisión" stroke="rgba(255,255,255,0.4)" fill="rgba(255,255,255,0.04)" strokeDasharray="4 4" isAnimationActive={false} />
                        <Area type="monotone" dataKey="lowFeeBenchmarkCLP" name="Referencia Bajo Costo (0.49%)" stroke="#0A84FF" fill="#0A84FF" fillOpacity={0.12} isAnimationActive={false} />
                        <Area type="monotone" dataKey="netCLP" name="Neto Fondo Actual" stroke="#30D158" fill="#30D158" fillOpacity={0.2} isAnimationActive={false} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="apple-tile p-4 space-y-2.5 text-[12px]">
                    <div className="font-medium text-white flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4 text-[#FF9F0A] shrink-0" />
                      {evaluation.metrics.feeVerdict}
                    </div>
                    <p className="text-white/65 leading-relaxed">{evaluation.macroAnalysis}</p>
                    <ul className="space-y-1.5 pt-2.5 border-t border-white/[0.07]">
                      {evaluation.checklist.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2 text-white/70">
                          <CheckCircle2 className="w-3.5 h-3.5 text-[#30D158] mt-0.5 shrink-0" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </>
              )}
            </div>
          ) : (
            <div className="apple-glass p-10 text-center text-white/45 text-sm">
              Selecciona un fondo para evaluarlo o compáralo con otro banco.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
