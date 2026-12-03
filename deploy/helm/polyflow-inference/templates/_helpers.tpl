{{- define "pf.name" -}}
{{- .Release.Name | trunc 40 | trimSuffix "-" -}}
{{- end -}}

{{- define "pf.labels" -}}
app.kubernetes.io/part-of: polyflow
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end -}}

{{- define "pf.selectorLabels" -}}
app.kubernetes.io/part-of: polyflow
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{/*
pf.tracks: returns a YAML list of {track, suffix, tag, replicas, env} for a service.
Usage: {{- $tracks := include "pf.tracks" (dict "svc" $svc "root" $) | fromYamlArray }}
*/}}
{{- define "pf.tracks" -}}
{{- $svc := .svc -}}
{{- $root := .root -}}
- track: stable
  suffix: ""
  tag: {{ $svc.imageTag | default $root.Values.global.imageTag | quote }}
  replicas: {{ $svc.replicas }}
  env: {{ $svc.env | toJson }}
{{- if and $svc.canary $svc.canary.enabled }}
- track: canary
  suffix: "-canary"
  tag: {{ $svc.canary.imageTag | default $root.Values.global.imageTag | quote }}
  replicas: {{ $svc.canary.replicas | default 1 }}
  env: {{ merge (deepCopy ($svc.canary.env | default dict)) $svc.env | toJson }}
{{- end }}
{{- end -}}

{{- define "pf.image" -}}
{{- printf "%s/%s:%s" .root.Values.global.imageRegistry .image .tag -}}
{{- end -}}
