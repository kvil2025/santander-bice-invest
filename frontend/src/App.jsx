import React, { useState, useEffect } from 'react'
import {
  LayoutGrid,
  LineChart,
  Layers,
  Briefcase,
  MessageSquare,
  Target,
  SlidersHorizontal,
  X,
  Lock,
  ShieldCheck,
  CheckCircle2,
  Trash2,
} from 'lucide-react'
import { api, getLocalAiConfig, saveLocalAiConfig, clearLocalAiConfig, wipeAllLocalUserData } from './api'
import OverviewTab from './components/OverviewTab'
import WallStreetTerminal from './components/WallStreetTerminal'
import MutualFundsTab from './components/MutualFundsTab'
import PortfolioTab from './components/PortfolioTab'
import CopilotChatTab from './components/CopilotChatTab'
import PredictionsTab from './components/PredictionsTab'

const PROVIDER_MODELS = {
  gemini: [
    { id: 'gemini-4-neon', label: 'Gemini 4 Neon (Recomendado · Rápido)' },
    { id: 'gemini-4-carbon', label: 'Gemini 4 Carbon (Razonamiento profundo)' },
    { id: 'gemini-4-hydrogen', label: 'Gemini 4 Hydrogen (Equilibrado)' },
    { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash (Estándar)' },
    { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash Lite (Ultra rápido)' },
  ],
  claude: [
    { id: 'claude-sonnet-5-5', label: 'Claude Sonnet 5.5 (Recomendado · Equilibrado)' },
    { id: 'claude-opus-5-5', label: 'Claude Opus 5.5 (Análisis institucional)' },
    { id: 'claude-fable-5-2', label: 'Claude Fable 5.2 (Máximo razonamiento)' },
    { id: 'claude-haiku-5-5', label: 'Claude Haiku 5.5 (Ultra rápido)' },
  ],
  openai: [
    { id: 'gpt-6.2-sol', label: 'GPT-6.2 Sol (Recomendado · Equilibrado)' },
    { id: 'gpt-6.2-astra', label: 'GPT-6.2 Astra (Máximo razonamiento)' },
    { id: 'gpt-6.1-terra', label: 'GPT-6.1 Terra (Rápido y preciso)' },
    { id: 'gpt-6-luna', label: 'GPT-6 Luna (Económico)' },
  ],
}

export default function App() {
  const [activeTab, setActiveTab] = useState('overview')
  const [overview, setOverview] = useState(null)
  const [loadingOverview, setLoadingOverview] = useState(true)

  const [selectedTicker, setSelectedTicker] = useState('BSANTANDER.SN')
  const [selectedModule, setSelectedModule] = useState(1)
  const [selectedFundBank, setSelectedFundBank] = useState('all')
  const [portfolioPrefill, setPortfolioPrefill] = useState(null)

  // Client-side BYOK AI settings (stored ONLY in user's browser sessionStorage or localStorage)
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [privacyOpen, setPrivacyOpen] = useState(false)
  const [wipedNotice, setWipedNotice] = useState(false)
  const [aiConfig, setAiConfig] = useState(getLocalAiConfig)
  const [providerInput, setProviderInput] = useState(aiConfig.provider)
  const [modelInput, setModelInput] = useState(aiConfig.model)
  const [storageModeInput, setStorageModeInput] = useState(aiConfig.storageMode || 'session')
  const [apiKeyInput, setApiKeyInput] = useState('')
  const [liveModels, setLiveModels] = useState(null)
  const [testingAi, setTestingAi] = useState(false)
  const [testStatus, setTestStatus] = useState(null)

  const switchTab = (tabId) => {
    setActiveTab(tabId)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  useEffect(() => {
    ;(async () => {
      try {
        const ov = await api.overview()
        setOverview(ov)
      } catch {
        // ignore
      } finally {
        setLoadingOverview(false)
      }
    })()
  }, [])

  const handleOpenStock = (ticker, moduleId = 1) => {
    setSelectedTicker(ticker)
    setSelectedModule(moduleId)
    switchTab('terminal')
  }

  const handleOpenFunds = (bank = 'all') => {
    setSelectedFundBank(bank)
    switchTab('funds')
  }

  const handleAddFundToPortfolio = (prefillObj) => {
    setPortfolioPrefill(prefillObj)
    switchTab('portfolio')
  }

  const handleProviderChange = (prov) => {
    setProviderInput(prov)
    setModelInput(PROVIDER_MODELS[prov][0].id)
    setLiveModels(null)
    setTestStatus(null)
  }

  const handleTestAiKey = async () => {
    const keyToTest = apiKeyInput.trim() || aiConfig.apiKey
    if (!keyToTest) {
      setTestStatus({ ok: false, msg: 'Pega primero tu API Key para probarla.' })
      return
    }
    setTestingAi(true)
    setTestStatus(null)
    try {
      const res = await api.testAiConnection(providerInput, keyToTest)
      if (res.models?.length) {
        setLiveModels(res.models)
        if (!res.models.some((m) => m.id === modelInput)) {
          setModelInput(res.models[0].id)
        }
      }
      setTestStatus({
        ok: true,
        msg: `Conexión válida · ${res.models?.length || 0} modelos vigentes detectados en tu cuenta.`,
      })
    } catch (err) {
      setTestStatus({ ok: false, msg: err.message })
    } finally {
      setTestingAi(false)
    }
  }

  const handleSaveAi = (e) => {
    e.preventDefault()
    const next = {
      provider: providerInput,
      model: modelInput,
      apiKey: apiKeyInput.trim() || aiConfig.apiKey,
      storageMode: storageModeInput,
    }
    saveLocalAiConfig(next)
    setAiConfig(next)
    setApiKeyInput('')
    setTestStatus(null)
    setSettingsOpen(false)
  }

  const handleClearAi = () => {
    clearLocalAiConfig()
    const clean = { provider: 'gemini', model: 'gemini-4-neon', apiKey: '', storageMode: 'session' }
    setAiConfig(clean)
    setProviderInput('gemini')
    setModelInput('gemini-4-neon')
    setStorageModeInput('session')
    setApiKeyInput('')
    setLiveModels(null)
    setTestStatus(null)
  }

  const handleWipeAllData = () => {
    wipeAllLocalUserData()
    handleClearAi()
    setWipedNotice(true)
    setTimeout(() => {
      window.location.reload()
    }, 900)
  }

  const macro = overview?.macro || {}
  const aiConnected = Boolean(aiConfig.apiKey)
  const providerName =
    aiConfig.provider === 'claude' ? 'Claude' : aiConfig.provider === 'openai' ? 'OpenAI' : 'Gemini'

  return (
    <div className="min-h-screen flex flex-col">
      {/* Apple Translucent Top Navigation */}
      <header className="sticky top-0 z-30 bg-black/80 backdrop-blur-2xl border-b border-white/[0.08]">
        {/* Crisp single-line macro ribbon */}
        <div className="border-b border-white/[0.05] bg-black/40 px-4 sm:px-6 py-1.5">
          <div className="max-w-7xl mx-auto flex items-center justify-between gap-4 text-[11px] tabular-nums text-white/55">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 rounded-full bg-[#30D158]" />
              <span className="hidden sm:inline">Mercado en vivo · Chile &amp; Wall Street</span>
              <span className="sm:hidden">En vivo</span>
            </span>
            <div className="flex items-center gap-3">
              <span>
                UF <strong className="text-white font-medium">{macro?.uf?.valor ? `$${Number(macro.uf.valor).toLocaleString('es-CL')}` : '—'}</strong>
              </span>
              <span className="text-white/20">·</span>
              <span>
                USD <strong className="text-white font-medium">{macro?.dolar?.valor ? `$${Number(macro.dolar.valor).toLocaleString('es-CL')}` : '—'}</strong>
              </span>
              <span className="text-white/20">·</span>
              <span>
                TPM <strong className="text-[#64D2FF] font-medium">{macro?.tpm?.valor !== undefined ? `${macro.tpm.valor}%` : '—'}</strong>
              </span>
            </div>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-2.5 flex items-center justify-between gap-3">
          {/* Brand */}
          <button
            onClick={() => setActiveTab('overview')}
            className="flex items-center gap-2.5 text-left shrink-0"
          >
            <div className="h-9 w-9 rounded-[11px] bg-gradient-to-b from-[#2C2C2E] to-[#141416] border border-white/15 flex items-center justify-center shadow-inner">
              <span className="font-display font-bold text-[15px] tracking-tight text-white">A</span>
            </div>
            <div>
              <div className="text-[15px] font-display font-semibold text-white tracking-tight leading-none whitespace-nowrap">
                Aurea Capital
              </div>
              <div className="text-[11px] text-white/45 mt-0.5 whitespace-nowrap">
                Banca Chile &amp; Wall Street
              </div>
            </div>
          </button>

          {/* Apple Segmented Control Navigation */}
          <nav className="hidden lg:flex items-center apple-segmented shrink-0">
            {[
              { id: 'overview', label: 'Resumen', icon: LayoutGrid },
              { id: 'terminal', label: 'Wall St. (9)', icon: LineChart },
              { id: 'funds', label: 'Fondos', icon: Layers },
              { id: 'chat', label: 'Consultor IA', icon: MessageSquare },
              { id: 'predictions', label: 'Predicciones', icon: Target },
              { id: 'portfolio', label: 'Portafolio', icon: Briefcase },
            ].map((tab) => {
              const Icon = tab.icon
              const active = activeTab === tab.id
              return (
                <button
                  key={tab.id}
                  onClick={() => switchTab(tab.id)}
                  className={`px-3 py-1.5 rounded-[11px] text-[12px] font-medium whitespace-nowrap inline-flex items-center gap-1.5 transition-all ${
                    active
                      ? 'bg-[#2C2C2E] text-white shadow-sm'
                      : 'text-white/55 hover:text-white'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5 shrink-0" />
                  {tab.label}
                </button>
              )
            })}
          </nav>

          {/* Privacy Shield + Local BYOK AI Trigger */}
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => setPrivacyOpen(true)}
              title="Centro de Seguridad & Privacidad (Ley 21.719)"
              className="h-9 w-9 rounded-full bg-white/[0.06] border border-white/[0.11] text-[#30D158] hover:bg-white/[0.12] flex items-center justify-center transition-all"
            >
              <ShieldCheck className="w-4 h-4" />
            </button>
            <button
              onClick={() => setSettingsOpen(true)}
              className={`px-3.5 py-2 rounded-full text-[12px] font-medium whitespace-nowrap inline-flex items-center gap-1.5 border transition-all ${
                aiConnected
                  ? 'bg-[#30D158]/12 border-[#30D158]/35 text-[#30D158]'
                  : 'bg-white/[0.06] border-white/[0.11] text-white/85 hover:bg-white/[0.11]'
              }`}
            >
              <SlidersHorizontal className="w-3.5 h-3.5 shrink-0" />
              {aiConnected ? `${providerName} Local` : 'Conectar IA'}
            </button>
          </div>
        </div>

        {/* Mobile / Tablet Segmented Bar */}
        <div className="lg:hidden px-4 pb-3 overflow-x-auto">
          <div className="grid grid-cols-6 gap-1 apple-segmented min-w-[460px]">
            {[
              { id: 'overview', label: 'Resumen' },
              { id: 'terminal', label: 'Wall St.' },
              { id: 'funds', label: 'Fondos' },
              { id: 'chat', label: 'Chat IA' },
              { id: 'predictions', label: 'Predic.' },
              { id: 'portfolio', label: 'Portafolio' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`py-1.5 rounded-[10px] text-[11px] font-medium transition-all ${
                  activeTab === tab.id ? 'bg-[#2C2C2E] text-white' : 'text-white/55'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </header>

      {/* Main Canvas */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-8">
        {activeTab === 'overview' && (
          <OverviewTab
            overview={overview}
            loading={loadingOverview}
            onOpenStock={handleOpenStock}
            onOpenFunds={handleOpenFunds}
          />
        )}
        {activeTab === 'terminal' && (
          <WallStreetTerminal
            initialTicker={selectedTicker}
            initialModule={selectedModule}
            aiConfig={aiConfig}
            onOpenSettings={() => setSettingsOpen(true)}
          />
        )}
        {activeTab === 'funds' && (
          <MutualFundsTab
            initialBank={selectedFundBank}
            onAddToPortfolio={handleAddFundToPortfolio}
          />
        )}
        {activeTab === 'chat' && (
          <CopilotChatTab
            aiConfig={aiConfig}
            onOpenSettings={() => setSettingsOpen(true)}
          />
        )}
        {activeTab === 'predictions' && (
          <PredictionsTab
            aiConfig={aiConfig}
            onOpenStock={handleOpenStock}
          />
        )}
        {activeTab === 'portfolio' && (
          <PortfolioTab
            prefill={portfolioPrefill}
            onClearPrefill={() => setPortfolioPrefill(null)}
            onOpenStock={handleOpenStock}
          />
        )}
      </main>

      {/* Floating Quick-Ask AI Button when outside Chat tab */}
      {activeTab !== 'chat' && (
        <button
          onClick={() => setActiveTab('chat')}
          className="fixed bottom-6 right-6 z-40 px-4 py-3 rounded-full bg-[#0A84FF] hover:brightness-110 active:scale-95 text-white text-[13px] font-semibold shadow-2xl shadow-blue-950/60 border border-white/20 inline-flex items-center gap-2 transition-all"
        >
          <MessageSquare className="w-4 h-4" />
          Consultar IA
        </button>
      )}

      {/* Minimal Apple Footer */}
      <footer className="border-t border-white/[0.06] pt-6 pb-20 sm:pb-8 px-6 text-center text-[11px] text-white/35">
        Aurea Capital · Datos públicos (Yahoo Finance, CMF Chile, Mindicador BCCh). Tus claves IA y tu portafolio se almacenan exclusivamente en tu navegador local (nunca en servidores externos). Uso informativo, no constituye asesoría financiera regulada.
      </footer>

      {/* Apple Sheet Modal: Private Client-Side BYOK AI Settings */}
      {settingsOpen && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-md flex items-center justify-center p-4">
          <div className="apple-glass max-w-md w-full p-6 space-y-5 animate-apple">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="h-8 w-8 rounded-xl bg-[#0A84FF]/15 border border-[#0A84FF]/30 flex items-center justify-center text-[#0A84FF]">
                  <Lock className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="font-display font-semibold text-white text-[16px]">
                    Motor de IA Privado (BYOK)
                  </h3>
                  <p className="text-[11px] text-white/50">Guardado únicamente en tu dispositivo</p>
                </div>
              </div>
              <button
                onClick={() => setSettingsOpen(false)}
                className="h-8 w-8 rounded-full bg-white/[0.08] hover:bg-white/[0.14] flex items-center justify-center text-white/70"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-3.5 rounded-2xl bg-white/[0.04] border border-white/[0.07] text-[12px] text-white/70 leading-relaxed">
              <strong className="text-white">Privacidad garantizada:</strong> tu API Key de{' '}
              <strong className="text-white">Gemini, Claude u OpenAI</strong> se guarda{' '}
              <strong className="text-[#30D158]">solo en el localStorage de tu navegador</strong> (en tu PC o teléfono). Jamás se guarda en Vercel ni en bases de datos compartidas.
            </div>

            {aiConnected && (
              <div className="p-3 rounded-2xl bg-[#30D158]/10 border border-[#30D158]/25 text-[12px] text-[#30D158] flex items-center justify-between gap-2">
                <span className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  {providerName} conectado ({aiConfig.apiKey.slice(0, 6)}...{aiConfig.apiKey.slice(-4)})
                </span>
                <button
                  type="button"
                  onClick={handleClearAi}
                  className="text-[#FF453A] hover:underline inline-flex items-center gap-1 text-[11px] font-medium"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Borrar
                </button>
              </div>
            )}

            <form onSubmit={handleSaveAi} className="space-y-4 text-[13px]">
              {/* Provider Segmented Selector */}
              <div>
                <label className="text-[12px] text-white/55 block mb-1.5">Proveedor de IA</label>
                <div className="grid grid-cols-3 gap-1 apple-segmented">
                  {[
                    { id: 'gemini', label: 'Gemini' },
                    { id: 'claude', label: 'Claude' },
                    { id: 'openai', label: 'OpenAI' },
                  ].map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => handleProviderChange(p.id)}
                      className={`py-2 rounded-[10px] text-[12px] font-medium transition-all ${
                        providerInput === p.id ? 'bg-[#2C2C2E] text-white shadow-sm' : 'text-white/55 hover:text-white'
                      }`}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-[12px] text-white/55">
                    Modelo {liveModels ? '(detectados en tu cuenta)' : '(vigentes Dic 2026)'}
                  </label>
                  <button
                    type="button"
                    onClick={handleTestAiKey}
                    disabled={testingAi}
                    className="text-[11px] font-medium text-[#0A84FF] hover:underline disabled:opacity-50"
                  >
                    {testingAi ? 'Verificando...' : 'Probar clave y listar modelos'}
                  </button>
                </div>
                <select
                  value={modelInput}
                  onChange={(e) => setModelInput(e.target.value)}
                  className="w-full px-3.5 py-2.5 apple-input text-[13px] bg-[#1C1C1E]"
                >
                  {(liveModels || PROVIDER_MODELS[providerInput]).map((m) => (
                    <option key={m.id} value={m.id} className="bg-[#1C1C1E] text-white">
                      {m.label}
                    </option>
                  ))}
                </select>
              </div>

              {testStatus && (
                <div
                  className={`p-3 rounded-xl text-[12px] border ${
                    testStatus.ok
                      ? 'bg-[#30D158]/10 border-[#30D158]/30 text-[#30D158]'
                      : 'bg-[#FF453A]/10 border-[#FF453A]/30 text-[#FF453A]'
                  }`}
                >
                  {testStatus.msg}
                </div>
              )}

              <div>
                <label className="text-[12px] text-white/55 block mb-1.5">
                  API Key ({providerInput === 'gemini' ? 'Google AI Studio' : providerInput === 'claude' ? 'Anthropic Console' : 'OpenAI Platform'})
                </label>
                <input
                  type="password"
                  value={apiKeyInput}
                  onChange={(e) => setApiKeyInput(e.target.value)}
                  placeholder={
                    providerInput === 'gemini'
                      ? 'AIzaSy...'
                      : providerInput === 'claude'
                      ? 'sk-ant-...'
                      : 'sk-...'
                  }
                  className="w-full px-3.5 py-2.5 apple-input font-mono text-[13px]"
                />
              </div>

              <div>
                <label className="text-[12px] text-white/55 block mb-1.5">Retención de la Clave (Seguridad)</label>
                <div className="grid grid-cols-2 gap-1 apple-segmented">
                  <button
                    type="button"
                    onClick={() => setStorageModeInput('session')}
                    className={`py-1.5 rounded-[10px] text-[11px] font-medium transition-all ${
                      storageModeInput === 'session' ? 'bg-[#2C2C2E] text-white shadow-sm' : 'text-white/55 hover:text-white'
                    }`}
                  >
                    Solo esta sesión (Recomendado)
                  </button>
                  <button
                    type="button"
                    onClick={() => setStorageModeInput('local')}
                    className={`py-1.5 rounded-[10px] text-[11px] font-medium transition-all ${
                      storageModeInput === 'local' ? 'bg-[#2C2C2E] text-white shadow-sm' : 'text-white/55 hover:text-white'
                    }`}
                  >
                    Recordar en este PC
                  </button>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setSettingsOpen(false)}
                  className="px-4 py-2.5 apple-btn-secondary text-[13px]"
                >
                  Cancelar
                </button>
                <button type="submit" className="px-5 py-2.5 apple-btn-primary text-[13px]">
                  Guardar en mi dispositivo
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Apple Sheet Modal: Privacy & Security Center (OWASP + Ley 21.719 Chile) */}
      {privacyOpen && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-md flex items-center justify-center p-4">
          <div className="apple-glass max-w-lg w-full p-6 space-y-5 animate-apple">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="h-9 w-9 rounded-xl bg-[#30D158]/15 border border-[#30D158]/30 flex items-center justify-center text-[#30D158]">
                  <ShieldCheck className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-display font-semibold text-white text-[17px]">
                    Centro de Seguridad &amp; Privacidad
                  </h3>
                  <p className="text-[11px] text-white/50">OWASP Hardened · Cumplimiento Ley 21.719 (Chile)</p>
                </div>
              </div>
              <button
                onClick={() => setPrivacyOpen(false)}
                className="h-8 w-8 rounded-full bg-white/[0.08] hover:bg-white/[0.14] flex items-center justify-center text-white/70"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5 text-[12px] text-white/75">
              {[
                {
                  title: 'Cero Credenciales Bancarias',
                  desc: 'Nunca solicitamos RUT, claves de Santander, BICE, Banco de Chile, BCI, Itaú ni coordenadas bancarias. Todos los datos bursátiles y de fondos provienen de registros públicos (Yahoo Finance, CMF Chile, BCCh).',
                },
                {
                  title: 'Claves IA 100% Locales (BYOK Stateless)',
                  desc: 'Tu API Key de Gemini, Claude u OpenAI reside solo en tu navegador (sessionStorage o localStorage). Se transmite cifrada por HTTPS solo durante tu consulta y se descarta inmediatamente en memoria.',
                },
                {
                  title: 'Seguridad Perimetral OWASP',
                  desc: 'Headers HSTS, CSP estricta, X-Frame-Options DENY, CORS restringido al dominio de producción, validación estricta de tickers y rate limiting por IP.',
                },
                {
                  title: 'Derecho de Supresión (Ley 21.719)',
                  desc: 'Tu portafolio, historial de chat y predicciones locales se guardan únicamente en tu dispositivo y puedes eliminarlos por completo en 1 clic.',
                },
              ].map((item) => (
                <div key={item.title} className="apple-tile p-3.5">
                  <div className="font-semibold text-white flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#30D158] shrink-0" />
                    {item.title}
                  </div>
                  <p className="mt-1 text-white/60 leading-relaxed">{item.desc}</p>
                </div>
              ))}
            </div>

            {wipedNotice && (
              <div className="p-3 rounded-xl bg-[#30D158]/15 border border-[#30D158]/30 text-[12px] text-[#30D158]">
                Todos tus datos locales (claves IA, portafolio, chat y predicciones) fueron eliminados de este navegador.
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-white/[0.08]">
              <button
                type="button"
                onClick={handleWipeAllData}
                className="px-4 py-2 rounded-xl bg-[#FF453A]/15 hover:bg-[#FF453A]/25 border border-[#FF453A]/35 text-[#FF453A] text-[12px] font-semibold inline-flex items-center gap-1.5"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Borrar todos mis datos locales
              </button>
              <button
                type="button"
                onClick={() => setPrivacyOpen(false)}
                className="px-5 py-2 apple-btn-primary text-[12px]"
              >
                Entendido
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
