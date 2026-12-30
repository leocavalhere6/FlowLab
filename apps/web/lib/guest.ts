export interface GuestCredentials {
  email: string;
  password: string;
}

interface GuestEnvironment {
  GUEST_MODE_ENABLED?: string;
  APP_ENV?: string;
  NODE_ENV?: string;
  VERCEL_ENV?: string;
  GUEST_EMAIL?: string;
  GUEST_PASSWORD?: string;
}

const DEFAULT_GUEST_CREDENTIALS: GuestCredentials = {
  email: "guest@flowlab.example.com",
  password: "dev_only_guest_access_change_me",
};

export function guestCredentials(
  environment: GuestEnvironment = process.env as GuestEnvironment,
): GuestCredentials | null {
  // O modo convidado fica habilitado por padrão em todos os ambientes.
  // Pode ser desabilitado explicitamente com GUEST_MODE_ENABLED=false.
  if (environment.GUEST_MODE_ENABLED === "false") {
    return null;
  }

  const hasCustomCredentials =
    environment.GUEST_EMAIL !== undefined ||
    environment.GUEST_PASSWORD !== undefined;

  const credentials = hasCustomCredentials
    ? {
        email: environment.GUEST_EMAIL?.trim(),
        password: environment.GUEST_PASSWORD,
      }
    : DEFAULT_GUEST_CREDENTIALS;

  const { email, password } = credentials;

  if (!email || !password) {
    return null;
  }

  return { email, password };
}

export function isGuestModeEnabled(
  environment: GuestEnvironment = process.env as GuestEnvironment,
): boolean {
  return guestCredentials(environment) !== null;
}
