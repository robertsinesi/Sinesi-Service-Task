// node steps_asm.js ../asm/asm_template.html plain|limiter  -> the assembly page's steps (titles, text, hardware) as JSON
const fs = require("fs");
const t = fs.readFileSync(process.argv[2], "utf8"), VAR = process.argv[3] || "plain";
const a = t.indexOf("const MAIN="), b = t.indexOf("\n", t.indexOf('if(VAR==="limiter")STEPS.forEach'));
const code = t.slice(a, b);
const S = { counts: ["(parts counts)"] };
const STEPS = new Function("S", "VAR", "is", code + "\nreturn STEPS;")(S, VAR, (n, k) => n.indexOf(k) === 0);
console.log(JSON.stringify(STEPS.map(s => ({ ch: s.ch, ti: s.ti, tx: s.tx, hw: s.hw || [] }))));
