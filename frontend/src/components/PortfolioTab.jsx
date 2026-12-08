import React, { useState, useEffect, useCallback } from 'react'
import { Plus, Trash2, ArrowUpRight, Lock, RefreshCw } from 'lucide-react'
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts'
import { api, fmtPct, fmtPrice, getLocalPortfolio, saveLocalPortfolio } from '../api'

const BANK_OPTIONS = [
  'Santander',
  'BICE',
  'Banco de Chile',
  'BCI',
  'Itaú',
  'Scotiabank',
  'BancoEstado',
  'Security',
  'LarrainVial',
  'Fintual',
  'Otro',
]

const PIE_COLORS = ['#EC0000', '#0A84FF', '#0055A5', '#30D158', '#FF9F0A', '#FF453A', '#F59E0B', '#64D2FF', '#38BDF8', '#22C55E', '#94A3B8']

export default function PortfolioTab({ prefill = null, onClearPrefill, onOpenStock }) {
  const [holdings, setHoldings] = useState(getLocalPortfolio)
  const [livePrices, setLivePrices] = useState({})
  const [usdCLP, setUsdCLP] = useState(1035)
  const [loading, setLoading] = useState(false)

  const [form, setForm] = useState({
    bank: 'Santander',
    asset_type: 'accion',
    symbol_or_run: 'BSANTANDER.SN',
    name: 'Banco Santander-Chile',
    series: '',
    quantity: 10000,
    avg_cost: 75,
    currency: 'CLP',
  })

  useEffect(() => {
    if (prefill) {
      const isFund = prefill.asset_type === 'fondo_mutuo'
      setForm((prev) => ({
        ...prev,
        bank: prefill.bank || prev.bank,
        asset_type: prefill.asset_type || prev.asset_type,
        symbol_or_run: prefill.symbol_or_run || prev.symbol_or_run,
        name: prefill.name || prev.name,
        currency: prefill.currency || prev.currency,
        quantity: isFund ? 100 : prev.quantity,
        avg_cost: isFund ? (prefill.currency === 'USD' ? 100 : 10000) : prev.avg_cost,
      }))
      onClearPrefill?.()
    }
  }, [prefill, onClearPrefill])

  const refreshQuotes = useCallback(async (items) => {
    const tickers = items
      .filter((h) => h.asset_type === 'accion')
      .map((h) => h.symbol_or_run)
    setLoading(true)
    try {
      const res = await api.batchQuotes(tickers)
      setLivePrices(res.prices || {})
      if (res.usdCLP) setUsdCLP(res.usdCLP)
    } catch {
      // ignore
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshQuotes(holdings)
  }, [holdings.length, refreshQuotes])

  const handleAdd = (e) => {
    e.preventDefault()
    const item = {
      id: Date.now(),
      bank: form.bank,
      asset_type: form.asset_type,
      symbol_or_run: form.symbol_or_run.trim().toUpperCase(),
      name: form.name.trim(),
      series: form.series.trim(),
      quantity: Number(form.quantity),
      avg_cost: Number(form.avg_cost),
      currency: form.currency,
    }
    const updated = [item, ...holdings]
    setHoldings(updated)
    saveLocalPortfolio(updated)
    refreshQuotes(updated)
  }

  const handleDelete = (id) => {
    const updated = holdings.filter((h) => h.id !== id)
    setHoldings(updated)
    saveLocalPortfolio(updated)
  }

  // Enrich rows client-side with live Yahoo quotes
  let totalCostCLP = 0
  let totalValCLP = 0
  const enriched = holdings.map((h) => {
    const lp = h.asset_type === 'accion' ? livePrices[h.symbol_or_run]?.price ?? null : null
    const unit = lp !== null ? lp : h.avg_cost
    const cost = h.quantity * h.avg_cost
    const val = h.quantity * unit
    const pnl = val - cost
    const pnlPct = cost > 0 ? (pnl / cost) * 100 : 0
    const fx = h.currency === 'USD' ? usdCLP : 1
    const valCLP = val * fx
    totalCostCLP += cost * fx
    totalValCLP += valCLP
    return { ...h, livePrice: lp, pnl, pnlPct, valueCLP: Math.round(valCLP) }
  })

  const totalPnlCLP = Math.round(totalValCLP - totalCostCLP)
  const totalPnlPct = totalCostCLP > 0 ? ((totalValCLP - totalCostCLP) / totalCostCLP) * 100 : 0

  const byBank = BANK_OPTIONS
    .map((b) => ({
      name: b,
      value: enriched.filter((h) => h.bank === b).reduce((acc, x) => acc + x.valueCLP, 0),
    }))
    .filter((x) => x.value > 0)

  return (
    <div className="space-y-6 animate-apple">
      {/* Privacy Notice Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 rounded-2xl bg-white/[0.04] border border-white/[0.08] text-[12px] text-white/65">
        <span className="flex items-center gap-2">
          <Lock className="w-4 h-4 text-[#30D158] shrink-0" />
          Tu portafolio se guarda <strong className="text-white">exclusivamente en tu navegador local</strong>. Ningún otro usuario puede ver tus posiciones.
        </span>
        <button
          onClick={() => refreshQuotes(holdings)}
          className="text-[#0A84FF] hover:underline inline-flex items-center gap-1 font-medium"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Actualizar precios
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="apple-glass p-6">
          <div className="text-[12px] text-white/45">Patrimonio Total</div>
          <div className="mt-1.5 text-[28px] font-display font-bold text-white tabular-nums">
            ${Math.round(totalValCLP).toLocaleString('es-CL')} <span className="text-[14px] text-white/50">CLP</span>
          </div>
          <div className="mt-1 text-[11px] text-white/40 tabular-nums">USD/CLP: ${usdCLP.toLocaleString('es-CL')}</div>
        </div>
        <div className="apple-glass p-6">
          <div className="text-[12px] text-white/45">Capital Invertido</div>
          <div className="mt-1.5 text-[28px] font-display font-bold text-white/85 tabular-nums">
            ${Math.round(totalCostCLP).toLocaleString('es-CL')} <span className="text-[14px] text-white/50">CLP</span>
          </div>
          <div className="mt-1 text-[11px] text-white/40">
            {enriched.length} {enriched.length === 1 ? 'posición' : 'posiciones'}
          </div>
        </div>
        <div className="apple-glass p-6">
          <div className="text-[12px] text-white/45">Resultado (P&amp;L)</div>
          <div
            className={`mt-1.5 text-[28px] font-display font-bold tabular-nums ${
              totalPnlCLP >= 0 ? 'text-[#30D158]' : 'text-[#FF453A]'
            }`}
          >
            {totalPnlCLP >= 0 ? '+' : ''}${totalPnlCLP.toLocaleString('es-CL')}
          </div>
          <div className="mt-1 text-[12px] text-white/60 tabular-nums">
            Rentabilidad: <strong className="text-white">{fmtPct(totalPnlPct, true)}</strong>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <form onSubmit={handleAdd} className="xl:col-span-4 apple-glass p-6 space-y-3.5">
          <h3 className="font-display font-semibold text-white text-[17px] pb-2 border-b border-white/[0.07]">
            Agregar Posición
          </h3>

          <div className="grid grid-cols-2 gap-3 text-[12px]">
            <div>
              <label className="text-white/50 block mb-1">Banco</label>
              <select
                value={form.bank}
                onChange={(e) => setForm({ ...form, bank: e.target.value })}
                className="w-full px-3 py-2 apple-input bg-[#1C1C1E]"
              >
                {BANK_OPTIONS.map((bk) => (
                  <option key={bk} value={bk} className="bg-[#1C1C1E]">{bk}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-white/50 block mb-1">Tipo</label>
              <select
                value={form.asset_type}
                onChange={(e) => setForm({ ...form, asset_type: e.target.value })}
                className="w-full px-3 py-2 apple-input bg-[#1C1C1E]"
              >
                <option value="accion" className="bg-[#1C1C1E]">Acción (Vivo)</option>
                <option value="fondo_mutuo" className="bg-[#1C1C1E]">Fondo Mutuo</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 text-[12px]">
            <div>
              <label className="text-white/50 block mb-1">Ticker o RUN</label>
              <input
                required
                value={form.symbol_or_run}
                onChange={(e) => setForm({ ...form, symbol_or_run: e.target.value })}
                className="w-full px-3 py-2 apple-input font-mono"
              />
            </div>
            <div>
              <label className="text-white/50 block mb-1">Moneda</label>
              <select
                value={form.currency}
                onChange={(e) => setForm({ ...form, currency: e.target.value })}
                className="w-full px-3 py-2 apple-input bg-[#1C1C1E]"
              >
                <option value="CLP" className="bg-[#1C1C1E]">CLP</option>
                <option value="USD" className="bg-[#1C1C1E]">USD</option>
              </select>
            </div>
          </div>

          <div className="text-[12px]">
            <label className="text-white/50 block mb-1">Instrumento</label>
            <input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full px-3 py-2 apple-input"
            />
          </div>

          <div className="grid grid-cols-3 gap-2.5 text-[12px]">
            <div>
              <label className="text-white/50 block mb-1">Cant.</label>
              <input
                type="number"
                step="any"
                required
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                className="w-full px-2.5 py-2 apple-input tabular-nums"
              />
            </div>
            <div>
              <label className="text-white/50 block mb-1">Costo Unit.</label>
              <input
                type="number"
                step="any"
                required
                value={form.avg_cost}
                onChange={(e) => setForm({ ...form, avg_cost: e.target.value })}
                className="w-full px-2.5 py-2 apple-input tabular-nums"
              />
            </div>
            <div>
              <label className="text-white/50 block mb-1">Serie</label>
              <input
                value={form.series}
                onChange={(e) => setForm({ ...form, series: e.target.value })}
                placeholder="APV / A"
                className="w-full px-2.5 py-2 apple-input"
              />
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-2.5 apple-btn-primary text-[13px] inline-flex items-center justify-center gap-1.5"
          >
            <Plus className="w-4 h-4" />
            Guardar en mi navegador
          </button>
        </form>

        <div className="xl:col-span-8 space-y-6">
          <div className="apple-glass overflow-hidden">
            <div className="px-6 py-4 border-b border-white/[0.07]">
              <h3 className="font-display font-semibold text-white text-[17px]">
                Mis Posiciones Activas
              </h3>
            </div>
            {enriched.length === 0 ? (
              <div className="py-12 text-center text-white/45 text-sm">
                Sin posiciones aún. Agrega tus acciones o fondos de Santander o BICE.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[13px]">
                  <thead>
                    <tr className="border-b border-white/[0.07] text-[11px] uppercase tracking-wider text-white/40">
                      <th className="py-3 px-6">Activo</th>
                      <th className="py-3 px-2 text-right">Cant.</th>
                      <th className="py-3 px-2 text-right">Precio Vivo</th>
                      <th className="py-3 px-2 text-right">Valor CLP</th>
                      <th className="py-3 px-2 text-right">P&amp;L</th>
                      <th className="py-3 px-6 text-right" />
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.06]">
                    {enriched.map((h) => (
                      <tr key={h.id} className="hover:bg-white/[0.03]">
                        <td className="py-3.5 px-6">
                          <div className="flex items-center gap-2.5">
                            <span
                              className="h-2 w-2 rounded-full"
                              style={{ backgroundColor: h.bank === 'Santander' ? '#EC0000' : h.bank === 'BICE' ? '#0A84FF' : '#FF9F0A' }}
                            />
                            <div>
                              <div className="font-medium text-white">{h.name}</div>
                              <div className="text-[11px] text-white/45 font-mono">
                                {h.bank} · {h.symbol_or_run} {h.series ? `(${h.series})` : ''}
                              </div>
                            </div>
                          </div>
                        </td>
                        <td className="py-3.5 px-2 text-right tabular-nums text-white/75">{h.quantity.toLocaleString('es-CL')}</td>
                        <td className="py-3.5 px-2 text-right tabular-nums text-[#64D2FF]">
                          {h.livePrice !== null ? fmtPrice(h.livePrice, h.currency) : 'Manual'}
                        </td>
                        <td className="py-3.5 px-2 text-right tabular-nums font-medium text-white">
                          ${h.valueCLP.toLocaleString('es-CL')}
                        </td>
                        <td
                          className={`py-3.5 px-2 text-right tabular-nums font-medium ${
                            h.pnl >= 0 ? 'text-[#30D158]' : 'text-[#FF453A]'
                          }`}
                        >
                          {fmtPct(h.pnlPct, true)}
                        </td>
                        <td className="py-3.5 px-6 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            {h.asset_type === 'accion' && (
                              <button
                                onClick={() => onOpenStock(h.symbol_or_run, 1)}
                                className="p-1.5 rounded-lg bg-white/[0.07] hover:bg-white/[0.14] text-[#0A84FF]"
                              >
                                <ArrowUpRight className="w-3.5 h-3.5" />
                              </button>
                            )}
                            <button
                              onClick={() => handleDelete(h.id)}
                              className="p-1.5 rounded-lg bg-[#FF453A]/12 hover:bg-[#FF453A]/25 text-[#FF453A]"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {byBank.length > 0 && (
            <div className="apple-glass p-6 flex flex-col sm:flex-row items-center gap-6">
              <div className="h-44 w-44 shrink-0 flex items-center justify-center">
                <PieChart width={176} height={176}>
                  <Pie
                    data={byBank}
                    dataKey="value"
                    nameKey="name"
                    cx={88}
                    cy={88}
                    innerRadius={46}
                    outerRadius={74}
                    paddingAngle={byBank.length > 1 ? 4 : 0}
                    isAnimationActive={false}
                  >
                    {byBank.map((entry, idx) => (
                      <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} stroke="none" />
                    ))}
                  </Pie>
                  <Tooltip formatter={(val) => `$${Number(val).toLocaleString('es-CL')} CLP`} />
                </PieChart>
              </div>
              <div className="space-y-2.5 flex-1">
                <h4 className="font-display font-semibold text-white text-[15px]">Distribución por Banco</h4>
                {byBank.map((b, idx) => (
                  <div key={b.name} className="flex items-center justify-between text-[13px]">
                    <span className="flex items-center gap-2 text-white/70">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }} />
                      {b.name}
                    </span>
                    <span className="font-medium text-white tabular-nums">${b.value.toLocaleString('es-CL')} CLP</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
