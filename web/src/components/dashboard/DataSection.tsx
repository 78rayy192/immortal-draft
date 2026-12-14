import { useEffect, useState, type ReactNode } from 'react'
import { describeApiError, type Page } from '../../api/client'

type LoadState = 'loading' | 'ready' | 'error'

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

export function DataSection<T>(props: DataSectionProps<T>) {
  return <TablePage key={JSON.stringify([props.guildId, props.filterKey])} {...props} />
}

function TablePage<T>({
  guildId,
  title,
  eyebrow,
  emptyText,
  columns,
  toolbar,
  load,
  rowKey,
}: DataSectionProps<T>) {
  const [offset, setOffset] = useState(0)
  const [page, setPage] = useState<Page<T> | null>(null)
  const [state, setState] = useState<LoadState>('loading')
  const [error, setError] = useState<string | null>(null)
  const [revision, setRevision] = useState(0)

  function reload(nextOffset = offset) {
    setState('loading')
    setError(null)
    setOffset(nextOffset)
    setRevision((value) => value + 1)
  }

  useEffect(() => {
    if (!guildId) return
    let cancelled = false
    load(offset, PAGE_SIZE).then(
      (next) => {
        if (cancelled) return
        setPage(next)
        setState('ready')
      },
      (err) => {
        if (cancelled) return
        setPage(null)
        setError(describeApiError(err))
        setState('error')
      },
    )
    return () => { cancelled = true }
  }, [guildId, load, offset, revision])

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
          onClick={() => reload()}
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
          onClick={() => reload(Math.max(0, offset - PAGE_SIZE))}
          disabled={!hasPrev || state === 'loading'}
        >
          Назад
        </button>
        <span className="pager__label">{rangeLabel(page, offset) ?? '0'}</span>
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => reload(offset + PAGE_SIZE)}
          disabled={!hasNext || state === 'loading'}
        >
          Дальше
        </button>
      </div>
    </section>
  )
}
