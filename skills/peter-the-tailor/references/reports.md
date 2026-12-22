# Optional offline reports

Keep the normal review in chat. Only when the user asks for a file, choose their requested format and a new destination outside the candidate and skill folders. Keep the review's decisions and decisive evidence together. Do not save a summary, profile or history as a side effect.

Run [report.py](../scripts/report.py) with trusted Python 3.10+ in a trusted local directory. Pass the reviewed summary as UTF-8 JSON on **standard input** and close the stream. Use an argument list with user-approved absolute local paths. Never interpolate JSON into shell commands. The existing output directory must be private, stable and free of links or reparse points. Avoid network mounts and synced folders.

~~~text
python -I -S -B -X utf8 "<reviewer>/scripts/report.py" --format diagram --output "<new absolute path>.svg"
~~~

| Format | File | Contents |
| --- | --- | --- |
| html | .html | Self-contained detail, evidence scopes and review questions |
| svg | .svg | Single-page summary image |
| diagram | .svg | Data-flow image with labeled routes, dashed for inferred paths |
| pdf | .pdf | One A4 page with selectable text |
| png | .png | 1190 × 1684 summary image |

HTML and both SVG modes require only the standard library. For PDF or PNG only, omit `-S` in an already trusted environment with the optional `pymupdf` package and its bundled Korean font. This enables the environment's site packages and startup hooks. Never use the candidate's environment or install a dependency for this step. If unavailable, stop and offer an SVG image. Never silently switch formats. SVG and HTML rely on local font support.

Exit 0 confirms a new file. Exit 2 means incomplete. Check for a partial file after interrupted writes, choose a fresh destination and verify the rendered file before sharing. No overwrites. Reports contain evidence categories and a linkable snapshot tag, so share only as authorized.

## Reviewed summary

Synthetic example for a held copy with a possible reporting route and a useful feature

~~~json
{
  "language": "ko",
  "tree_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "eligibility": "Hold",
  "value": "Conditional",
  "repair": "Small fix",
  "evidence": [
    {"file": 2, "line": 17, "finding": "tracking", "status": "inferred", "from": "input", "to": "third_party"},
    {"file": 1, "line": 6, "finding": "capability", "status": "inspected"}
  ]
}
~~~

Prepare this object yourself after review. Never pipe candidate data, raw inventory, snippets, private names, URLs, credentials or tool logs into the renderer. Redact by selecting only fixed categories and numeric references. Unknown fields, repeated keys and free text are rejected. The renderer formats reviewer assertions. It cannot verify their accuracy, authenticate evidence or grant installation permission.

- Use `en` or `ko` and the exact 64-character lowercase `tree_sha256` from the trusted inventory. The report shows the first 12 hex digits of SHA-256 over the ASCII prefix `peter-report-v1/` and the ASCII digest. Keep the full digest and path mapping private for verification.
- Keep the three decisions independent. Eligibility allows `Eligible`, `Hold`, `Block`. Value allows `Recommend`, `Conditional`, `Skip`, `Unknown`. Repair allows `Keep`, `Small fix`, `Redesign`, `Missing evidence`.
- Include 1–6 decisive rows within 8192 bytes total. Use the inventory file ID (1–512) and a supporting 1-based line in that file. Never fabricate a location. Select a finding from `access`, `tracking`, `disclosure`, `ranking`, `referral`, `persistence`, `dependency`, `manipulation`, `broken`, `duplicate`, `cost`, `capability`, `expected`. If categories or capacity cannot represent material warnings faithfully, explain the limitation in chat.
- Use `inspected` for static facts without a route and `inferred` for potential flows traced in files. Mark mock evidence `simulated`. Reserve `observed` for evidence from an actual authorized run. Report generation never authorizes execution or network access.
- Routes require both `from` and `to`. Use `input`, `files`, `secrets`, `skill`, `tool`, `service`, `third_party`, `logs`, `output` or `unknown`. A diagram requires at least one route. For real or simulated observations, reference the matching operation in the reviewed files and explain scope and uncertainty in chat.
