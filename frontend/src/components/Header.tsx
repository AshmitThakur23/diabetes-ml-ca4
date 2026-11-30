interface HeaderProps {
  isConnected: boolean
  modelName: string | null
}

function Header({ isConnected, modelName }: HeaderProps) {
  return (
    <header className="site-header">
      <a className="brand" href="#top" aria-label="Survey signals home">
        <span className="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 32 32" fill="none">
            <path d="M16 4.5v23M4.5 16h23" />
            <circle cx="16" cy="16" r="11.5" />
            <path d="M10 19.5c2.4-5.3 4.8-5.3 7.2 0s4.8 5.3 7.2 0" />
          </svg>
        </span>
        <span>
          <strong>Survey Signals</strong>
          <small>Diabetes ML · CA4</small>
        </span>
      </a>

      <nav className="main-nav" aria-label="Main navigation">
        <a href="#about">About</a>
        <a href="#predict">Model workspace</a>
      </nav>

      <div className="service-status" aria-live="polite">
        <span
          className={`status-indicator ${isConnected ? 'is-online' : 'is-offline'}`}
          aria-hidden="true"
        />
        <span className="status-copy">
          <strong>{isConnected ? 'Local model ready' : 'Connecting to API'}</strong>
          <small>{isConnected ? modelName : 'Waiting for backend'}</small>
        </span>
      </div>
    </header>
  )
}

export default Header
