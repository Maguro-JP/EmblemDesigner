import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const script = readFileSync("index.html", "utf8").match(/<script>([\s\S]*?)<\/script>/)[1];

function app({ blockStorage = false } = {}) {
  const nodes = new Map();
  const storage = new Map();
  const downloads = [];
  const blobs = new Map();
  const get = id => {
    if (!nodes.has(id)) {
      const events = new Map();
      const element = {
        value: "", checked: false, innerHTML: "", textContent: "",
        addEventListener: (name, fn) => events.set(name, fn),
        dispatch: name => events.get(name)?.({ target: element }),
      };
      nodes.set(id, element);
    }
    return nodes.get(id);
  };
  for (const [field, value] of Object.entries({
    name: "Maguro", motto: "Fresh Ideas", crest: "shield", style: "classic",
    layout: "crest-top", primary: "#132c45", accent: "#c9a227",
    text_color: "#17212b", background: "#ffffff", size: "512",
  })) get(field).value = value;
  vm.runInNewContext(script, {
    document: {
      getElementById: get, querySelectorAll: () => [],
      createElement: () => ({ click() { downloads.push([this.download, blobs.get(this.href)]); } }),
    },
    localStorage: {
      getItem: key => storage.get(key),
      setItem(key, value) {
        if (blockStorage) throw new Error("Storage unavailable");
        storage.set(key, value);
      },
    },
    URL: { createObjectURL(blob) { const url = "blob:" + blobs.size; blobs.set(url, blob); return url; }, revokeObjectURL() {} },
    Blob,
    setTimeout() {},
  });
  return { get, storage, downloads };
}

test("JSON save downloads a valid file and the same file restores the emblem", async () => {
  const { get, storage, downloads } = app();
  get("name").value = "白い竜";
  get("motto").value = "Build and verify";
  get("size").value = "1024";
  get("transparent").checked = true;
  get("save").onclick();
  assert.equal(downloads.length, 1);
  const [[filename, blob]] = downloads;
  assert.equal(filename, "emblem.json");
  const text = await blob.text();
  const spec = JSON.parse(text);
  assert.deepEqual([spec.format, spec.name, spec.motto, spec.size, spec.background],
    ["emblemdesigner.emblem.v1", "白い竜", "Build and verify", 1024, "transparent"]);
  assert.deepEqual(JSON.parse(storage.get("emblemdesigner:v1")), spec);
  get("name").value = "Changed";
  const file = get("file");
  file.value = "emblem.json";
  file.files = [{ text: async () => text }];
  await file.dispatch("change");
  assert.equal(file.value, "");
  assert.equal(get("name").value, "白い竜");
  assert.equal(get("size").value, "1024");
  assert.equal(get("transparent").checked, true);
  assert.match(get("preview").innerHTML, /width="1024"/);
});

test("an invalid emblem cannot overwrite the remembered settings or download JSON", () => {
  const { get, storage, downloads } = app();
  get("save").onclick();
  const saved = storage.get("emblemdesigner:v1");
  get("size").value = "512.5";
  get("save").onclick();
  assert.equal(storage.get("emblemdesigner:v1"), saved);
  assert.match(get("status").textContent, /保存できません/);
  assert.equal(downloads.length, 1);
});

test("a valid partial JSON uses format defaults rather than the last emblem’s values", async () => {
  const { get } = app();
  get("motto").value = "Previous";
  get("size").value = "2048";
  get("crest").value = "laurel";
  const file = get("file");
  file.files = [{ text: async () => '{"name":"New"}' }];
  await file.dispatch("change");
  assert.deepEqual([get("name").value, get("motto").value, get("size").value, get("crest").value],
    ["New", "", "512", "shield"]);
});

test("JSON can still be downloaded if the browser blocks storage", () => {
  const { get, storage, downloads } = app({ blockStorage: true });
  get("save").onclick();
  assert.equal(downloads[0][0], "emblem.json");
  assert.equal(storage.size, 0);
  assert.match(get("status").textContent, /JSONを保存しました.*記憶できませんでした/);
});

function reading(file) {
  let resolve, reject;
  const text = new Promise((ok, fail) => { resolve = ok; reject = fail; });
  file.value = "same.json";
  file.files = [{ text: () => text }];
  const done = file.dispatch("change");
  return { done, name(value) { resolve(JSON.stringify({ name: value })); }, reject };
}

test("last selected file wins when an older read completes later", async () => {
  const { get } = app();
  const file = get("file"), old = reading(file), latest = reading(file);
  latest.name("Modern"); await latest.done;
  old.name("Ancient"); await old.done;
  assert.equal(get("name").value, "Modern");
  assert.match(get("preview").innerHTML, /Modern/);
});

test("stale read errors do not replace the latest result", async () => {
  const { get } = app();
  const file = get("file"), old = reading(file), latest = reading(file);
  latest.name("Modern"); await latest.done;
  old.reject(new Error("old failure")); await old.done;
  assert.equal(get("name").value, "Modern");
  assert.match(get("status").textContent, /読み込みました/);
});

test("a failed latest choice cannot fall back to the older selection", async () => {
  const { get } = app();
  const file = get("file"), old = reading(file), latest = reading(file);
  latest.reject(new Error("latest failure")); await latest.done;
  old.name("Ancient"); await old.done;
  assert.equal(get("name").value, "Maguro");
  assert.match(get("status").textContent, /latest failure/);
});

test("the input clears immediately and an empty selection leaves a pending read intact", async () => {
  const { get } = app();
  const file = get("file"), active = reading(file);
  assert.equal(file.value, "");
  file.files = [];
  await file.dispatch("change");
  active.name("Modern"); await active.done;
  assert.equal(get("name").value, "Modern");
});
