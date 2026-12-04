import { useEffect, useState } from 'react'
import { API_BASE_URL, API_CONFIGURATION_WARNING, getJson } from './api'
import Disclaimer from './components/Disclaimer'
import Footer from './components/Footer'
import Header from './components/Header'
import PredictionForm from './components/PredictionForm'
import ProjectOverview from './components/ProjectOverview'
import type { ApiHealth, FeatureSchema } from './types'
import './App.css'

function isFeatureSchema(value: FeatureSchema): boolean {
  return (
    Array.isArray(value.feature_order) &&
    Array.isArray(value.features) &&
    value.feature_order.length === value.features.length &&
    value.features.every(
      (feature, index) =>
        feature.name === value.feature_order[index] &&
        feature.name !== 'ID' &&
        feature.name !== 'Diabetes_binary',
    )
  )
}

function App() {
  const [health, setHealth] = useState<ApiHealth | null>(null)
  const [schema, setSchema] = useState<FeatureSchema | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [retryCount, setRetryCount] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    async function loadApiData() {
      setIsLoading(true)
      setLoadError(null)

      try {
        const [healthResponse, schemaResponse] = await Promise.all([
          getJson<ApiHealth>('/health', controller.signal),
          getJson<FeatureSchema>('/schema', controller.signal),
        ])

        if (!healthResponse.model_loaded) {
          throw new Error('The saved model is not loaded by the API.')
        }
        if (!isFeatureSchema(schemaResponse)) {
          throw new Error('The API returned an invalid or unexpected feature schema.')
        }
        if (active) {
          setHealth(healthResponse)
          setSchema(schemaResponse)
        }
      } catch (error) {
        if (active && !(error instanceof DOMException && error.name === 'AbortError')) {
          setLoadError(
            error instanceof Error
              ? error.message
              : 'The API could not be reached. Check that the backend is running.',
          )
        }
      } finally {
        if (active) setIsLoading(false)
      }
    }

    void loadApiData()
    return () => {
      active = false
      controller.abort()
    }
  }, [retryCount])

  return (
    <div className="app-shell">
      <Header
        isConnected={health?.model_loaded === true && schema !== null}
        modelName={health?.model_name ?? null}
      />
      <main>
        <ProjectOverview featureCount={schema?.features.length ?? null} />
        <Disclaimer />

        {API_CONFIGURATION_WARNING && (
          <p className="example-notice" role="status">
            {API_CONFIGURATION_WARNING}
          </p>
        )}

        <section className="workspace-section" id="predict" aria-labelledby="workspace-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Model workspace</p>
              <h2 id="workspace-title">Explore a survey-based classification</h2>
            </div>
            <span className="privacy-note">
              <span className="privacy-dot" aria-hidden="true" />
              Sent to backend API · No prediction history
            </span>
          </div>

          {isLoading && (
            <div className="state-card" role="status">
              <span className="loading-spinner" aria-hidden="true" />
              Connecting to the backend model API…
            </div>
          )}

          {!isLoading && loadError && (
            <div className="state-card state-card-error" role="alert">
              <div>
                <strong>Could not load the prediction form</strong>
                <p>{loadError} Confirm the backend is running and the saved model is available.</p>
              </div>
              <button
                className="button button-secondary"
                onClick={() => setRetryCount((count) => count + 1)}
                type="button"
              >
                Retry connection
              </button>
            </div>
          )}

          {!isLoading && schema && health?.model_loaded && (
            <PredictionForm
              apiBaseUrl={API_BASE_URL}
              health={health}
              schema={schema}
            />
          )}
        </section>
      </main>
      <Footer />
    </div>
  )
}

export default App
