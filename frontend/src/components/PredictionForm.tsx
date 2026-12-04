import { useState, type FormEvent } from 'react'
import { ApiError, postPrediction } from '../api'
import type {
  ApiHealth,
  FeatureDefinition,
  FeatureSchema,
  PredictionPayload,
  PredictionResponse,
} from '../types'
import ResultPanel from './ResultPanel'

interface PredictionFormProps {
  apiBaseUrl: string
  health: ApiHealth
  schema: FeatureSchema
}

type FieldErrors = Record<string, string>

const GROUPS: Array<{
  type: FeatureDefinition['type']
  title: string
  description: string
  index: string
}> = [
  {
    type: 'binary',
    title: 'Health & lifestyle indicators',
    description: 'Choose the survey response that best matches each question.',
    index: '01',
  },
  {
    type: 'ordinal',
    title: 'Survey categories',
    description: 'Choose a plain-language category; the app sends its original survey code.',
    index: '02',
  },
  {
    type: 'numeric/count',
    title: 'Numeric & day counts',
    description: 'Enter finite numbers. Observed training ranges are descriptive, not medical limits.',
    index: '03',
  },
]

const ORDINAL_LABELS: Record<string, string> = {
  GenHlth: 'Self-rated general health',
  Age: 'Age group',
  Education: 'Education level',
  Income: 'Income category',
}

const ORDINAL_HINTS: Record<string, string> = {
  GenHlth: 'In general, would you say your health is:',
  Age: 'Choose the age group that includes you. The survey stores an age range, not an exact age.',
  Education: 'Select the highest education level completed.',
  Income: 'Household income bands are in U.S. dollars from the original survey, not Indian rupees.',
}

const BINARY_HINTS: Record<string, string> = {
  Sex: 'The original survey records only female or male for this field.',
}

const ORDINAL_CHOICE_LABELS: Record<string, Record<number, string>> = {
  GenHlth: {
    1: 'Excellent',
    2: 'Very good',
    3: 'Good',
    4: 'Fair',
    5: 'Poor',
  },
  Age: {
    1: '18–24 years',
    2: '25–29 years',
    3: '30–34 years',
    4: '35–39 years',
    5: '40–44 years',
    6: '45–49 years',
    7: '50–54 years',
    8: '55–59 years',
    9: '60–64 years',
    10: '65–69 years',
    11: '70–74 years',
    12: '75–79 years',
    13: '80 years or older',
  },
  Education: {
    1: 'Never attended school or kindergarten only',
    2: 'Grades 1–8',
    3: 'Grades 9–11',
    4: 'High school graduate or GED',
    5: 'Some college or technical school (1–3 years)',
    6: 'College graduate (4 or more years)',
  },
  Income: {
    1: 'Less than $10,000',
    2: '$10,000 to less than $15,000',
    3: '$15,000 to less than $20,000',
    4: '$20,000 to less than $25,000',
    5: '$25,000 to less than $35,000',
    6: '$35,000 to less than $50,000',
    7: '$50,000 to less than $75,000',
    8: '$75,000 or more',
  },
}

function getBinaryChoiceLabels(description: string): Map<number, string> {
  const match = description.match(/0\s*=\s*(.*?)\s+1\s*=\s*(.*)$/i)
  if (!match) return new Map()
  return new Map([
    [0, match[1].trim()],
    [1, match[2].trim()],
  ])
}

function getFieldLabel(feature: FeatureDefinition): string {
  return ORDINAL_LABELS[feature.name] ?? feature.label
}

function getFieldDescription(feature: FeatureDefinition): string {
  if (feature.type === 'ordinal') {
    return ORDINAL_HINTS[feature.name] ?? feature.description
  }
  if (feature.type === 'binary') {
    const description = feature.description.replace(/\s*0\s*=\s*.*?\s+1\s*=\s*.*$/i, '').trim()
    if (BINARY_HINTS[feature.name]) return BINARY_HINTS[feature.name]
    return description || 'Choose the survey category that best matches.'
  }
  return feature.description
}

