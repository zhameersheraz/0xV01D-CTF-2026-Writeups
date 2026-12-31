const fs = require("fs");
const crypto = require("crypto");

global.window = {};
eval(fs.readFileSync("case.js", "utf8"));
const data = window.CASE.data;
const Arcade = require("./engine.js");
const rule = Arcade.rules.ghost;
const ORDER = ["D", "L", "R", "U", "W"];

function shortest(data) {
  const start = rule.start(data);
  let frontier = [{ state: start, path: "" }];
  const seen = new Set([start.p.join(",") + ",0"]);
  for (let depth = 0; depth <= data.limit; depth++) {
    const next = [];
    for (const { state, path } of frontier) {
      for (const move of ORDER) {
        const ns = rule.move(data, state, move);
        if (ns.reason) continue;
        if (rule.win(data, ns)) return { path: path + move, state: ns };
        const key = ns.p.join(",") + "," + ns.ticks;
        if (seen.has(key)) continue;
        seen.add(key);
        next.push({ state: ns, path: path + move });
      }
    }
    frontier = next;
  }
  return null;
}

const win = shortest(data);
const check = Arcade.replay(data, "ghost", win.path);
const digest = crypto.createHash("sha256").update(win.path).digest("hex");
const status = (check.reason || "OK") + "  ticks=" + check.ticks + "  pos=" + check.p;
console.log("shortest length : " + win.path.length);
console.log("sequence        : " + win.path);
console.log("replay check    : " + status);
console.log("sha256          : " + digest);
console.log("flag            : 0xV01D{" + digest.slice(0, 32) + "}");
