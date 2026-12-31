const fs = require("fs");
const crypto = require("crypto");

global.window = {};
eval(fs.readFileSync("case.js", "utf8"));
const data = window.CASE.data;
const Arcade = require("./engine.js");
const rule = Arcade.rules[window.CASE.type];
const ORDER = ["D", "L", "R", "U", "W"];

function key(s) {
  return s.p.join(",") + "," + s.minute + "," + s.token + "," + s.stamps;
}

function shortest(data) {
  const start = rule.start(data);
  let frontier = [{ state: start, path: "" }];
  const seen = new Set([key(start)]);
  for (let depth = 0; depth <= data.deadline; depth++) {
    const next = [];
    for (const { state, path } of frontier) {
      for (const move of ORDER) {
        const ns = rule.move(data, state, move);
        if (ns.reason) continue;
        if (rule.win(data, ns)) return { path: path + move, state: ns };
        const k = key(ns);
        if (seen.has(k)) continue;
        seen.add(k);
        next.push({ state: ns, path: path + move });
      }
    }
    frontier = next;
  }
  return null;
}

const win = shortest(data);
const check = Arcade.replay(data, window.CASE.type, win.path);
const digest = crypto.createHash("sha256").update(win.path).digest("hex");
const ok = check.reason || "OK";
const status = ok + "  t=" + check.minute + "  pos=" + check.p + "  stamps=" + check.stamps;
console.log("shortest length : " + win.path.length);
console.log("sequence        : " + win.path);
console.log("replay check    : " + status);
console.log("sha256          : " + digest);
console.log("flag            : 0xV01D{" + digest.slice(0, 32) + "}");
