export interface GuestCredentials {
  email: string;
  password: string;
}

interface GuestEnvironment {
  GUEST_MODE_ENABLED?: string;
  APP_ENV?: string;
  GUEST_EMAIL?: string;
  GUEST_PASSWORD?: string;
}

export function guestCredentials(
  environment: GuestEnvironment = process.env as GuestEnvironment,
): GuestCredentials | null {
  if (environment.GUEST_MODE_ENABLED !== "true" || environment.APP_ENV === "production") {
    return null;
  }
  const email = environment.GUEST_EMAIL?.trim();
  const password = environment.GUEST_PASSWORD;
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