function validateInputs(
  schema: FeatureSchema,
  values: Record<string, string>,
): { errors: FieldErrors; payload: PredictionPayload } {
  const errors: FieldErrors = {}
  const payload: PredictionPayload = {}

  for (const feature of schema.features) {
    const rawValue = values[feature.name]?.trim()
    if (!rawValue) {
      errors[feature.name] = 'This field is required.'
      continue
    }

    const value = Number(rawValue)
    if (!Number.isFinite(value)) {
      errors[feature.name] = 'Enter a finite number.'
      continue
    }

    if (
      (feature.type === 'binary' || feature.type === 'ordinal') &&
      (!Number.isInteger(value) || !feature.allowed_values?.includes(value))
    ) {
      errors[feature.name] = 'Choose one of the listed survey answers.'
      continue
    }

    if (feature.type === 'numeric/count') {
      const constraints = feature.numeric_constraints
      if (constraints?.minimum !== undefined && value < constraints.minimum) {
        errors[feature.name] = `Enter a value of at least ${constraints.minimum}.`
        continue
      }
      if (
        constraints?.minimum_exclusive !== undefined &&
        value <= constraints.minimum_exclusive
      ) {
        errors[feature.name] = `Enter a value greater than ${constraints.minimum_exclusive}.`
        continue
      }
      if (constraints?.maximum !== undefined && value > constraints.maximum) {
        errors[feature.name] = `Enter a value of at most ${constraints.maximum}.`
        continue
      }
      if (
        constraints?.maximum_exclusive !== undefined &&
        value >= constraints.maximum_exclusive
      ) {
        errors[feature.name] = `Enter a value less than ${constraints.maximum_exclusive}.`
        continue
      }
      if (constraints?.integer_only && !Number.isInteger(value)) {
        errors[feature.name] = 'Enter a whole-number count of days.'
        continue
      }
    }

    payload[feature.name] = value
  }
  return { errors, payload }
}

function syntheticExample(schema: FeatureSchema): Record<string, string> {
  return Object.fromEntries(
    schema.features.map((feature) => {
      if (feature.allowed_values?.length) {
        return [feature.name, String(feature.allowed_values[0])]
      }
      const range = feature.observed_range
      if (range && range.length === 2) {
        return [feature.name, String(Math.round((range[0] + range[1]) / 2))]
      }
      return [feature.name, '']
    }),
  )
}

function validationErrorsFromApi(error: ApiError, schema: FeatureSchema): FieldErrors {
  if (error.status !== 422) return {}
  const payload = error.payload
  if (typeof payload !== 'object' || payload === null || !('detail' in payload)) return {}
  if (!Array.isArray(payload.detail)) return {}

  const knownFields = new Set(schema.feature_order)
  const fieldErrors: FieldErrors = {}
  for (const item of payload.detail) {
    if (typeof item !== 'object' || item === null || !('loc' in item)) continue
    const location = item.loc
    if (
      Array.isArray(location) &&
      typeof location[location.length - 1] === 'string' &&
      knownFields.has(location[location.length - 1]) &&
      'msg' in item &&
      typeof item.msg === 'string'
    ) {
      fieldErrors[location[location.length - 1]] = item.msg
    }
  }
  return fieldErrors
}

function readableApiError(error: unknown): string {
  if (error instanceof ApiError && error.status === 422) {
    return 'The API rejected one or more values. Review the highlighted fields and try again.'
  }
  if (error instanceof Error) return error.message
  return 'The prediction request could not be completed. Please try again.'
}

function FeatureField({
  feature,
  value,
  error,
  onChange,
}: {
  feature: FeatureDefinition
  value: string
  error?: string
  onChange: (name: string, value: string) => void
}) {
  const fieldId = `feature-${feature.name}`
  const hintId = `${fieldId}-hint`
  const errorId = `${fieldId}-error`
  const describedBy = error ? `${hintId} ${errorId}` : hintId

  return (
    <div className={`feature-field ${error ? 'has-error' : ''}`}>
      <label htmlFor={fieldId}>
        <span className="field-label">{getFieldLabel(feature)}</span>
        <span className="field-code">{feature.name}</span>
      </label>

      {feature.type === 'numeric/count' ? (
        <input
          id={fieldId}
          name={feature.name}
          type="number"
          min={
            feature.numeric_constraints?.minimum ??
            feature.numeric_constraints?.minimum_exclusive
          }
          max={
            feature.numeric_constraints?.maximum ??
            feature.numeric_constraints?.maximum_exclusive
          }
          step={feature.numeric_constraints?.integer_only ? 1 : 'any'}
          inputMode={feature.numeric_constraints?.integer_only ? 'numeric' : 'decimal'}
          autoComplete="off"
          value={value}
          onChange={(event) => onChange(feature.name, event.target.value)}
          aria-invalid={Boolean(error)}
          aria-describedby={describedBy}
          required
        />
      ) : (
        <select
          id={fieldId}
          name={feature.name}
          value={value}
          onChange={(event) => onChange(feature.name, event.target.value)}
          aria-invalid={Boolean(error)}
          aria-describedby={describedBy}
          required
        >
          <option value="">Choose an answer</option>
          {(feature.allowed_values ?? []).map((option) => {
            const binaryLabel =
              feature.type === 'binary'
                ? getBinaryChoiceLabels(feature.description).get(option)
                : undefined
            const label =
              feature.type === 'ordinal'
                ? ORDINAL_CHOICE_LABELS[feature.name]?.[option] ?? `Survey response ${option}`
                : binaryLabel
                  ? binaryLabel
                  : `Survey response ${option}`
            return (
              <option key={option} value={option}>
                {label}
              </option>
            )
          })}
        </select>
      )}

      <p className="field-hint" id={hintId}>
        {getFieldDescription(feature)}
        {feature.type === 'numeric/count' &&
          feature.observed_range &&
          ` Training data observed: ${feature.observed_range[0]}–${feature.observed_range[1]} (reference only).`}
      </p>
      {error && (
        <p className="field-error" id={errorId} role="alert">
          {error}
        </p>
      )}
    </div>
  )
}

