/**
 * D3 DoD 검증 스크립트.
 * 7개 positive 예제 → valid 기대.
 * 3개 negative 예제 → invalid 기대.
 * ajv (draft 2020-12) 사용.
 *
 * 실행:
 *   node validate_wd_examples.cjs
 */
const fs = require("fs");
const path = require("path");
const Ajv2020 = require("ajv/dist/2020");
const addFormats = require("ajv-formats");

const here = __dirname;
const schemaPath = path.join(here, "wd_v1.schema.json");
const examplesDir = path.join(here, "wd_examples");

const schema = JSON.parse(fs.readFileSync(schemaPath, "utf8"));

const ajv = new Ajv2020({ allErrors: true, strict: false });
addFormats(ajv);
const validate = ajv.compile(schema);

const files = fs.readdirSync(examplesDir).filter(f => f.endsWith(".json")).sort();

let passCount = 0, failCount = 0, totalOk = 0;
const results = [];

for (const file of files) {
  const expectedValid = !file.startsWith("NEG_");
  const data = JSON.parse(fs.readFileSync(path.join(examplesDir, file), "utf8"));
  const ok = validate(data);
  const matchExpectation = ok === expectedValid;
  totalOk += matchExpectation ? 1 : 0;
  if (matchExpectation) passCount++; else failCount++;
  results.push({
    file,
    expected: expectedValid ? "valid" : "invalid",
    got: ok ? "valid" : "invalid",
    matches_expectation: matchExpectation,
    errors: ok ? null : (validate.errors || []).slice(0, 3).map(e => ({ instancePath: e.instancePath, message: e.message }))
  });
}

console.log("\n=== D3 WD JSON Schema 검증 결과 ===\n");
for (const r of results) {
  const mark = r.matches_expectation ? "✅" : "❌";
  console.log(`${mark} ${r.file}  [expected=${r.expected}, got=${r.got}]`);
  if (!r.matches_expectation && r.errors) {
    for (const e of r.errors) {
      console.log(`     · ${e.instancePath || "(root)"}: ${e.message}`);
    }
  } else if (r.expected === "invalid" && r.errors) {
    console.log(`     (확인용 첫 에러: ${r.errors[0].instancePath || "(root)"}: ${r.errors[0].message})`);
  }
}
console.log(`\n총 ${files.length}건 / 기대대로 동작: ${passCount} / 기대와 다름: ${failCount}`);
process.exit(failCount === 0 ? 0 : 1);
