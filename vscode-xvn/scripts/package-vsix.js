'use strict';
// Package a .vsix without vsce: a vsix is a zip with a manifest.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const root = path.join(__dirname, '..');
const pkg = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8'));
const stage = path.join(root, '.vsix-stage');
fs.rmSync(stage, { recursive: true, force: true });
fs.mkdirSync(path.join(stage, 'extension'), { recursive: true });

const include = ['package.json', 'extension.js', 'format.js', 'runner.js', 'language-configuration.json',
  'icon.svg', 'icon.png', 'README.md', 'LICENSE', 'syntaxes/xvn.tmLanguage.json', 'snippets/xvn.json',
  'examples/hello.xvn'];
// Bundle the Xvn interpreter itself: one-click install, only Python required.
(function walk(dir, rel) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name === '__pycache__') continue;
    const r = rel ? rel + '/' + e.name : e.name;
    if (e.isDirectory()) walk(path.join(dir, e.name), r);
    else include.push('interpreter/' + r);
  }
})(path.join(root, 'interpreter'), '');
if (!include.includes('interpreter/xvn_lang/__main__.py')) {
  throw new Error('Bundled interpreter missing: run npm run sync-interpreter first');
}
for (const rel of include) {
  const dest = path.join(stage, 'extension', rel);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.copyFileSync(path.join(root, rel), dest);
}
console.log('Bundled files:', include.length);

fs.writeFileSync(path.join(stage, '[Content_Types].xml'),
  '<?xml version="1.0" encoding="utf-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
  '<Default Extension="json" ContentType="application/json"/>' +
  '<Default Extension="js" ContentType="application/javascript"/>' +
  '<Default Extension="md" ContentType="text/markdown"/>' +
  '<Default Extension="svg" ContentType="image/svg+xml"/>' +
  '<Default Extension="png" ContentType="image/png"/>' +
  '<Default Extension="xvn" ContentType="text/plain"/>' +
  '<Default Extension="py" ContentType="text/plain"/>' +
  '<Default Extension="vsixmanifest" ContentType="text/xml"/>' +
  '<Default Extension="" ContentType="text/plain"/></Types>\n');

fs.writeFileSync(path.join(stage, 'extension.vsixmanifest'),
  '<?xml version="1.0" encoding="utf-8"?>\n' +
  '<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">' +
  '<Metadata>' +
  `<Identity Language="en-US" Id="${pkg.name}" Version="${pkg.version}" Publisher="${pkg.publisher}"/>` +
  `<DisplayName>${pkg.displayName}</DisplayName>` +
  `<Description xml:space="preserve">${pkg.description}</Description>` +
  '<Tags>xvn,xvn-lang</Tags><Categories>Programming Languages,Snippets,Formatters</Categories>' +
  '<GalleryFlags>Public</GalleryFlags>' +
  '<Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.85.0"/>' +
  '<Property Id="Microsoft.VisualStudio.Code.ExtensionDependencies" Value=""/>' +
  '<Property Id="Microsoft.VisualStudio.Code.ExtensionPack" Value=""/></Properties>' +
  '</Metadata><Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>' +
  '<Dependencies/><Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets>' +
  '</PackageManifest>\n');

const out = path.join(root, `${pkg.name}-${pkg.version}.vsix`);
fs.rmSync(out, { force: true });
execFileSync('zip', ['-r', '-q', out, '.'], { cwd: stage });
fs.rmSync(stage, { recursive: true, force: true });
console.log('Packaged', out, fs.statSync(out).size, 'bytes');
