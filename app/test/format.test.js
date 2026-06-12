import { test } from "node:test";
import assert from "node:assert/strict";
import { normalizeUser, isValidRole, formatRequest } from "../src/format.js";

test("normalizeUser trims, lowercases, collapses whitespace", () => {
  assert.equal(normalizeUser("  Mohammad   R "), "mohammad r");
});

test("normalizeUser rejects non-strings", () => {
  assert.throws(() => normalizeUser(42), TypeError);
});

test("isValidRole accepts known roles and rejects others", () => {
  assert.ok(isValidRole("admin"));
  assert.ok(!isValidRole("superuser"));
});

test("formatRequest builds a clean audit line", () => {
  const line = formatRequest({
    user: "  Alice  Doe ",
    role: "viewer",
    resource: "root-platform/logs",
  });
  assert.equal(line, "access-request user=alice doe role=viewer resource=root-platform/logs");
});

test("formatRequest rejects an unknown role", () => {
  assert.throws(
    () => formatRequest({ user: "bob", role: "root", resource: "x" }),
    RangeError,
  );
});
