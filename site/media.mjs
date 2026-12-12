import { createHash } from "node:crypto";
import { createReadStream, createWriteStream } from "node:fs";
import { readFile, mkdir, rename, rm } from "node:fs/promises";
import { pipeline } from "node:stream/promises";
const files = JSON.parse(await readFile("media.json", "utf8"));
async function hash(path) {
  const h = createHash("sha256");
  for await (const chunk of createReadStream(path)) h.update(chunk);
  return h.digest("hex");
}
await mkdir("media", { recursive: true });
for (const [file, expected] of Object.entries(files)) {
  const target = "media/" + file;
  const current = await hash(target).catch((e) => {
    if (e.code !== "ENOENT") throw e;
  });
  if (current === expected) continue;
  if (current)
    throw new Error("Different local file, refusing to overwrite " + file);
  const tmp = target + ".part";
  try {
    const response = await fetch("https://k4c.dev/dance-studies/" + file);
    if (!response.ok) throw new Error(file + " returned " + response.status);
    await pipeline(response.body, createWriteStream(tmp));
    if ((await hash(tmp)) !== expected)
      throw new Error("Checksum mismatch for " + file);
    await rename(tmp, target);
  } finally {
    await rm(tmp, { force: true });
  }
}
console.log("Verified " + Object.keys(files).length + " study files.");
