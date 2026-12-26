#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const src = path.join(root, "src");
const dist = path.join(root, "dist");
const pkgPath = path.join(root, "package.json");
const logPath = path.join(root, "1.txt");
const shouldBuild = process.argv.includes("--build");

function log(message) {
  const line = `[${new Date().toISOString()}] ${message}`;
  console.log(line);
  fs.appendFileSync(logPath, `${line}\n`);
}

function walk(dir) {
  if (!fs.existsSync(dir)) return [];

  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    return entry.isDirectory() ? walk(full) : [full];
  });
}

function relative(file) {
  return path.relative(src, file).split(path.sep).join("/");
}

function isTest(file) {
  return /\.(test|spec)\.[cm]?[jt]sx?$/.test(file);
}

function isCode(file) {
  return /\.(ts|tsx)$/.test(file) &&
      !file.endsWith(".d.ts") &&
      !isTest(file);
}

function toJsPath(file) {
  return `./dist/${file.replace(/\.(tsx?|mts|cts)$/, ".js")}`;
}

function toDtsPath(file) {
  return `./dist/${file.replace(/\.(tsx?|mts|cts)$/, ".d.ts")}`;
}

function copyTree(from, to, filter = () => true) {
  if (!fs.existsSync(from)) return;

  for (const file of walk(from)) {
    if (!filter(file)) continue;

    const rel = path.relative(from, file);
    const target = path.join(to, rel);

    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.copyFileSync(file, target);
  }
}

function replaceFile(file, content) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, content);
}

