/**
 * D3 v0.1.5 Hybrid .wd.md 검증 스크립트.
 *
 * - frontmatter: ajv (draft 2020-12) + wd_v1_md.schema.json
 * - body H2: wd_v1_md_body_sections.yaml 의 Purpose별 required_h2 정확 일치 검증
 * - list_h2: 비고에 따라 ≥min_items 불릿 검증
 *
 * 실행:
 *   NODE_PATH=/path/to/node_modules node validate_wd_md.cjs
 */
const fs = require("fs");
const path = require("path");
const Ajv2020 = require("ajv/dist/2020");
const addFormats = require("ajv-formats");
const matter = require("gray-matter");
const yaml = require("js-yaml");

const here = __dirname;
const schemaPath = path.join(here, "wd_v1_md.schema.json");
const bodyRulesPath = path.join(here, "wd_v1_md_body_sections.yaml");
const examplesDir = path.join(here, "wd_examples");

const schema = JSON.parse(fs.readFileSync(schemaPath, "utf8"));
const bodyRules = yaml.load(fs.readFileSync(bodyRulesPath, "utf8"));

const ajv = new Ajv2020({ allErrors: true, strict: false });
addFormats(ajv);
const validateFM = ajv.compile(schema);

/**
 * 본문에서 H2 헤더 목록과 그 아래 본문을 추출.
 * 반환: [{ name: "Scope", body: "..." }, ...]
 */
function parseH2Sections(md) {
  const lines = md.split("\n");
  const sections = [];
  let current = null;
  for (const line of lines) {
    const m = line.match(/^##\s+(.+?)\s*$/);
    if (m) {
      if (current) sections.push(current);
      current = { name: m[1].trim(), body: "" };
    } else if (current) {
      current.body += line + "\n";
    }
  }
  if (current) sections.push(current);
  return sections;
}

function isBulletList(body) {
  const lines = body.split("\n").map(l => l.trim()).filter(l => l.length > 0);
  if (lines.length === 0) return { ok: false, count: 0 };
  const bullets = lines.filter(l => /^[-*]\s+/.test(l));
  if (bullets.length === 0) return { ok: false, count: 0 };
  // require *all non-empty lines* to be bullets (loose: allow trailing prose). For minimality, just count bullets.
  return { ok: true, count: bullets.length };
}

function validateBody(md, purpose) {
  const errs = [];
  const rules = (bodyRules.purposes || {})[purpose];
  if (!rules) {
    errs.push({ msg: `purpose '${purpose}'에 대한 본문 규칙 없음 (custom purpose는 별도 처리)` });
    return errs;
  }

  // 1. H1 (title) check
  const lines = md.split("\n").map(l => l.replace(/\s+$/, ""));
  const firstMeaningful = lines.find(l => l.trim().length > 0);
  if (!firstMeaningful || !/^#\s+\S/.test(firstMeaningful)) {
    errs.push({ msg: "H1 (title)이 본문 첫 줄에 없음" });
  }

  // 2. blockquote (summary) check — H1 이후 첫 비-공백 블록이 '>' 시작이어야 함
  const h1Idx = lines.findIndex(l => /^#\s+\S/.test(l));
  if (h1Idx >= 0) {
    let i = h1Idx + 1;
    while (i < lines.length && lines[i].trim().length === 0) i++;
    if (i >= lines.length || !lines[i].startsWith(">")) {
      errs.push({ msg: "H1 직후 summary blockquote(>)이 없음" });
    } else if (lines[i].replace(/^>\s*/, "").trim().length === 0) {
      errs.push({ msg: "summary blockquote가 비어 있음" });
    }
  }

  // 3. H2 section presence + content
  const sections = parseH2Sections(md);
  const sectionByName = new Map(sections.map(s => [s.name, s]));
  for (const required of rules.required_h2) {
    if (!sectionByName.has(required)) {
      errs.push({ msg: `필수 H2 '${required}' 누락 (purpose=${purpose})` });
      continue;
    }
    const s = sectionByName.get(required);
    if (s.body.trim().length === 0) {
      errs.push({ msg: `H2 '${required}' 본문이 비어 있음` });
    }
  }

  // 4. list_h2 검증
  const listRules = rules.list_h2 || {};
  for (const [h2name, spec] of Object.entries(listRules)) {
    const s = sectionByName.get(h2name);
    if (!s) continue; // already reported above if required
    const minItems = (spec && spec.min_items != null) ? spec.min_items : 0;
    const r = isBulletList(s.body);
    if (minItems > 0 && (!r.ok || r.count < minItems)) {
      errs.push({ msg: `H2 '${h2name}'는 불릿 리스트 ${minItems}건 이상이어야 함 (현재 ${r.count}건${r.ok ? "" : ", 리스트 아님"})` });
    }
  }

  // 5. 예상 외 H2 헤더는 경고 (실패 아님) — 표준 외 헤더는 Extras로 표시되어야 함
  for (const s of sections) {
    if (!rules.required_h2.includes(s.name)) {
      errs.push({ msg: `WARN: 비표준 H2 '${s.name}' (Extras 절차 필요)`, warn: true });
    }
  }

  return errs;
}

const files = fs.readdirSync(examplesDir).filter(f => f.endsWith(".wd.md")).sort();

let passCount = 0, failCount = 0;
const results = [];

for (const file of files) {
  const expectedValid = !file.startsWith("NEG_");
  const raw = fs.readFileSync(path.join(examplesDir, file), "utf8");
  const parsed = matter(raw);
  const fmOk = validateFM(parsed.data);
  const purpose = parsed.data.purpose;
  const bodyErrs = purpose ? validateBody(parsed.content, purpose) : [{ msg: "purpose 없음 — body 검증 불가" }];
  const bodyHardErrs = bodyErrs.filter(e => !e.warn);
  const allOk = fmOk && bodyHardErrs.length === 0;
  const matchExpectation = allOk === expectedValid;
  if (matchExpectation) passCount++; else failCount++;
  results.push({
    file,
    expected: expectedValid ? "valid" : "invalid",
    got: allOk ? "valid" : "invalid",
    matches_expectation: matchExpectation,
    fm_errors: fmOk ? null : (validateFM.errors || []).slice(0, 3).map(e => ({ path: e.instancePath, msg: e.message })),
    body_errors: bodyHardErrs.slice(0, 3),
    warnings: bodyErrs.filter(e => e.warn)
  });
}

console.log("\n=== D3 v0.1.5 .wd.md 검증 결과 ===\n");
for (const r of results) {
  const mark = r.matches_expectation ? "✅" : "❌";
  console.log(`${mark} ${r.file}  [expected=${r.expected}, got=${r.got}]`);
  if (r.fm_errors) {
    for (const e of r.fm_errors) console.log(`     · frontmatter ${e.path || "(root)"}: ${e.msg}`);
  }
  if (r.body_errors && r.body_errors.length > 0) {
    for (const e of r.body_errors) console.log(`     · body: ${e.msg}`);
  }
  if (r.warnings && r.warnings.length > 0) {
    for (const e of r.warnings) console.log(`     · (warn) ${e.msg}`);
  }
}
console.log(`\n총 ${files.length}건 / 기대대로: ${passCount} / 어긋남: ${failCount}`);
process.exit(failCount === 0 ? 0 : 1);
