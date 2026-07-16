type Row = Readonly<{ label: string; count: number }>

export function DashboardWidget({ title, rows }: Readonly<{ title: string; rows: Row[] }>) {
  return (
    <div className="card">
      <h3 className="mb-3 text-sm font-semibold text-gray-700">{title}</h3>
      <ul className="flex flex-col gap-2">
        {rows.map((row) => (
          <li key={row.label} className="flex items-center justify-between text-sm">
            <span className="capitalize text-gray-600">{row.label.replace(/_/g, " ")}</span>
            <span className="rounded-full bg-indigo-100 px-2 py-0.5 font-medium text-indigo-700">{row.count}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
