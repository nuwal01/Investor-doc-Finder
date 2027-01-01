export function ownerAccessError(code?: string) {
  if (code === 'PGRST202') return 'Personal storage is unavailable. The database ownership function is missing from the API schema.';
  if (code === 'PGRST301' || code === 'PGRST303') return 'The database rejected this session. Sign in again or contact support.';
  return 'Unable to verify access to your database.';
}

export function verifiedOwner(value: unknown) {
  return typeof value === 'string' && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(value);
}
