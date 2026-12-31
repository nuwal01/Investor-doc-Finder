// Diagnostic preload only. Record stage names without inputs or paths.
const threads = require('node:worker_threads');
console.error(threads.isMainThread ? 'main_ready' : 'worker_ready');
if (threads.isMainThread) {
  threads.Worker = class extends threads.Worker {
    constructor(file, options = {}) {
      console.error('worker_requested');
      if (process.env.IDF_CAP_CODE === '1') {
        options.resourceLimits = {codeRangeSizeMb: 16, maxOldGenerationSizeMb: 96, maxYoungGenerationSizeMb: 8};
      }
      super(file, options);
      this.once('online', () => console.error('worker_online'));
    }
  };
}
