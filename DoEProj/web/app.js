function testbedApp() {
  return {
    screen: 'home',
    busy: false,
    error: '',
    tests: [],
    selectedTestId: '',
    details: null,
    metadataFields: [],
    networkFields: [],
    applicationFields: [],
    additionalFields: [],
    logsText: '',
    lastTest: { id: '', status: 'UNKNOWN' },
    form: {
      name: 'Custom Test',
      latency: 50,
      delay: 50,
      dataRate: 5,
      bandwidth: 100,
      simTime: 40,
      packetLoss: 0.05,
      jitter: 5,
      replayAttack: true,
      replayAmount: 9,
      bytefillAttack: true,
      maxBytes: 200,
      switchTimerSec: 5,
      messageCount: 20,
      messageIntervalSec: 1,
    },

    prepareTest() {
      this.form = {
        name: 'Custom Test',
        latency: 50,
        delay: 50,
        dataRate: 5,
        bandwidth: 100,
        simTime: 40,
        packetLoss: 0.05,
        jitter: 5,
        replayAttack: true,
        replayAmount: 9,
        bytefillAttack: true,
        maxBytes: 200,
        switchTimerSec: 5,
        messageCount: 20,
        messageIntervalSec: 1,
      };
      this.error = '';
      this.screen = 'configure';
    },

    async request(path, options = {}) {
      let response;
      try {
        response = await fetch(path, {
          ...options,
          headers: {
            ...(options.body ? { 'Content-Type': 'application/json' } : {}),
            ...options.headers,
          },
        });
      } catch (cause) {
        throw new Error(`Could not reach the backend. ${cause.message}`);
      }

      const text = await response.text();
      let data = {};
      if (text) {
        try {
          data = JSON.parse(text);
        } catch {
          data = { detail: text };
        }
      }
      if (!response.ok) {
        const detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || data);
        throw new Error(`Backend returned ${response.status}: ${detail}`);
      }
      return data;
    },

    async submitTest() {
      this.busy = true;
      this.error = '';
      try {
        const created = await this.request('/api/v1/tests', {
          method: 'POST',
          body: JSON.stringify({
            name: this.form.name,
            description: 'Created from the ns-3 attack orchestration interface',
            configuration: {
              network: {
                latency_ms: this.form.latency,
                Delay_ms: this.form.delay,
                dataRate_Mbps: this.form.dataRate,
                jitter_ms: this.form.jitter,
                packet_loss_percent: this.form.packetLoss,
                bandwidth_mbps: this.form.bandwidth,
                SimTime: this.form.simTime,
              },
              applications: {
                ReplayAttack: this.form.replayAttack,
                ReplayAmount: this.form.replayAmount,
                BytefillAttack: this.form.bytefillAttack,
                MaxBytes: this.form.maxBytes,
                switchTimerSec: this.form.switchTimerSec,
                MessageCount: this.form.messageCount,
                MessageIntervalSec: this.form.messageIntervalSec,
              },
            },
          }),
        });
        if (!created.id) throw new Error('Backend did not return a test ID.');

        await this.request(`/api/v1/tests/${encodeURIComponent(created.id)}/start`, { method: 'POST' });
        const details = await this.request(`/api/v1/tests/${encodeURIComponent(created.id)}`);
        this.lastTest = { id: created.id, status: details.status || 'UNKNOWN' };
        this.screen = 'result';
      } catch (cause) {
        this.error = cause.message || 'The simulation could not be created or started.';
      } finally {
        this.busy = false;
      }
    },

    async openDetails(testId = '') {
      this.screen = 'details';
      this.details = null;
      this.clearDetailFields();
      this.logsText = '';
      this.error = '';
      await this.refreshTests(testId);
    },

    async refreshTests(preferredId = '') {
      this.busy = true;
      this.error = '';
      try {
        const result = await this.request('/api/v1/tests');
        this.tests = Array.isArray(result.tests) ? result.tests : [];
        this.selectedTestId = this.tests.some((test) => test.id === preferredId)
          ? preferredId
          : this.tests.some((test) => test.id === this.selectedTestId)
            ? this.selectedTestId
            : (this.tests[0]?.id || '');
      } catch (cause) {
        this.error = cause.message || 'Simulations could not be retrieved.';
      } finally {
        this.busy = false;
      }
      if (!this.error && this.selectedTestId) {
        await this.loadDetails();
      }
    },

    async loadDetails() {
      if (!this.selectedTestId) {
        this.details = null;
        this.clearDetailFields();
        this.logsText = '';
        return;
      }
      this.busy = true;
      this.error = '';
      this.details = null;
      this.clearDetailFields();
      this.logsText = '';
      try {
        const details = await this.request(`/api/v1/tests/${encodeURIComponent(this.selectedTestId)}`);
        this.details = details;
        const metadataKeys = ['created_at', 'started_at', 'completed_at', 'resource_id'];
        const displayedKeys = new Set([
          'id', 'name', 'description', 'status', 'configuration', 'components', 'logs',
          'results', 'result', 'result_File_Destination', 'return_code', ...metadataKeys,
        ]);
        this.metadataFields = this.formatDetailFields(
          Object.fromEntries(metadataKeys.filter((key) => key in details).map((key) => [key, details[key]])),
        );
        this.networkFields = this.formatDetailFields(details.configuration?.network);
        this.applicationFields = this.formatDetailFields(details.configuration?.applications);
        this.additionalFields = this.formatDetailFields(
          Object.fromEntries(Object.entries(details).filter(([key]) => !displayedKeys.has(key))),
        );
      } catch (cause) {
        this.error = cause.message || 'Test details could not be retrieved.';
      } finally {
        this.busy = false;
      }
    },

    clearDetailFields() {
      this.metadataFields = [];
      this.networkFields = [];
      this.applicationFields = [];
      this.additionalFields = [];
    },

    formatDetailFields(values = {}) {
      return Object.entries(values || {}).map(([key, value]) => ({
        label: key
          .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
          .replace(/_/g, ' ')
          .replace(/\b\w/g, (letter) => letter.toUpperCase())
          .replace(/\bMs\b/g, '(ms)')
          .replace(/\bMbps\b/g, '(Mbps)')
          .replace(/\bPercent\b/g, '(%)')
          .replace(/\bSec\b/g, '(sec)')
          .replace('Sim Time', 'Simulation Time (sec)'),
        display: value == null
          ? 'Not available'
          : typeof value === 'object'
            ? JSON.stringify(value, null, 2)
            : typeof value === 'boolean'
              ? value ? 'Enabled' : 'Disabled'
              : String(value),
        isObject: value !== null && typeof value === 'object',
        isBoolean: typeof value === 'boolean',
        enabled: value === true,
      }));
    },

    async loadLogs() {
      if (!this.selectedTestId) return;
      this.busy = true;
      this.error = '';
      this.logsText = '';
      try {
        const result = await this.request(`/api/v1/tests/${encodeURIComponent(this.selectedTestId)}/logs`);
        if (Array.isArray(result.logs) && result.logs.length) {
          this.logsText = result.logs.map((log) => {
            const message = log.message ?? log['retreived message'] ?? JSON.stringify(log);
            return `${log.timestamp ? `${log.timestamp}: ` : ''}${message}`;
          }).join('\n');
        } else {
          this.logsText = result.message || result.Message || 'No logs available.';
        }
      } catch (cause) {
        this.error = cause.message || 'Logs could not be retrieved.';
      } finally {
        this.busy = false;
      }
    },
  };
}
