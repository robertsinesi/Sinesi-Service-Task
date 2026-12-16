// Print the walkthrough's steps (from template.html) as JSON, for explain_check.py.  Usage: node steps_json.js template.html [limiter]
const fs = require("fs");
const t = fs.readFileSync(process.argv[2], "utf8"), VAR = process.argv[3] === "limiter" ? "limiter" : "plain";
const a = t.indexOf("const CARD="), b1 = t.indexOf("// ---------------------------------------------------------------- framing"), b2 = t.indexOf("// ---------------------------------------------------------------- state and animation"), b = b1 > a ? b1 : b2;
const code = t.slice(a, b).replace(/document\.title=[^;]*;/g, "");
const f = new Function("VAR", code + "; return {STEPS, D};");
const r = f(VAR);
console.log(JSON.stringify({D: r.D, steps: r.STEPS.map(s => ({ti: s.ti, st: s.st || {}, seq: s.seq || [], focus: s.focus || null, ctx: s.ctx || [], hide: s.hide || [], cr: s.cr || null}))}));
