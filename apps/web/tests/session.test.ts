import { describe, expect, it } from "vitest";

import { parseSessionCookie } from "../lib/session";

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
