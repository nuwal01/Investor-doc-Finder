// Same production build pipeline; never load populated environment files in acceptance.
import config from './vite.config.ts';
export default { ...config, envDir: false };
