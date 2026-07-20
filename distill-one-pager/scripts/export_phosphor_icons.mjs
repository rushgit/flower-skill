#!/usr/bin/env node

import { access, copyFile, mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

function usage(exitCode = 0) {
  const stream = exitCode === 0 ? process.stdout : process.stderr;
  stream.write(
    "Usage: node export_phosphor_icons.mjs --package-dir PATH --output-dir PATH " +
      "[--weight regular] IconName [IconName ...]\n"
  );
  process.exit(exitCode);
}

const args = process.argv.slice(2);
let packageDir = "";
let outputDir = "";
let weight = "regular";
const iconNames = [];

for (let index = 0; index < args.length; index += 1) {
  const value = args[index];
  if (value === "--help" || value === "-h") usage(0);
  if (value === "--package-dir") {
    packageDir = args[++index] ?? "";
  } else if (value === "--output-dir") {
    outputDir = args[++index] ?? "";
  } else if (value === "--weight") {
    weight = args[++index] ?? "";
  } else if (value.startsWith("-")) {
    throw new Error(`Unknown option: ${value}`);
  } else {
    iconNames.push(value);
  }
}

if (!packageDir || !outputDir || iconNames.length === 0) usage(2);
if (!/^(thin|light|regular|bold|fill|duotone)$/.test(weight)) {
  throw new Error(`Unsupported Phosphor weight: ${weight}`);
}
for (const name of iconNames) {
  if (!/^[A-Z][A-Za-z0-9]*$/.test(name)) {
    throw new Error(`Invalid icon name: ${name}`);
  }
}

packageDir = path.resolve(packageDir);
outputDir = path.resolve(outputDir);
const nodeModulesDir = path.resolve(packageDir, "..", "..");
const reactEntry = path.join(nodeModulesDir, "react", "index.js");
const reactDomServerEntry = path.join(nodeModulesDir, "react-dom", "server.node.js");
const licenseEntry = path.join(packageDir, "LICENSE");

await Promise.all([reactEntry, reactDomServerEntry, licenseEntry].map((entry) => access(entry)));
const reactModule = await import(pathToFileURL(reactEntry).href);
const serverModule = await import(pathToFileURL(reactDomServerEntry).href);
const React = reactModule.default ?? reactModule;
const renderToStaticMarkup =
  serverModule.renderToStaticMarkup ?? serverModule.default?.renderToStaticMarkup;
if (typeof React.createElement !== "function" || typeof renderToStaticMarkup !== "function") {
  throw new Error("Unable to load React and react-dom/server from the supplied package tree");
}

await mkdir(outputDir, { recursive: true });
await copyFile(licenseEntry, path.join(outputDir, "PHOSPHOR-LICENSE.txt"));

for (const name of iconNames) {
  const modulePath = path.join(packageDir, "dist", "ssr", `${name}.es.js`);
  await access(modulePath);
  const iconModule = await import(pathToFileURL(modulePath).href);
  const Icon = iconModule[name] ?? iconModule[`${name}Icon`];
  if (!Icon) throw new Error(`Icon export not found: ${name}`);
  const markup = renderToStaticMarkup(
    React.createElement(Icon, {
      xmlns: "http://www.w3.org/2000/svg",
      size: 256,
      weight,
      color: "currentColor",
      "aria-hidden": "true",
    })
  );
  await writeFile(path.join(outputDir, `${name}.svg`), `${markup}\n`, "utf8");
}

process.stdout.write(
  `Exported ${iconNames.length} Phosphor icon(s) to ${outputDir} with license.\n`
);
