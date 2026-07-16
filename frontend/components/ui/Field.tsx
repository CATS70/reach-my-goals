type InputProps = Readonly<
  React.InputHTMLAttributes<HTMLInputElement> & { label: string; id: string }
>

export function TextField({ label, id, className = "", ...props }: InputProps) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="label">
        {label}
      </label>
      <input id={id} className={`input ${className}`} {...props} />
    </div>
  )
}

type SelectProps = Readonly<
  React.SelectHTMLAttributes<HTMLSelectElement> & {
    label: string
    id: string
    children: React.ReactNode
  }
>

export function SelectField({ label, id, className = "", children, ...props }: SelectProps) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="label">
        {label}
      </label>
      <select id={id} className={`input ${className}`} {...props}>
        {children}
      </select>
    </div>
  )
}

type TextAreaProps = Readonly<
  React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label: string; id: string }
>

export function TextAreaField({ label, id, className = "", ...props }: TextAreaProps) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="label">
        {label}
      </label>
      <textarea id={id} className={`input ${className}`} {...props} />
    </div>
  )
}
