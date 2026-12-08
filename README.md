# Aurea Capital — Santander & BICE Intelligence

Terminal financiero web de estilo **Apple Dark (Liquid Glass HIG)** para evaluar **Banco Santander-Chile (`BSANTANDER.SN`)**, **Banco BICE (`BICE.SN`)**, sus **208 fondos mutuos/inversión CMF** y cualquier acción de Chile (IPSA / `.SN`) o EE.UU. mediante los **9 análisis institucionales estilo Wall Street**.

- **Producción (Vercel):** https://santander-bice-invest.vercel.app
- **Repositorio (GitHub):** https://github.com/kvil2025/santander-bice-invest

## Privacidad BYOK (Bring Your Own Key) & Modelos Vigentes (Dic 2026)
- Las claves de **Google Gemini (`gemini-4-neon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-3.8-flash`)**, **Anthropic Claude (`claude-sonnet-5-5`, `claude-opus-5-5`, `claude-fable-5-2`, `claude-haiku-5-5`)** u **OpenAI (`gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6.1-terra`, `gpt-6-luna`)** se guardan **exclusivamente en el navegador (`localStorage`) del usuario** (en su propio PC o teléfono).
- Incluye botón **"Probar clave y listar modelos"** (`/api/ai/test`) que valida tu clave contra el proveedor en tiempo real y carga automáticamente los modelos habilitados en tu cuenta.
- El backend en Vercel es **100% stateless**: recibe la clave por HTTPS solo durante la petición del usuario, genera el análisis en memoria y nunca la persiste ni la comparte.
- El módulo **Portafolio** también se guarda de manera privada en el navegador de cada usuario y valoriza las acciones en vivo.

## Los 9 Marcos de Análisis Wall Street
1. Análisis Bursátil Integral (Wall Street Equity Research)
2. Análisis Financiero Detallado (5 Años)
3. Ventaja Competitiva (Foso / Moat, 5 pilares + nota 1–10)
4. Valoración estilo Banca de Inversión (P/E relativo + Calculadora FCD/DCF interactiva)
5. Análisis de Riesgos Rankeado (de mayor a menor peligrosidad)
6. Potencial de Crecimiento (5–10 Años, TAM, expansión e IA)
7. Perspectiva del Inversor Institucional (Hedge Fund PM)
8. Debate Alcista vs. Bajista basado en datos
9. Análisis del Informe de Resultados (Earnings Report)

## Desarrollo Local
```bash
# Terminal 1 (Backend FastAPI)
python -m uvicorn api.index:app --host 127.0.0.1 --port 8015

# Terminal 2 (Frontend React + Vite)
cd frontend
npm run dev
```
