export default function StatCard({ label, value, suffix, foot, icon, tone = '' }) {
  return (
    <div className="metric-card">
      <div className="metric-top">
        <span className="metric-label">{label}</span>
        {icon && <span className={`metric-icon ${tone}`}>{icon}</span>}
      </div>
      <div className="metric-value">
        {value}
        {suffix && <small>{suffix}</small>}
      </div>
      {foot && <div className="metric-foot">{foot}</div>}
    </div>
  )
}
