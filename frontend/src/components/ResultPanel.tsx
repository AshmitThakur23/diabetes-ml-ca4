import type { ApiHealth, PredictionResponse } from '../types'

interface ResultPanelProps {
  health: ApiHealth
  isSubmitting: boolean
  response: PredictionResponse | null
}

function ResultPanel({ health, isSubmitting, response }: ResultPanelProps) {
  return (
    <aside className="result-column" aria-labelledby="result-title">
      <div className="result-card">
        <div className="result-card-heading">
          <span className="result-icon" aria-hidden="true">
            <svg viewBox="0 0 32 32" fill="none">
              <path d="M5 23h5l4-13 5 17 4-11 3 7h2" />
            </svg>
          </span>
          <span className="live-model-label">
            <span className="status-indicator is-online" aria-hidden="true" />
            Live model
          </span>
        </div>
        <p className="eyebrow">Model output</p>
        <h3 id="result-title">Classification result</h3>
        <p className="result-scope-note">
          This reflects a historical U.S. survey label, not a medical test. The model has not
          been validated for people in India. Class 1 combines prediabetes and diabetes in the
          dataset; it does not mean you have either condition. Do not use this output for health
          decisions.
        </p>

        {isSubmitting ? (
          <div className="result-empty result-loading" role="status">
            <span className="loading-spinner" aria-hidden="true" />
            <strong>Waiting for the backend model</strong>
            <p>The backend's fitted pipeline is processing this request.</p>
          </div>
        ) : response ? (
          <div className="result-content" aria-live="polite">
            <div className="prediction-outcome">
              <span className="outcome-kicker">Dataset label classification</span>
              <strong>{response.prediction_label}</strong>
              <span className="outcome-code">Predicted class {response.prediction}</span>
            </div>

            {response.class_probabilities && (
              <div className="probability-section">
                <div className="probability-heading">
                  <strong>Class probability estimates</strong>
                  <span>Model output</span>
                </div>
                {Object.entries(response.class_probabilities)
                  .sort(([left], [right]) => Number(left) - Number(right))
                  .map(([classCode, probability]) => (
                    <div className="probability-row" key={classCode}>
                      <div className="probability-label">
                        <span>Class {classCode}</span>
                        <strong>
                          {String(probability)}{' '}
                          <span className="probability-percent">
                            ({(probability * 100).toFixed(2)}%)
                          </span>
                        </strong>
                      </div>
                      <progress
                        aria-label={`Class ${classCode} model estimate`}
                        max={1}
                        value={probability}
                      />
                    </div>
                  ))}
                <p className="probability-note">
                  These are model estimates, not clinical risk or individual certainty.
                </p>
              </div>
            )}

            {response.decision_score !== undefined && (
              <div className="decision-score">
                <span>Model decision score</span>
                <strong>{response.decision_score.toFixed(4)}</strong>
                <small>A decision score is not a probability.</small>
              </div>
            )}

            <dl className="result-metadata">
              <div>
                <dt>Model</dt>
                <dd>{response.model_name}</dd>
              </div>
              <div>
                <dt>Model version</dt>
                <dd>{response.model_version}</dd>
              </div>
              {response.threshold_used !== null && (
                <div>
                  <dt>Selected threshold</dt>
                  <dd>{response.threshold_used}</dd>
                </div>
              )}
            </dl>
            <p className="result-disclaimer">{response.disclaimer}</p>
          </div>
        ) : (
          <div className="result-empty" role="status">
            <div className="empty-chart" aria-hidden="true">
              <span />
              <span />
              <span />
              <span />
              <span />
              <span />
              <span />
            </div>
            <strong>No prediction yet</strong>
            <p>
              Complete the survey fields and run the fitted model to see its actual output here.
            </p>
          </div>
        )}

        <div className="model-footnote">
          <span className="model-footnote-mark" aria-hidden="true">
            ✓
          </span>
          <p>
            {health.model_name ?? 'Saved model'} loaded from the project backend. Predictions
            use the exported fitted pipeline; no model training occurs in the browser or API.
          </p>
        </div>
      </div>
    </aside>
  )
}

export default ResultPanel
