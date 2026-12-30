import { describe, expect, it } from "vitest";

import { guestCredentials, isGuestModeEnabled } from "../lib/guest";
import { parseSessionCookie } from "../lib/session";

describe("parseSessionCookie", () => {
  it("returns session values from a valid cookie", () => {
    expect(
      parseSessionCookie(
        JSON.stringify({
          accessToken: "token-ficticio",
          workspaceId: "workspace-1",
        }),
      ),
    ).toEqual({
      accessToken: "token-ficticio",
      workspaceId: "workspace-1",
    });
  });

  it.each([
    undefined,
    "",
    "not-json",
    "null",
    "{}",
    JSON.stringify({ accessToken: "token", workspaceId: "" }),
  ])("rejects an invalid cookie value: %s", (value) => {
    expect(parseSessionCookie(value)).toBeNull();
  });
});

describe("guestCredentials", () => {
  it("returns custom guest credentials when configured", () => {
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

  it("uses fictitious defaults when guest variables are omitted", () => {
    const environment = {
      APP_ENV: "development",
      NODE_ENV: "development",
    };

    expect(guestCredentials(environment)).toEqual({
      email: "guest@flowlab.example.com",
      password: "dev_only_guest_access_change_me",
    });

    expect(isGuestModeEnabled(environment)).toBe(true);
  });

  it("keeps guest access enabled in a production-built container configured for development", () => {
    expect(
      isGuestModeEnabled({
        APP_ENV: "development",
        NODE_ENV: "production",
      }),
    ).toBe(true);
  });

  it.each([
    {
      environment: { GUEST_MODE_ENABLED: "false", APP_ENV: "development" },
      expected: null,
    },
    {
      environment: { GUEST_MODE_ENABLED: "true", APP_ENV: "production" },
      expected: {
        email: "guest@flowlab.example.com",
        password: "dev_only_guest_access_change_me",
      },
    },
    {
      environment: { NODE_ENV: "production" },
      expected: {
        email: "guest@flowlab.example.com",
        password: "dev_only_guest_access_change_me",
      },
    },
    {
      environment: {
        GUEST_MODE_ENABLED: "true",
        APP_ENV: "development",
        GUEST_EMAIL: "guest@example.com",
      },
      expected: null,
    },
  ])(
    "returns the expected credentials for environment configuration: $environment",
    ({ environment, expected }) => {
      expect(guestCredentials(environment)).toEqual(expected);
      expect(isGuestModeEnabled(environment)).toBe(expected !== null);
    },
  );
});
