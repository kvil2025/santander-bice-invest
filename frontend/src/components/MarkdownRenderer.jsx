import React from 'react'

function renderInline(text) {
  const parts = []
  let key = 0
  const regex = /(\*\*[^*]+\*\*|`[^`]+`|_[^_]+_)/g
  let lastIdx = 0
  let match
  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIdx) parts.push(text.slice(lastIdx, match.index))
    const token = match[0]
    if (token.startsWith('**')) {
      parts.push(
        <strong key={key++} className="font-semibold text-white">
          {token.slice(2, -2)}
        </strong>
      )
    } else if (token.startsWith('`')) {
      parts.push(
        <code
          key={key++}
          className="px-1.5 py-0.5 rounded-md bg-white/[0.08] border border-white/[0.08] text-[#64D2FF] font-mono text-[0.85em]"
        >
          {token.slice(1, -1)}
        </code>
      )
    } else if (token.startsWith('_')) {
      parts.push(
        <em key={key++} className="italic text-white/50">
          {token.slice(1, -1)}
        </em>
      )
    }
    lastIdx = match.index + token.length
  }
  if (lastIdx < text.length) parts.push(text.slice(lastIdx))
  return parts
}

export default function MarkdownRenderer({ content }) {
  if (!content) return null
  const lines = content.split('\n')
  const blocks = []
  let i = 0

  while (i < lines.length) {
    const line = lines[i].trim()
    if (!line) {
      i++
      continue
    }

    if (line === '---' || line === '***') {
      blocks.push(<hr key={i} className="my-6 border-white/[0.08]" />)
      i++
      continue
    }

    if (line.startsWith('|') && i + 1 < lines.length && lines[i + 1].trim().startsWith('|')) {
      const tableLines = []
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        tableLines.push(lines[i].trim())
        i++
      }
      if (tableLines.length >= 2) {
        const parseRow = (r) =>
          r
            .replace(/^\|/, '')
            .replace(/\|$/, '')
            .split('|')
            .map((c) => c.trim())
        const headers = parseRow(tableLines[0])
        const rows = tableLines.slice(2).map(parseRow)
        blocks.push(
          <div key={`tbl-${i}`} className="my-4 overflow-x-auto rounded-2xl border border-white/[0.08] bg-white/[0.025]">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-white/[0.08] text-[11px] font-medium uppercase tracking-wider text-white/50">
                  {headers.map((h, idx) => (
                    <th key={idx} className="px-4 py-3 font-medium">
                      {renderInline(h)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {rows.map((row, rIdx) => (
                  <tr key={rIdx} className="hover:bg-white/[0.03] transition-colors">
                    {row.map((cell, cIdx) => (
                      <td key={cIdx} className="px-4 py-3 text-white/80 tabular-nums text-[13px]">
                        {renderInline(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
        continue
      }
    }

    if (line.startsWith('#### ')) {
      blocks.push(
        <h4 key={i} className="mt-5 mb-2 text-[15px] font-display font-semibold text-white tracking-tight">
          {renderInline(line.slice(5))}
        </h4>
      )
      i++
      continue
    }
    if (line.startsWith('### ')) {
      blocks.push(
        <h3 key={i} className="mt-6 mb-2.5 text-[17px] font-display font-semibold text-white tracking-tight">
          {renderInline(line.slice(4))}
        </h3>
      )
      i++
      continue
    }
    if (line.startsWith('## ')) {
      blocks.push(
        <h2 key={i} className="mt-7 mb-3 text-xl font-display font-bold text-white tracking-tight">
          {renderInline(line.slice(3))}
        </h2>
      )
      i++
      continue
    }

    if (line.startsWith('- ') || line.startsWith('• ') || line.startsWith('* ')) {
      const items = []
      while (
        i < lines.length &&
        (lines[i].trim().startsWith('- ') ||
          lines[i].trim().startsWith('• ') ||
          lines[i].trim().startsWith('* '))
      ) {
        items.push(lines[i].trim().slice(2))
        i++
      }
      blocks.push(
        <ul key={`ul-${i}`} className="my-2.5 space-y-2 text-white/75 text-[14px] leading-relaxed">
          {items.map((it, idx) => (
            <li key={idx} className="flex items-start gap-2.5">
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0A84FF]" />
              <span>{renderInline(it)}</span>
            </li>
          ))}
        </ul>
      )
      continue
    }

    if (/^\d+\.\s/.test(line)) {
      const items = []
      while (i < lines.length && /^\d+\.\s/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s/, ''))
        i++
      }
      blocks.push(
        <ol key={`ol-${i}`} className="my-2.5 space-y-2.5 text-white/75 text-[14px] leading-relaxed">
          {items.map((it, idx) => (
            <li key={idx} className="flex items-start gap-3">
              <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white/[0.08] text-[11px] font-semibold text-white/80 tabular-nums">
                {idx + 1}
              </span>
              <span>{renderInline(it)}</span>
            </li>
          ))}
        </ol>
      )
      continue
    }

    blocks.push(
      <p key={i} className="my-2.5 text-[14px] text-white/75 leading-relaxed">
        {renderInline(line)}
      </p>
    )
    i++
  }

  return <div className="space-y-1">{blocks}</div>
}
