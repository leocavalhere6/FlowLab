import { describe, expect, it } from "vitest";

import { parseSessionCookie } from "../lib/session";
import { guestCredentials, isGuestModeEnabled } from "../lib/guest";

describe("parseSessionCookie", () => {
  it("returns session values from a valid cookie", () => {
    expect(parseSessionCookie(JSON.stringify({ accessToken: "token-ficticio", workspaceId: "workspace-1" }))).toEqual({
      accessToken: "token-ficticio",
      workspaceId: "workspace-1",
    });
  });

  it.each([undefined, "", "not-json", "null", "{}", JSON.stringify({ accessToken: "token", workspaceId: "" })])(
    "rejects an invalid cookie value: %s",
    (value) => {
      expect(parseSessionCookie(value)).toBeNull();
    },
  );
});

describe("guestCredentials", () => {
  it("returns server-side demo credentials only in an enabled non-production environment", () => {
    const environment = {
      GUEST_MODE_ENABLED: "true",
      APP_ENV: "development",
      GUEST_EMAIL: "guest@example.com",
      GUEST_PASSWORD: "fictitious-password",
    };
    expect(guestCredentials(environment)).toEqual({
      email: "guest@example.com",
      password: "fictitious-password",
    });
    expect(isGuestModeEnabled(environment)).toBe(true);
  });

  it("uses fictitious defaults in development when guest variables are omitted", () => {
    expect(guestCredentials({ APP_ENV: "development", NODE_ENV: "development" })).toEqual({
      email: "guest@flowlab.example.com",
      password: "dev_only_guest_access_change_me",
    });
    expect(isGuestModeEnabled({ APP_ENV: "development", NODE_ENV: "development" })).toBe(true);
  });

  it("keeps guest access enabled in a production-built container configured for development", () => {
    expect(isGuestModeEnabled({ APP_ENV: "development", NODE_ENV: "production" })).toBe(true);
  });

  it.each([
    { GUEST_MODE_ENABLED: "false", APP_ENV: "development" },
    { GUEST_MODE_ENABLED: "true", APP_ENV: "production" },
    { NODE_ENV: "production" },
    { GUEST_MODE_ENABLED: "true", APP_ENV: "development", GUEST_EMAIL: "guest@example.com" },
  ])("disables guest mode for incomplete or production configuration: %s", (environment) => {
    expect(guestCredentials(environment)).toBeNull();
    expect(isGuestModeEnabled(environment)).toBe(false);
  });
});
