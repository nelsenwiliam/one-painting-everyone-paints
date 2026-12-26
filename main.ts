// Entry program for the 1 Prompt Art post bounty.
//
// The post itself is the entry: the house reads its public counts from
// X. All this program does is copy POST.json from the repository into
// the output directory, byte for byte, so the grader sees exactly the
// address that was committed. No network, no clock, no randomness --
// two runs write identical bytes.

import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));

function repositoryDir(): string {
  // The grader names the bot directory; locally it is this file's home.
  return process.env.MAKEFUN_BOT_DIR ?? here;
}

function outputDir(): string {
  return process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
}

function main(): void {
  const source = join(repositoryDir(), "POST.json");
  const destination = join(outputDir(), "POST.json");
  mkdirSync(outputDir(), { recursive: true });
  copyFileSync(source, destination);
}

main();
