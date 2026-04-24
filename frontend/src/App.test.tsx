import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import App from "./App";

test("renders app heading", () => {
  global.fetch = (async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/api/sync/status")) {
      return {
        ok: true,
        json: async () => ({ is_running: false, stop_requested: false, last_error: null }),
      } as Response;
    }
    if (url.includes("/api/sync/logs")) {
      return {
        ok: true,
        json: async () => ({ lines: [] }),
      } as Response;
    }
    if (url.includes("/api/auth/status")) {
      return {
        ok: true,
        json: async () => ({ configured: true, authenticated: true }),
      } as Response;
    }
    if (url.includes("/api/folders")) {
      return {
        ok: true,
        json: async () => [],
      } as Response;
    }
    return {
      ok: true,
      json: async () => [],
    } as Response;
  }) as typeof fetch;
  render(<App />);
  expect(screen.getByText("Gmail Backup Search")).toBeDefined();
  expect(screen.getByText("Stop Sync")).toBeDefined();
});
