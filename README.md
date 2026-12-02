# Aurea Capital · Santander & BICE Intelligence Terminal

Aplicación web local de análisis bursátil institucional y evaluación de fondos mutuos de **Banco Santander-Chile** y **Banco BICE**.

## Módulos Incluidos

1. **Resumen Ejecutivo & Comparativa Bancaria en Vivo:**
   - Comparativa directa `BSANTANDER.SN` vs. `BICE.SN` y pares bancarios chilenos (`CHILE.SN`, `BCI.SN`, `BSAC`).
   - Indicadores macro de Chile en vivo (`UF`, `USD/CLP`, `TPM` desde `mindicador.cl`).
2. **Terminal Wall Street — 9 Frameworks Institucionales Completos:**
   1. Análisis bursátil integral al estilo de Wall Street
   2. Análisis financiero detallado (estados financieros últimos años)
   3. Análisis de la Ventaja Competitiva (Foso / Moat, 5 pilares + nota 1 al 10)
   4. Valoración de acciones estilo Banca de Inversión (P/E relativo + Calculadora FCD/DCF interactiva)
   5. Análisis de riesgos clasificados de mayor a menor peligrosidad
   6. Potencial de crecimiento a 5–10 años (TAM, expansión, IA)
   7. Perspectiva del inversor institucional (gestor de Hedge Fund)
   8. Debate entre analistas Alcista vs. Bajista basado en datos
   9. Análisis del último informe de resultados (Earnings Report)
   - Exportación del reporte completo `9/9` en Markdown (`.md`).
   - Funciona de inmediato con el **Motor Cuantitativo en Vivo** (datos reales Yahoo Finance) y se potencia con **Google Gemini AI** desde el botón `Config IA`.
3. **Catálogo Oficial CMF de Fondos Mutuos (Santander AM + BICE Inversiones):**
   - Más de 200 fondos registrados en la CMF, filtros por banco/categoría/RUN, simulador de impacto de comisión (TAC) a 1–25 años y enlace directo a la ficha oficial CMF.
4. **Mi Portafolio Local (SQLite):**
   - Registro privado local de acciones y fondos mutuos (sin pedir claves bancarias), valorización en vivo en CLP y gráfico de distribución por banco.

## Cómo Iniciar

Haz doble clic en **`iniciar_app.bat`** o ejecuta en dos terminales:

```bash
# Terminal 1 (Backend FastAPI)
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8015

# Terminal 2 (Frontend Vite/React)
cd frontend
npm run dev
```

Luego abre `http://localhost:5173`.
