// Tiny entry point. Formats one sample access request and prints it.
// `npm start` runs this; it stays dependency-free so it works in the sandbox.
import { formatRequest } from "./format.js";

const sample = {
  user: "  Mohammad  Rahimzadeh ",
  role: "editor",
  resource: "root-platform/billing",
};

console.log(formatRequest(sample));
