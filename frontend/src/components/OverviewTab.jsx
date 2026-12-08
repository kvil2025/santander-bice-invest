import React from 'react'
import {
  TrendingUp,
  TrendingDown,
  ArrowUpRight,
  Layers,
  ChevronRight,
} from 'lucide-react'
import { fmtPrice, fmtCompact, fmtPct } from '../api'

export default function OverviewTab({ overview, loading, onOpenStock, onOpenFunds }) {
  if (loading && !overview) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-10 w-72 rounded-xl bg-white/[0.06]" />
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="apple-glass h-64" />
          <div className="apple-glass h-64" />
        </div>
      </div>
    )
  }

  const banks = overview?.banks || []
  const santander = banks.find((b) => b.ticker === 'BSANTANDER.SN')
  const bice = banks.find((b) => b.ticker === 'BICE.SN')
  const fundsSummary = overview?.fundsSummary || { total: 0, santander: 0, bice: 0 }
  const modules = overview?.modules || []

  const BankHeroCard = ({ bank, dotColor, label, subtitle, fundsCount, onAnalyze, onExploreFunds }) => {
    if (!bank) return null
    const positive = (bank.changePct || 0) >= 0
    return (
      <div className="apple-glass apple-glass-hover p-7 flex flex-col justify-between gap-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 text-[12px] font-medium text-white/60">
              <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: dotColor }} />
              <span>{label}</span>
            </div>
            <h2 className="mt-2 text-[26px] font-display font-bold text-white leading-tight">
              {bank.name}
            </h2>
            <p className="text-[13px] text-white/45 mt-1">{subtitle}</p>
          </div>

          <div className="text-right shrink-0">
            <div className="text-[28px] font-display font-semibold text-white tabular-nums leading-none">
              {fmtPrice(bank.price, bank.currency)}
            </div>
            <div
              className={`inline-flex items-center gap-1 text-[12px] font-medium tabular-nums mt-2 px-2.5 py-0.5 rounded-full ${
                positive
                  ? 'bg-[#30D158]/15 text-[#30D158]'
                  : 'bg-[#FF453A]/15 text-[#FF453A]'
              }`}
            >
              {positive ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
              {fmtPct(bank.changePct, true)}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { k: 'P/E · P/B', v: `${bank.trailingPE ? bank.trailingPE.toFixed(1) + 'x' : 'N/D'} / ${bank.priceToBook ? bank.priceToBook.toFixed(2) + 'x' : 'N/D'}` },
            { k: 'ROE', v: fmtPct(bank.roePct), cls: 'text-[#64D2FF]' },
            { k: 'Dividendo', v: fmtPct(bank.dividendYieldPct), cls: 'text-[#30D158]' },
            { k: 'Foso (Moat)', v: `${bank.moatScore} / 10`, cls: 'text-[#FF9F0A]' },
          ].map((m) => (
            <div key={m.k} className="apple-tile p-3.5">
              <div className="text-[11px] text-white/45">{m.k}</div>
              <div className={`mt-1 text-[15px] font-semibold tabular-nums ${m.cls || 'text-white'}`}>
                {m.v}
              </div>
            </div>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-white/[0.07]">
          <div className="text-[12px] text-white/55 tabular-nums">
            FCD: <span className="text-white font-medium">{bank.dcfVerdict}</span> ({fmtPct(bank.dcfUpsidePct, true)}) ·{' '}
            <span className="text-white font-medium">{fundsCount}</span> fondos CMF
          </div>
          <div className="flex items-center gap-2">
            <button onClick={onExploreFunds} className="px-3.5 py-2 apple-btn-secondary text-[12px]">
              Ver Fondos
            </button>
            <button
              onClick={onAnalyze}
              className="px-4 py-2 apple-btn-primary text-[12px] inline-flex items-center gap-1"
            >
              Analizar (9)
              <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-8 animate-apple">
      {/* Apple Large Title Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[13px] font-medium text-[#0A84FF]">Inteligencia Financiera · Banca Chile &amp; Wall Street</p>
          <h1 className="mt-1 text-[34px] sm:text-[40px] font-display font-bold text-white leading-[1.1]">
            Plaza Bancaria Chile
          </h1>
          <p className="mt-1.5 text-[13px] text-white/50">
            Santander · BICE · Banco de Chile · BCI · Itaú · Scotiabank · BancoEstado · Security · LarrainVial · Fintual
          </p>
        </div>
        <button
          onClick={() => onOpenFunds('all')}
          className="px-4 py-2.5 apple-btn-secondary text-[13px] inline-flex items-center gap-2"
        >
          <Layers className="w-4 h-4 text-[#64D2FF]" />
          Explorar {fundsSummary.total?.toLocaleString('es-CL')} Fondos CMF ({fundsSummary.banksCount || 10} Bancos/AGF)
        </button>
      </div>

      {/* Multi-Bank AGF Quick Strip */}
      {fundsSummary.byBank?.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {fundsSummary.byBank.map((bk) => (
            <button
              key={bk.bank}
              onClick={() => onOpenFunds(bk.bank)}
              className="px-3 py-1.5 rounded-full bg-white/[0.04] hover:bg-white/[0.09] border border-white/[0.08] text-[12px] text-white/80 hover:text-white inline-flex items-center gap-2 transition-all"
            >
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: bk.color }} />
              <span className="font-medium">{bk.bank}</span>
              <span className="text-[11px] text-white/45 tabular-nums">{bk.count}</span>
            </button>
          ))}
        </div>
      )}

      {/* Dual Bank Hero Cards */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <BankHeroCard
          bank={santander}
          dotColor="#EC0000"
          label="BSANTANDER.SN · Bolsa de Santiago"
          subtitle="Santander Asset Management AGF · Santander Corredores"
          fundsCount={fundsSummary.santander}
          onAnalyze={() => onOpenStock('BSANTANDER.SN', 1)}
          onExploreFunds={() => onOpenFunds('Santander')}
        />
        <BankHeroCard
          bank={bice}
          dotColor="#0A84FF"
          label="BICE.SN · Bolsa de Santiago"
          subtitle="BICE Inversiones AGF · BICE Inversiones Corredores"
          fundsCount={fundsSummary.bice}
          onAnalyze={() => onOpenStock('BICE.SN', 1)}
          onExploreFunds={() => onOpenFunds('BICE')}
        />
      </div>

      {/* Grouped Table: Banking Peers */}
      <div className="apple-glass overflow-hidden">
        <div className="px-6 py-5 border-b border-white/[0.07] flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-[18px] font-display font-semibold text-white">
              Comparativa Bancaria en Vivo
            </h3>
            <p className="text-[12px] text-white/45 mt-0.5">
              Haz clic en cualquier entidad para abrir su terminal completo de 9 análisis Wall Street
            </p>
          </div>
          <span className="text-[11px] text-white/40">Fuente: Yahoo Finance</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-white/[0.07] text-[11px] font-medium uppercase tracking-wider text-white/40">
                <th className="py-3.5 px-6">Entidad</th>
                <th className="py-3.5 px-3 text-right">Precio</th>
                <th className="py-3.5 px-3 text-right">12 Meses</th>
                <th className="py-3.5 px-3 text-right">Cap. Bursátil</th>
                <th className="py-3.5 px-3 text-right">P/E</th>
                <th className="py-3.5 px-3 text-right">P/B</th>
                <th className="py-3.5 px-3 text-right">ROE</th>
                <th className="py-3.5 px-3 text-right">Div. Yield</th>
                <th className="py-3.5 px-6 text-right">Foso / FCD</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06] text-[13px]">
              {banks.map((b) => (
                <tr
                  key={b.ticker}
                  onClick={() => onOpenStock(b.ticker, 1)}
                  className="cursor-pointer hover:bg-white/[0.04] transition-colors"
                >
                  <td className="py-4 px-6">
                    <div className="flex items-center gap-3">
                      <span
                        className="h-2.5 w-2.5 rounded-full shrink-0"
                        style={{
                          backgroundColor:
                            b.ticker.includes('SANTANDER') || b.ticker === 'BSAC'
                              ? '#EC0000'
                              : b.ticker === 'BICE.SN'
                              ? '#0A84FF'
                              : 'rgba(255,255,255,0.35)',
                        }}
                      />
                      <div>
                        <div className="font-medium text-white">{b.name}</div>
                        <div className="text-[11px] font-mono text-white/45">{b.ticker}</div>
                      </div>
                    </div>
                  </td>
                  <td className="py-4 px-3 text-right font-medium text-white tabular-nums">
                    {fmtPrice(b.price, b.currency)}
                  </td>
                  <td
                    className={`py-4 px-3 text-right font-medium tabular-nums ${
                      (b.return1YPct || 0) >= 0 ? 'text-[#30D158]' : 'text-[#FF453A]'
                    }`}
                  >
                    {fmtPct(b.return1YPct, true)}
                  </td>
                  <td className="py-4 px-3 text-right text-white/70 tabular-nums">
                    {fmtCompact(b.marketCap, b.currency)}
                  </td>
                  <td className="py-4 px-3 text-right text-white/85 tabular-nums">
                    {b.trailingPE ? `${b.trailingPE.toFixed(2)}x` : 'N/D'}
                  </td>
                  <td className="py-4 px-3 text-right text-white/85 tabular-nums">
                    {b.priceToBook ? `${b.priceToBook.toFixed(2)}x` : 'N/D'}
                  </td>
                  <td className="py-4 px-3 text-right font-medium text-[#64D2FF] tabular-nums">
                    {fmtPct(b.roePct)}
                  </td>
                  <td className="py-4 px-3 text-right font-medium text-[#30D158] tabular-nums">
                    {fmtPct(b.dividendYieldPct)}
                  </td>
                  <td className="py-4 px-6 text-right">
                    <span className="inline-flex items-center gap-1.5 text-[12px] tabular-nums px-2.5 py-1 rounded-full bg-white/[0.06] text-white/85">
                      <span className="text-[#FF9F0A] font-semibold">{b.moatScore}/10</span>
                      <span className="text-white/25">·</span>
                      <span>{b.dcfVerdict}</span>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 9 Institutional Wall Street Frameworks Grid */}
      <div className="space-y-4">
        <div>
          <h3 className="text-[20px] font-display font-semibold text-white">
            9 Marcos de Análisis Institucional Wall Street
          </h3>
          <p className="text-[13px] text-white/50 mt-0.5">
            Selecciona cualquier módulo para evaluar Santander, BICE, acciones IPSA o globales
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((m) => (
            <button
              key={m.id}
              onClick={() => onOpenStock('BSANTANDER.SN', m.id)}
              className="apple-glass apple-glass-hover p-5 text-left flex items-start justify-between gap-3 group"
            >
              <div>
                <div className="text-[11px] font-mono text-[#0A84FF] font-medium">
                  0{m.id}
                </div>
                <div className="mt-1.5 text-[15px] font-display font-semibold text-white">
                  {m.title}
                </div>
                <div className="mt-1 text-[12px] text-white/50 leading-relaxed">
                  {m.subtitle}
                </div>
              </div>
              <ChevronRight className="w-4 h-4 text-white/30 group-hover:text-white group-hover:translate-x-0.5 transition-all shrink-0 mt-1" />
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
