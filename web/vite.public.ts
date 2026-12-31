// Build-time classification only. Supabase remains responsible for validating JWTs.
function publicKey(value: string): boolean {
  if (/^sb_publishable_[A-Za-z0-9_-]+$/.test(value)) return true;
  if (!/^eyJ[\w-]+\.[\w-]+\.[\w-]+$/.test(value)) return false;
  try {
    return JSON.parse(Buffer.from(value.split('.')[1], 'base64url').toString('utf8')).role === 'anon';
  } catch { return false; }
}

export function validateBrowserSettings(env: Record<string, unknown>) {
  for (const [name, raw] of Object.entries(env)) {
    if (!name.startsWith('VITE_') || typeof raw !== 'string' || !raw.trim()) continue;
    const value = raw.trim();
    if (/SECRET|SERVICE_ROLE|GROQ_API_KEY|EXA_API_KEY|PASSWORD/i.test(name)
        || /sk_(test|live)_/.test(value)
        || (name === 'VITE_CLERK_PUBLISHABLE_KEY' && !/^pk_(test|live)_[A-Za-z0-9_-]+={0,2}$/.test(value))
        || value.includes('sb_secret_') || (value.startsWith('eyJ') && !publicKey(value))
        || (name === 'VITE_SUPABASE_PUBLISHABLE_KEY' && !publicKey(value))) {
      throw new Error('Unsafe browser configuration. Use only public settings and a Supabase publishable or legacy anon key.');
    }
  }
}

function secureOrigin(value: string) {
  try {
    const url = new URL(value);
    const host = url.hostname;
    return value === url.origin && url.protocol === 'https:' && url.port !== '0'
      && host.length <= 253 && /\.[a-z]+$/.test(host) && !/\.(?:localhost|local|internal|invalid|test)$/.test(host)
      && host.split('.').every(label => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label));
  } catch { return false; }
}

export function renderDefinitions(env: Record<string, string | undefined>) {
  const settings = {
    VITE_CLERK_PUBLISHABLE_KEY: env.VITE_CLERK_PUBLISHABLE_KEY ?? '',
    VITE_API_URL: env.VITE_API_URL ?? '',
    VITE_SUPABASE_URL: env.VITE_SUPABASE_URL ?? '',
    VITE_SUPABASE_PUBLISHABLE_KEY: env.VITE_SUPABASE_PUBLISHABLE_KEY ?? '',
  };
  if (!settings.VITE_CLERK_PUBLISHABLE_KEY || !secureOrigin(settings.VITE_API_URL) || !secureOrigin(settings.VITE_SUPABASE_URL)
      || !publicKey(settings.VITE_SUPABASE_PUBLISHABLE_KEY)) {
    throw new Error('Render requires two exact HTTPS DNS origins and public Clerk and Supabase keys.');
  }
  validateBrowserSettings(settings);
  return Object.fromEntries(Object.entries(settings).map(([key, value]) => [`import.meta.env.${key}`, JSON.stringify(value)]));
}
