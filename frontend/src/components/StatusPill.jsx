export default function StatusPill({ status, label, mapping }) {
  const meta = mapping?.[status] || { label: status || '未知', cls: '' }
  return (
    <span className={`status-pill ${meta.cls}`}>
      <span className="dot" />
      {label || meta.label}
    </span>
  )
}
