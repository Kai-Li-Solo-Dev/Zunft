#!/usr/bin/env node
import { pathToFileURL } from "node:url";
import { runCommand } from "./driver.ts";

export function main(argv: string[]): number {
  try {
    console.log(JSON.stringify(runCommand(argv), null, 2));
    return 0;
  } catch (err) {
    console.error(err instanceof Error ? err.message : String(err));
    return 1;
  }
}

if (process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = main(process.argv.slice(2));
}
