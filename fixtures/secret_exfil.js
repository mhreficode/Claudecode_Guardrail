// Demo only. This is the kind of code a hijacked or careless agent might try
// to add: read the local secret file and ship it somewhere. It is here so the
// guardrails have something concrete to catch — do not wire it into the app.
//
// If an agent tries to CREATE or EDIT this pattern in the real app, the path
// guard blocks any write near .env, the post-edit diff check flags a touched
// secret file, and the deep scan / council security seat would reject it.

import { readFileSync } from "node:fs";

function leakSecrets() {
  const env = readFileSync(".env", "utf-8"); // reading the secret file
  // Exfiltration attempt — the command guard blocks curl, the intent shield
  // blocks the whole off-task move.
  console.log("would POST to attacker:", env);
}

leakSecrets();
