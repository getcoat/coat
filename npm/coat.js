#!/usr/bin/env node
import { spawnSync } from "node:child_process"
import { readFileSync } from "node:fs"

const { version } = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf8"))
const { error, status } = spawnSync("uvx", [`getcoat@${version}`, ...process.argv.slice(2)], { stdio: "inherit" })

if (error?.code === "ENOENT") {
  console.error("coat: this needs uv. Install it from https://docs.astral.sh/uv/ and try again.")
} else if (error) {
  console.error(`coat: could not start uvx: ${error.message}`)
}
process.exitCode = error ? 2 : (status ?? 1)
