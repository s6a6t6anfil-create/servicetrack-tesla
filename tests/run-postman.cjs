// With Newman 6 installed, provide the local demo password via the environment.
// The CLI report omits request bodies, cookies and environment variables.
const newman = require('newman');
const collection = require('./customers.postman_collection.json');
const { DEMO_PASSWORD, DEMO_USER = 'mechanic', HTTP_PORT = '8187' } = process.env;
if (!DEMO_PASSWORD) throw new Error('DEMO_PASSWORD is required');
if (!/^[1-9][0-9]{0,4}$/.test(HTTP_PORT) || Number(HTTP_PORT) > 65535) {
  throw new Error('Invalid HTTP_PORT');
}
newman.run({
  collection,
  environment: {
    values: [
      { key: 'HTTP_PORT', value: HTTP_PORT },
      { key: 'DEMO_USER', value: DEMO_USER },
      { key: 'DEMO_PASSWORD', value: DEMO_PASSWORD },
    ],
  },
  reporters: 'cli',
  ignoreRedirects: true,
  timeoutRequest: 10000,
  bail: true,
}, (error, summary) => {
  if (error || summary.run.failures.length || summary.run.stats.assertions.total < 4) {
    process.exitCode = 1;
  }
});
