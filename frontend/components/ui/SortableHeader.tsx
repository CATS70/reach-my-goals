type Props = Readonly<{
  label: string
  field: string
  sortBy: string
  sortOrder: "asc" | "desc"
  onSort: (field: string, order: "asc" | "desc") => void
  className?: string
  width?: number
  onResize?: (field: string, width: number) => void
}>

const MIN_COLUMN_WIDTH = 60

export function SortableHeader({
  label,
  field,
  sortBy,
  sortOrder,
  onSort,
  className = "",
  width,
  onResize,
}: Props) {
  const active = sortBy === field
  const next = active && sortOrder === "asc" ? "desc" : "asc"

  function handleResizeStart(event: React.MouseEvent<HTMLSpanElement>) {
    event.stopPropagation()
    if (!onResize) return
    const resize = onResize
    const startX = event.clientX
    const startWidth = width ?? MIN_COLUMN_WIDTH

    function handleMove(moveEvent: MouseEvent) {
      const nextWidth = Math.max(MIN_COLUMN_WIDTH, startWidth + (moveEvent.clientX - startX))
      resize(field, nextWidth)
    }
    function handleUp() {
      document.removeEventListener("mousemove", handleMove)
      document.removeEventListener("mouseup", handleUp)
    }
    document.addEventListener("mousemove", handleMove)
    document.addEventListener("mouseup", handleUp)
  }

  return (
    <th
      className={`relative ${active ? "text-indigo-600" : ""} ${className}`}
      style={width ? { width, maxWidth: width } : undefined}
      onClick={() => onSort(field, next)}
    >
      <span className="block truncate pr-2" title={label}>
        {label}
        {active ? (sortOrder === "asc" ? " ↑" : " ↓") : " ↕"}
      </span>
      {onResize && (
        <span
          role="separator"
          aria-orientation="vertical"
          aria-label={`Redimensionner la colonne ${label}`}
          className="absolute right-0 top-0 h-full w-1.5 cursor-col-resize select-none hover:bg-indigo-300"
          onMouseDown={handleResizeStart}
          onClick={(e) => e.stopPropagation()}
        />
      )}
    </th>
  )
}
