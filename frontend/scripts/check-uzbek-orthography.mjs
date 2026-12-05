// Regression guard for the reformed Uzbek Latin alphabet in UI-owned copy.
// Run: node scripts/check-uzbek-orthography.mjs
import { readFileSync, readdirSync } from "node:fs";
import ts from "typescript";
import { fileURLToPath } from "node:url";
import { resolve, dirname } from "node:path";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const paths = [
  "src/i18n.ts",
  "src/main.tsx",
  "src/classics.ts",
  "src/demo.ts",
  "src/story_interactions.ts",
  "src/ParentAccount.tsx",
  "src/AccountAction.tsx",
  "src/FamilyProfiles.tsx",
  "src/StoryChildPicker.tsx",
  "src/PricingPlans.tsx",
];
const oldLetters = /(?:[OoGg][\u2018\u2019\u02bb\u02bcʻʼ])(?=[A-Za-z])/u;
const oldDigraphs = /(?:sh|ch)/i;
const problems = [];
for (const path of paths) {
  const source = readFileSync(resolve(root, path), "utf8");
  const matches = [...source.matchAll(/\buz\s*:\s*"((?:\\.|[^"\\])*)"/g)];
  for (const match of matches) {
    if (oldLetters.test(match[1])) problems.push(`${path}: legacy o‘/g‘ in Uzbek UI copy: ${match[1]}`);
  }
}
// Use the TypeScript parser rather than guessing where nested localization
// objects and story arrays end. Only literal values under an Uzbek property
// are checked, never code identifiers, user inputs or other languages.
const protectedTerms = /\b(?:Chrome|Chromium|ChatGPT|GitHub|Share|Click|Touch ID|Web Speech|SpeechSynthesis|Speech|WebKit|Shop|Photoshop)\b/g;
const legacy = /[OoGg][‘’ʻʼ'\x60]|sh|ch/iu;
function inspectText(value, node, source, path) {
  if (/^(?:https?:\/\/|\/[a-z]|data:|blob:)/i.test(value)) return;
  const prose = value.replace(protectedTerms, "");
  if (legacy.test(prose)) {
    const line = source.getLineAndCharacterOfPosition(node.getStart(source)).line + 1;
    problems.push(path + ":" + line + ": legacy Uzbek letters: " + value.slice(0, 180));
  }
}
for (const file of readdirSync(resolve(root, "src")).filter(name => /\.(?:ts|tsx)$/.test(name))) {
  const path = "src/" + file;
  const source = ts.createSourceFile(path, readFileSync(resolve(root, path), "utf8"),
    ts.ScriptTarget.Latest, true, file.endsWith(".tsx") ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
  const visitLocalized = node => {
    if (ts.isPropertyAssignment(node)) { visitLocalized(node.initializer); return; }
    if (ts.isStringLiteralLike(node) || ts.isTemplateLiteralToken(node)) {
      inspectText(node.text, node, source, path);
      return;
    }
    ts.forEachChild(node, visitLocalized);
  };
  const visit = node => {
    if (ts.isPropertyAssignment(node) &&
        (ts.isIdentifier(node.name) || ts.isStringLiteral(node.name)) && node.name.text === "uz") {
      visitLocalized(node.initializer);
      return;
    }
    ts.forEachChild(node, visit);
  };
  visit(source);
}
for (const path of ["public/cartoons/red-hood/uz.vtt", "public/cartoons/three-pigs/uz.vtt"]) {
  const content = readFileSync(resolve(root, path), "utf8");
  if (legacy.test(content.replace(protectedTerms, ""))) problems.push(path + ": legacy Uzbek subtitle spelling");
}

const i18n = readFileSync(resolve(root, "src/i18n.ts"), "utf8");
const uzStart = i18n.indexOf(" uz:{");
const uzEnd = i18n.indexOf(" en:{", uzStart);
if (uzStart < 0 || uzEnd < 0) {
  problems.push("Could not locate Uzbek localization block");
} else {
  const uzBlock = i18n.slice(uzStart, uzEnd);
  const strings = uzBlock.match(/"[^"]*"/g) || [];
  for (const quoted of strings) {
    const value = quoted.slice(1, -1);
    if (oldLetters.test(value) || oldDigraphs.test(value)) {
      problems.push(`Legacy Uzbek spelling in localization: ${value}`);
    }
  }
}
if (!i18n.includes('label:"Özbekça"')) problems.push("Language label must use Özbekça");
if (!i18n.includes('saved==="en"?saved:"uz"')) {
  problems.push("New visitors must default to Uzbek without overriding saved preferences");
}
const main = readFileSync(resolve(root, "src/main.tsx"), "utf8");
if (main.includes('id="welcome-language-select"')) problems.push("Onboarding must not show the language selector");
const profileHeader = readFileSync(resolve(root, "src/ProfileHeader.tsx"), "utf8");
if (main.includes('className="language-control"')) problems.push("Header language selection must be hidden; use Profile Settings");
if (!main.includes('onLanguage={switchLang}') || !profileHeader.includes('className="profile-mockup-language"') || !profileHeader.includes('onLanguage(event.target.value as Lang)')) problems.push("Language selection must remain available under Profile Settings");
if (!main.includes('uz:"Boşlaş"')) problems.push("Welcome button must use reformed Uzbek");
if (problems.length) {
  console.error(problems.join("\n"));
  process.exitCode = 1;
} else {
  console.log("Uzbek orthography and onboarding regression checks passed.");
}