function PredictionForm({ apiBaseUrl, health, schema }: PredictionFormProps) {
  const [values, setValues] = useState<Record<string, string>>({})
  const [errors, setErrors] = useState<FieldErrors>({})
  const [response, setResponse] = useState<PredictionResponse | null>(null)
  const [requestError, setRequestError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isExampleLoaded, setIsExampleLoaded] = useState(false)

  function updateField(name: string, value: string) {
    setValues((current) => ({ ...current, [name]: value }))
    setErrors((current) => {
      const next = { ...current }
      delete next[name]
      return next
    })
    setResponse(null)
    setRequestError(null)
    setIsExampleLoaded(false)
  }

  function resetForm() {
    setValues({})
    setErrors({})
    setResponse(null)
    setRequestError(null)
    setIsExampleLoaded(false)
  }

  async function submitPrediction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const validation = validateInputs(schema, values)
    setErrors(validation.errors)
    setRequestError(null)
    setResponse(null)
    if (Object.keys(validation.errors).length > 0) {
      const firstInvalidField = Object.keys(validation.errors)[0]
      document.getElementById(`feature-${firstInvalidField}`)?.focus()
      return
    }

    setIsSubmitting(true)
    try {
      const prediction = await postPrediction(validation.payload)
      setResponse(prediction)
    } catch (error) {
      if (error instanceof ApiError) {
        const serverErrors = validationErrorsFromApi(error, schema)
        if (Object.keys(serverErrors).length > 0) setErrors(serverErrors)
      }
      setRequestError(readableApiError(error))
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="workspace-grid">
      <div className="form-column">
        <div className="form-card">
          <div className="form-card-heading">
            <div>
              <p className="eyebrow">Input panel</p>
              <h3>Survey feature values</h3>
              <p className="card-intro">
                This form mirrors a historical U.S. survey, not an India-specific questionnaire.
                Age is grouped, income choices are in U.S. dollars, and the source has only two
                recorded sex categories. Choose answers only when you know them; do not guess. Use
                the synthetic example to explore the demo. Inputs are not saved after you leave.
              </p>
            </div>
            <span className="required-note">
              <span aria-hidden="true">*</span> Required
            </span>
          </div>

          <div className="form-tools">
            <button
              className="button button-tertiary"
              onClick={() => {
                setValues(syntheticExample(schema))
                setErrors({})
                setResponse(null)
                setRequestError(null)
                setIsExampleLoaded(true)
              }}
              type="button"
              disabled={isSubmitting}
            >
              <span aria-hidden="true">✦</span>
              Load synthetic example
            </button>
            <button
              className="text-button"
              onClick={resetForm}
              type="button"
              disabled={isSubmitting}
            >
              Reset fields
            </button>
          </div>

          {isExampleLoaded && (
            <p className="example-notice" role="status">
              Synthetic values only — this example does not represent a person or a medical
              assessment. Submit to request an actual model output.
            </p>
          )}

          {requestError && (
            <div className="request-error" role="alert">
              <strong>Prediction unavailable</strong>
              <p>{requestError}</p>
            </div>
          )}

          <form onSubmit={submitPrediction} noValidate autoComplete="off">
            {GROUPS.map((group) => {
              const features = schema.features.filter((feature) => feature.type === group.type)
              if (!features.length) return null
              return (
                <fieldset className="feature-group" key={group.type}>
                  <legend>
                    <span className="group-index">{group.index}</span>
                    <span>
                      <strong>{group.title}</strong>
                      <small>{group.description}</small>
                    </span>
                  </legend>
                  <div className="feature-grid">
                    {features.map((feature) => (
                      <FeatureField
                        error={errors[feature.name]}
                        feature={feature}
                        key={feature.name}
                        onChange={updateField}
                        value={values[feature.name] ?? ''}
                      />
                    ))}
                  </div>
                </fieldset>
              )
            })}

            <div className="form-submit-row">
              <p>
                {schema.features.length} required model features · Sent to{' '}
                <code>{apiBaseUrl}</code>
              </p>
              <button
                className="button button-primary submit-button"
                disabled={isSubmitting}
                id="predict-submit"
                type="submit"
              >
                {isSubmitting ? (
                  <>
                    <span className="loading-spinner spinner-light" aria-hidden="true" />
                    Requesting prediction…
                  </>
                ) : (
                  <>
                    Run model
                    <span aria-hidden="true">→</span>
                  </>
                )}
              </button>
            </div>
          </form>
        </div>
      </div>

      <ResultPanel
        health={health}
        isSubmitting={isSubmitting}
        response={response}
      />
    </div>
  )
}

export default PredictionForm
