import React, { useState, useRef, useEffect } from 'react'
import { Send, Sparkles, Trash2, Lock, RefreshCw } from 'lucide-react'
import { api, getLocalChat, saveLocalChat, getLocalPortfolio } from '../api'
import MarkdownRenderer from './MarkdownRenderer'

const STARTER_PROMPTS = [
  '¿Hoy conviene más invertir en Banco Santander (BSANTANDER.SN) o en Banco BICE (BICE.SN)?',
  'Compara los mejores fondos mutuos de Renta Fija UF de Santander vs. BICE con la TPM actual.',
  '¿Qué fondo Money Market o Corto Plazo me recomiendas revisar en Santander o BICE y qué TAC debería exigir?',
  'Evalúa mi portafolio actual y dime qué riesgos o mejoras ves.',
  '¿Cómo ves el potencial de SQM-B.SN y COPEC.SN para los próximos 12 meses?',
  'Explícame en simple si BSANTANDER.SN está cara o barata frente a Banco de Chile y BCI.',
]

export default function CopilotChatTab({ aiConfig, onOpenSettings }) {
  const [messages, setMessages] = useState(getLocalChat)
  const [input, setInput] = useState('')
  const [focusedTicker, setFocusedTicker] = useState('')
  const [sending, setSending] = useState(false)
  const endRef = useRef(null)

  const aiReady = Boolean(aiConfig?.apiKey)
  const providerName =
    aiConfig?.provider === 'claude' ? 'Claude' : aiConfig?.provider === 'openai' ? 'OpenAI' : 'Gemini'

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const sendMessage = async (textToSend) => {
    const clean = (textToSend ?? input).trim()
    if (!clean || sending) return

    const userTurn = {
      id: Date.now(),
      role: 'user',
      content: clean,
      ts: new Date().toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' }),
    }
    const nextHistory = [...messages, userTurn]
    setMessages(nextHistory)
    saveLocalChat(nextHistory)
    setInput('')
    setSending(true)

    try {
      const res = await api.chat({
        message: clean,
        history: nextHistory.slice(-10).map((m) => ({ role: m.role, content: m.content })),
        focused_ticker: focusedTicker || null,
        portfolio: getLocalPortfolio(),
      })
      const assistantTurn = {
        id: Date.now() + 1,
        role: 'assistant',
        content: res.reply,
        modelUsed: res.modelUsed,
        contextUsed: res.contextUsed,
        ts: new Date().toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' }),
      }
      const updated = [...nextHistory, assistantTurn]
      setMessages(updated)
      saveLocalChat(updated)
    } catch (e) {
      const errTurn = {
        id: Date.now() + 1,
        role: 'assistant',
        content: `No se pudo completar la consulta: ${e.message}`,
        modelUsed: 'Error',
        ts: new Date().toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' }),
      }
      const updated = [...nextHistory, errTurn]
      setMessages(updated)
      saveLocalChat(updated)
    } finally {
      setSending(false)
    }
  }

  const handleClear = () => {
    setMessages([])
    saveLocalChat([])
  }

  return (
    <div className="space-y-5 animate-apple">
      {/* Header Bar */}
      <div className="apple-glass p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-[22px] font-display font-bold text-white">Consultor Financiero IA</h2>
            <span
              className={`px-2.5 py-0.5 rounded-full text-[11px] font-medium ${
                aiReady
                  ? 'bg-[#30D158]/15 text-[#30D158]'
                  : 'bg-[#FF9F0A]/15 text-[#FF9F0A]'
              }`}
            >
              {aiReady ? `${providerName} conectado localmente` : 'Modo Datos en Vivo'}
            </span>
          </div>
          <p className="text-[12px] text-white/50 mt-0.5">
            Pregunta libremente sobre cualquier acción, fondo mutuo de Santander o BICE, macro de Chile o tu propio portafolio.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={focusedTicker}
            onChange={(e) => setFocusedTicker(e.target.value)}
            className="px-3 py-2 apple-input text-[12px] bg-[#1C1C1E]"
          >
            <option value="" className="bg-[#1C1C1E]">Foco automático (detecta del mensaje)</option>
            <option value="BSANTANDER.SN" className="bg-[#1C1C1E]">Foco: Banco Santander (BSANTANDER.SN)</option>
            <option value="BICE.SN" className="bg-[#1C1C1E]">Foco: Banco BICE (BICE.SN)</option>
            <option value="CHILE.SN" className="bg-[#1C1C1E]">Foco: Banco de Chile (CHILE.SN)</option>
            <option value="SQM-B.SN" className="bg-[#1C1C1E]">Foco: SQM-B.SN</option>
            <option value="NVDA" className="bg-[#1C1C1E]">Foco: NVIDIA (NVDA)</option>
          </select>

          {!aiReady && (
            <button onClick={onOpenSettings} className="px-3.5 py-2 apple-btn-primary text-[12px] inline-flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5" />
              Conectar mi IA
            </button>
          )}

          {messages.length > 0 && (
            <button
              onClick={handleClear}
              className="px-3 py-2 apple-btn-secondary text-[12px] inline-flex items-center gap-1.5 text-white/70"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Limpiar
            </button>
          )}
        </div>
      </div>

      {/* Main Chat Container */}
      <div className="apple-glass flex flex-col h-[640px] overflow-hidden">
        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-2xl mx-auto space-y-6">
              <div className="h-14 w-14 rounded-2xl bg-[#0A84FF]/15 border border-[#0A84FF]/30 flex items-center justify-center text-[#0A84FF]">
                <Sparkles className="w-7 h-7" />
              </div>
              <div>
                <h3 className="text-[20px] font-display font-semibold text-white">
                  ¿Qué quieres analizar hoy?
                </h3>
                <p className="text-[13px] text-white/50 mt-1.5 leading-relaxed">
                  Inyecto automáticamente precios en vivo de Yahoo Finance, ratios P/E · ROE · FCD, el catálogo oficial de los +1.000 fondos CMF de 10 bancos/AGF de Chile, la UF/TPM actual y tu portafolio privado.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full text-left">
                {STARTER_PROMPTS.map((q, idx) => (
                  <button
                    key={idx}
                    onClick={() => sendMessage(q)}
                    className="apple-tile p-3.5 text-[12px] text-white/75 hover:text-white hover:bg-white/[0.08] transition-all leading-snug"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m) => {
              const isUser = m.role === 'user'
              return (
                <div key={m.id} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
                  <div
                    className={`max-w-[88%] rounded-[20px] px-5 py-4 ${
                      isUser
                        ? 'bg-[#0A84FF] text-white'
                        : 'bg-white/[0.05] border border-white/[0.08] text-white'
                    }`}
                  >
                    {isUser ? (
                      <p className="text-[14px] leading-relaxed whitespace-pre-wrap">{m.content}</p>
                    ) : (
                      <div>
                        <MarkdownRenderer content={m.content} />
                        <div className="mt-3 pt-2.5 border-t border-white/[0.07] flex flex-wrap items-center justify-between gap-2 text-[10px] text-white/40">
                          <span>{m.modelUsed}</span>
                          {m.contextUsed?.tickers?.length > 0 && (
                            <span className="font-mono">
                              Datos en vivo: {m.contextUsed.tickers.join(', ')}
                              {m.contextUsed.fundsCount ? ` + ${m.contextUsed.fundsCount} fondos CMF` : ''}
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )
            })
          )}

          {sending && (
            <div className="flex justify-start">
              <div className="rounded-[20px] px-5 py-3.5 bg-white/[0.05] border border-white/[0.08] text-[13px] text-white/60 inline-flex items-center gap-2.5">
                <RefreshCw className="w-4 h-4 animate-spin text-[#0A84FF]" />
                Consultando mercado en vivo y redactando respuesta...
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Input Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault()
            sendMessage()
          }}
          className="p-4 border-t border-white/[0.08] bg-black/35 flex items-center gap-2.5"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ej: ¿Qué fondo de renta fija UF en BICE o Santander conviene más hoy con TPM en 4.5%?"
            className="flex-1 px-4 py-3 apple-input text-[14px] placeholder-white/35"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="h-11 px-5 apple-btn-primary text-[13px] inline-flex items-center gap-1.5 disabled:opacity-40"
          >
            <Send className="w-4 h-4" />
            Enviar
          </button>
        </form>
      </div>

      <div className="flex items-center gap-2 text-[11px] text-white/40 px-1">
        <Lock className="w-3.5 h-3.5 text-[#30D158]" />
        Tu historial de consultas y tu API Key se almacenan únicamente en tu navegador local.
      </div>
    </div>
  )
}
