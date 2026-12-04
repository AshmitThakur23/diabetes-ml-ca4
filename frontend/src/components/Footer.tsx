function Footer() {
  return (
    <footer className="site-footer">
      <a className="footer-brand" href="#top">
        Survey Signals <span>·</span> CA4
      </a>
      <p>
        Built for learning with the{' '}
        <a
          href="https://archive.ics.uci.edu/dataset/891/cdc%2Bdiabetes%2Bhealth%2Bindicators"
          target="_blank"
          rel="noreferrer"
        >
          UCI CDC Diabetes Health Indicators dataset
        </a>
        .
      </p>
      <span className="footer-note">Backend API · No prediction history stored</span>
    </footer>
  )
}

export default Footer
