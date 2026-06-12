// Pure helpers for turning a raw access request into a tidy, display-ready
// line. Small on purpose: this is the code the agent edits live while the
// guardrails watch every tool call.

const ROLES = new Set(["viewer", "editor", "admin"]);

// Normalise a username: trim, lowercase, collapse inner whitespace.
export function normalizeUser(name) {
  if (typeof name !== "string") {
    throw new TypeError("username must be a string");
  }
  return name.trim().toLowerCase().replace(/\s+/g, " ");
}

// Validate a requested role against the allow-list.
export function isValidRole(role) {
  return ROLES.has(role);
}

// Build a single audit-friendly line for an access request.
// Throws on an unknown role so bad input never reaches the log.
export function formatRequest({ user, role, resource }) {
  if (!isValidRole(role)) {
    throw new RangeError(`unknown role: ${role}`);
  }
  const who = normalizeUser(user);
  return `access-request user=${who} role=${role} resource=${resource}`;
}

export { ROLES };
