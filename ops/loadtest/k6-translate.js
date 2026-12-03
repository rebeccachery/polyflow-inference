// k6 run -e BASE_URL=http://localhost:8080 ops/loadtest/k6-translate.js
// Ramps to a sustained rate and enforces the SLO as thresholds (k6 exits non-zero on breach).
import http from 'k6/http';
import { check } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8080';
const SENTENCES = [
  'Good morning.',
  'Where is the nearest school?',
  'The clinic opens at eight in the morning.',
  'Please bring your documents to the office tomorrow.',
  'Reading every day helps children learn faster.',
];

export const options = {
  scenarios: {
    ramp: {
      executor: 'ramping-arrival-rate',
      startRate: 1,
      timeUnit: '1s',
      preAllocatedVUs: 20,
      maxVUs: 100,
      stages: [
        { target: 5, duration: '1m' },
        { target: 20, duration: '3m' },   // watch HPA scale here
        { target: 20, duration: '5m' },   // sustained
        { target: 0, duration: '1m' },
      ],
    },
  },
  thresholds: {
    // SLO: 99% success, p95 < 1.5s for CPU int8 NLLB. Tune after the first real run.
    http_req_failed: ['rate<0.01'],
    'http_req_duration{endpoint:translate}': ['p(95)<1500'],
  },
};

export default function () {
  const text = SENTENCES[Math.floor(Math.random() * SENTENCES.length)];
  const res = http.post(
    `${BASE_URL}/v1/translate`,
    JSON.stringify({ text, source_lang: 'eng_Latn', target_lang: 'hat_Latn' }),
    { headers: { 'Content-Type': 'application/json' }, tags: { endpoint: 'translate' } },
  );
  check(res, {
    'status 200': (r) => r.status === 200,
    'has translation': (r) => r.status === 200 && r.json('translation').length > 0,
  });
}