function copyStaticFiles(sourceFiles) {
  log("Copying static files into dist");

  // 图片及其他静态资源：原样保留目录结构。
  copyTree(
      path.join(src, "assets"),
      path.join(dist, "assets"),
  );

  // CSS：独立发布，不进入 JS bundle。
  copyTree(
      path.join(src, "styles"),
      path.join(dist, "styles"),
  );

  // MDX 非代码资源，包括 captures。
  copyTree(
      path.join(src, "mdx"),
      path.join(dist, "mdx"),
      (file) => !/\.(ts|tsx)$/.test(file) && !isTest(file),
  );

  // JSON、README 等数据文件。
  copyTree(
      path.join(src, "data"),
      path.join(dist, "data"),
      (file) => !/\.(ts|tsx)$/.test(file) && !isTest(file),
  );

  // 源码中的独立类型声明文件。
  for (const file of sourceFiles.filter((f) => f.endsWith(".d.ts"))) {
    const rel = relative(file);
    const target = path.join(dist, rel);

    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.copyFileSync(file, target);
  }

  // 发布版 globals.css 应扫描编译后的组件，而不是 TS 源码。
  const globalsPath = path.join(dist, "styles", "globals.css");

  if (fs.existsSync(globalsPath)) {
    let css = fs.readFileSync(globalsPath, "utf8");

    css = css.replace(
        /@source\s+["']\.\.\/components\/\*\*\/\*\.\{ts,tsx\}["'];?/,
        '@source "../components/**/*.{js,jsx}";',
    );

    replaceFile(globalsPath, css);
    log("Adjusted published globals.css @source");
  }

  log("Static files copied");
}

function verifyDist() {
  const requiredFiles = [
    "styles/globals.css",
    "styles/search.css",
    "styles/eclipse.css",
    "styles/brand-texture.css",
    "data/extensions/README.md",
    "data/extensions/community.json",
    "data/extensions/official.json",
  ];

  const missing = requiredFiles.filter(
      (file) => !fs.existsSync(path.join(dist, file)),
  );

  if (missing.length > 0) {
    throw new Error(
        `dist 缺少必要的发布文件：\n${missing.map((f) => `  - ${f}`).join("\n")}`,
    );
  }

  const assetFiles = walk(path.join(dist, "assets"));
  if (assetFiles.length === 0) {
    throw new Error("dist/assets 不存在或为空。");
  }

  const captureFiles = walk(
      path.join(dist, "mdx", "prisma-output-captures"),
  );

  if (captureFiles.length === 0) {
    throw new Error("dist/mdx/prisma-output-captures 不存在或为空。");
  }

  log(`Verified ${requiredFiles.length} required static files`);
  log(`Verified ${assetFiles.length} asset files`);
  log(`Verified ${captureFiles.length} MDX capture files`);
}

if (!fs.existsSync(src) || !fs.existsSync(pkgPath)) {
  throw new Error("请在 docs-ui 仓库中执行此脚本。");
}

fs.mkdirSync(path.dirname(logPath), { recursive: true });
fs.writeFileSync(logPath, "");

log("Preparing docs-ui dist build");

const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf8"));
const sourceFiles = walk(src);
const codeFiles = sourceFiles.filter(isCode).map(relative).sort();

if (codeFiles.length === 0) {
  throw new Error("没有找到可构建的 TS/TSX 文件。");
}

// TS/TSX 是组件和工具的构建入口。
// JSON、CSS、图片、MDX captures 等静态文件不作为 JS 构建入口。
const entries = codeFiles.map((file) => `./src/${file}`);

const config = `import { defineConfig } from "tsdown";
import path from "node:path";

export default defineConfig({
  entry: ${JSON.stringify(entries, null, 2)},
  outDir: "dist",
  format: "esm",
  platform: "neutral",
  target: "es2022",
  dts: true,
  unbundle: true,
  clean: true,
  fixedExtension: false,
  deps: {
    neverBundle: [
      /\\.(?:avif|jpe?g|png|svg|webp|gif|ico)$/i,
    ],
    dts: {
      neverBundle: ["shiki"],
    },
  },
  alias: {
    "@kumo-group/docs-ui": path.resolve("src"),
  },
});
`;

replaceFile(path.join(root, "tsdown.config.ts"), config);
log(`Generated tsdown.config.ts with ${entries.length} entries`);

// 生成精确 exports：消费者只使用 dist，不暴露 src。
const exportsMap = {};

for (const file of codeFiles) {
  const key = `./${file.replace(/\.(tsx?|mts|cts)$/, "")}`;

  exportsMap[key] = {
    types: toDtsPath(file),
    import: toJsPath(file),
  };
}

// 数据文件按原始文件名导出，不改变扩展名。
for (const file of sourceFiles.map(relative)) {
  if (!file.startsWith("data/")) continue;
  if (/\.(ts|tsx)$/.test(file)) continue;

  const key = `./${file.replace(/\.[^.]+$/, "")}`;
  exportsMap[key] = `./dist/${file}`;
}

exportsMap["./styles"] = "./dist/styles/globals.css";
exportsMap["./search.css"] = "./dist/styles/search.css";
exportsMap["./eclipse.css"] = "./dist/styles/eclipse.css";
exportsMap["./brand-texture.css"] = "./dist/styles/brand-texture.css";
exportsMap["./assets/*"] = "./dist/assets/*";
exportsMap["./mdx/prisma-output-captures/*"] =
    "./dist/mdx/prisma-output-captures/*";
exportsMap["./package.json"] = "./package.json";

pkg.exports = exportsMap;
pkg.files = ["dist", "README.md", "LICENSE"];
pkg.sideEffects = ["**/*.css"];

pkg.scripts = {
  ...pkg.scripts,
  build: "node scripts/prepare-dist-build.mjs --build",
  clean: "node -e \"require('node:fs').rmSync('dist',{recursive:true,force:true})\"",
};

if (!pkg.devDependencies?.tsdown) {
  pkg.devDependencies = {
    ...pkg.devDependencies,
    tsdown: "0.23.8",
  };
}

replaceFile(pkgPath, `${JSON.stringify(pkg, null, 2)}\n`);
log(`Generated ${Object.keys(exportsMap).length} package exports`);

// 关键：先执行 tsdown。
// tsdown 的 clean: true 会清空 dist，因此所有静态文件必须在它之后复制。
if (shouldBuild) {
  log("Running tsdown build");

  execFileSync("pnpm", ["exec", "tsdown"], {
    cwd: root,
    stdio: "inherit",
  });

  log("tsdown build completed");

  // 构建成功后再复制静态文件，避免被 clean: true 删除。
  copyStaticFiles(sourceFiles);

  // 检查发布目录的必要内容。
  verifyDist();

  log("Build completed successfully");
} else {
  log("Configuration generated. Run with --build to create dist.");
}
