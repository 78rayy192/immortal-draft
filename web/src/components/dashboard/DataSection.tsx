import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'
import { describeApiError, type Page } from '../../api/client'

type LoadState = 'idle' | 'loading' | 'ready' | 'error'

type DataSectionProps<T> = {
  guildId: string
  title: string
  eyebrow: string
  emptyText: string
  columns: { key: string; label: string; render: (row: T) => ReactNode }[]
  filterKey: string
  toolbar?: ReactNode
  load: (offset: number, limit: number) => Promise<Page<T>>
  rowKey: (row: T) => string
}

const PAGE_SIZE = 20

function rangeLabel(page: Page<unknown> | null, offset: number) {
  if (!page || page.items.length === 0) return null
  const from = offset + 1
  const to = offset + page.items.length
  if (page.totalKnown) return `${from}–${to} из ${page.total}`
  return `${from}–${to}`
}

export function DataSection<T>({
  guildId,
  title,
  eyebrow,
  emptyText,
  columns,
  filterKey,
  toolbar,
  load,
  rowKey,
}: DataSectionProps<T>) {
  const [offset, setOffset] = useState(0)
  const [page, setPage] = useState<Page<T> | null>(null)
  const [state, setState] = useState<LoadState>('loading')
  const [error, setError] = useState<string | null>(null)
  const scope = `${guildId}:${filterKey}`
  const scopeRef = useRef(scope)
  if (scopeRef.current !== scope) {
    scopeRef.current = scope
    if (offset !== 0) setOffset(0)
  }

  const reload = useCallback(async () => {
    if (!guildId) return
    setState('loading')
    setError(null)
    try {
      const next = await load(offset, PAGE_SIZE)
      setPage(next)
      setState('ready')
    } catch (err) {
      setPage(null)
      setError(describeApiError(err))
      setState('error')
    }
  }, [guildId, load, offset, filterKey])

  useEffect(() => {
    void reload()
  }, [reload])

  const count = page?.items.length ?? 0
  const hasPrev = offset > 0
  const hasNext = page
    ? page.totalKnown
      ? offset + count < page.total
      : count === PAGE_SIZE
    : false

  return (
    <section className="guild-panel data-section">
      <div className="guild-panel__head">
        <div>
          <p className="guild-panel__eyebrow">{eyebrow}</p>
          <h2>{title}</h2>
        </div>
        <button
          type="button"
          className={`btn btn--ghost btn--small${state === 'loading' ? ' is-busy' : ''}`}
          onClick={() => void reload()}
          disabled={state === 'loading' || !guildId}
        >
          Повторить
        </button>
      </div>

      {toolbar}

      {!guildId ? (
        <p className="data-section__empty">Выбери сервер, чтобы открыть этот раздел.</p>
      ) : state === 'error' ? (
        <p className="data-section__empty data-section__empty--error">{error}</p>
      ) : state === 'loading' && count === 0 ? (
        <p className="data-section__empty">Загрузка…</p>
      ) : count === 0 ? (
        <p className="data-section__empty">{emptyText}</p>
      ) : (
        <div className="data-section__scroll">
          <table className="data-table">
            <thead>
              <tr>
                {columns.map((column) => (
                  <th key={column.key}>{column.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {page?.items.map((row) => (
                <tr key={rowKey(row)}>
                  {columns.map((column) => (
                    <td key={column.key}>{column.render(row)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="pager">
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => setOffset((value) => Math.max(0, value - PAGE_SIZE))}
          disabled={!hasPrev || state === 'loading'}
        >
          Назад
        </button>
        <span className="pager__label">{rangeLabel(page, offset) ?? '0'}</span>
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => setOffset((value) => value + PAGE_SIZE)}
          disabled={!hasNext || state === 'loading'}
        >
          Дальше
        </button>
      </div>
    </section>
  )
}

export function formatWhen(value: string | null | undefined) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}
