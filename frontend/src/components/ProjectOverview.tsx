interface ProjectOverviewProps {
  featureCount: number | null
}

function ProjectOverview({ featureCount }: ProjectOverviewProps) {
  return (
    <section className="hero-section" id="top" aria-labelledby="hero-title">
      <div className="hero-copy" id="about">
        <p className="eyebrow">
          <span className="eyebrow-rule" />
          An academic machine-learning demonstration
        </p>
        <h1 id="hero-title">
          Reading the signals
          <br />
          <span>in survey data.</span>
        </h1>
        <p className="hero-description">
          Explore how a fitted model classifies a label in the UCI CDC Diabetes Health
          Indicators dataset, based on U.S. survey data. The inputs are survey indicators—not
          clinical measurements—and the model has not been validated for people in India.
        </p>
        <a className="button button-primary hero-action" href="#predict">
          Open the model workspace
          <span aria-hidden="true">→</span>
        </a>
        <p className="source-line">
          Dataset source:{' '}
          <a
            href="https://archive.ics.uci.edu/dataset/891/cdc%2Bdiabetes%2Bhealth%2Bindicators"
            target="_blank"
            rel="noreferrer"
          >
            UCI Machine Learning Repository ↗
          </a>
        </p>
      </div>

      <aside className="hero-visual" aria-label="Project facts">
        <div className="visual-topline">
          <span className="visual-chip">
            <span className="chip-dot" aria-hidden="true" />
            Research prototype
          </span>
          <span className="visual-index">01 / 03</span>
        </div>
        <div className="signal-art" aria-hidden="true">
          <div className="signal-ring ring-outer" />
          <div className="signal-ring ring-middle" />
          <div className="signal-ring ring-inner" />
          <div className="signal-core">
            <svg viewBox="0 0 64 64" fill="none">
              <path d="M8 34h12l6-15 10 29 7-19 4 5h9" />
            </svg>
          </div>
          <span className="signal-node node-one" />
          <span className="signal-node node-two" />
          <span className="signal-node node-three" />
          <span className="signal-node node-four" />
        </div>
        <div className="visual-caption">
          <div>
            <span className="fact-label">Dataset lens</span>
            <strong>Survey-reported indicators</strong>
          </div>
          <span className="fact-count">
            {featureCount === null ? '—' : String(featureCount).padStart(2, '0')}
          </span>
        </div>
        <div className="visual-footnote">
          <span>Features supplied by the backend API schema</span>
          <span aria-hidden="true">↗</span>
        </div>
      </aside>
    </section>
  )
}

export default ProjectOverview
