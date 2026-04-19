const TABS = ['Dashboard', 'Transactions', 'Insights', 'Upload', 'Settings']

export default function Nav({ active, onNav }) {
  return (
    <nav className="nav">
      {TABS.map(tab => (
        <button
          key={tab}
          className={`nav-item${active === tab ? ' active' : ''}`}
          onClick={() => onNav(tab)}
        >
          {tab}
        </button>
      ))}
    </nav>
  )
}
