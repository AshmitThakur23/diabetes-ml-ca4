export type FeatureType = 'binary' | 'ordinal' | 'numeric/count'

export interface FeatureDefinition {
  name: string
  label: string
  type: FeatureType
  description: string
  units: string | null
  allowed_values: number[] | null
  observed_range: number[] | null
  numeric_constraints: NumericConstraints | null
  validation_rule: string
}

export interface NumericConstraints {
  minimum?: number
  maximum?: number
  minimum_exclusive?: number
  maximum_exclusive?: number
  integer_only?: boolean
}

export interface FeatureSchema {
  feature_order: string[]
  features: FeatureDefinition[]
}

export interface ApiHealth {
  status: string
  model_loaded: boolean
  model_name: string | null
  model_version: string | null
}

export type PredictionPayload = Record<string, number>

export interface PredictionResponse {
  prediction: number
  prediction_label: string
  class_probabilities: Record<string, number> | null
  threshold_used: number | null
  model_name: string
  model_version: string
  scikit_learn_version: string
  disclaimer: string
  decision_score?: number
}
