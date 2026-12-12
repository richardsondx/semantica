# Benchmark100 slices

Counts and lists from the `slice` field in `provisions100.json`.
The rubric is in `docs/BENCHMARK_METHOD.md`.

## Counts

- deterministic: 80 of 139
- mixed: 24 of 139
- open_or_delegated: 35 of 139

## Deterministic ids

- cea-s3
- cc-s320.14
- cc-s334
- cc-s745
- cit-s5
- cit-s3
- irpa-s36
- clc-s169
- clc-s174
- clc-s230
- ei-s14
- fda-s3
- ita-s117
- ita-s150
- ita-s162
- cpp-s8
- cpp-s44
- oas-s19
- cea-s22
- cea-s143
- cc-s787
- ita-s118
- cpp-s9
- fda-s23
- fda-s31
- clc-s186
- clc-s185
- ei-s10
- ei-s40
- cit-s11
- cit-s22
- ita-s238
- ita-s230
- cc-s430
- ei-s23
- cpp-s21
- irpa-s25
- clc-s206
- clc-s242
- oas-s12
- ita-s6
- cpp-s12
- irpa-s63
- cc-s462.31
- ita-s81
- cpp-s10
- ei-s67
- clc-s239
- irpa-s72
- ita-s38
- ei-s36
- clc-s251
- irpa-s101
- oas-s11-7-c
- oas-s19-2
- oas-s19-6-f
- oas-s21-1
- oas-s21-2
- oas-s21-8
- oas-s12-1
- cit-s5-5-c
- oas-s11-2
- cpp-s44-1-d-i-a
- cit-s3-3-a-ii
- ei-s8-1
- ei-s8-7
- ei-s12-3-a
- ei-s12-6
- oas-s14-1
- fd-s3-2
- oas-s15-1
- oas-s15-2-4
- ei-s10-14
- irpa-s38-2
- cpp-s63-2
- ei-s14-1-1
- cit-s22-1-f
- cit-s22-2
- cpp-s66-1
- irpa-s47

## Mixed ids

- cc-s151
- cc-s380
- cc-s810
- cit-s5-1d
- clc-s171
- clc-s179
- ei-s30
- cc-s753
- ita-s63
- irpa-s16
- ita-s227
- cc-s122
- cc-s173
- cc-s348
- cc-s515
- cc-s215
- cc-s139
- oas-s11-3-1
- cit-s5-1-04-b
- irpa-s28-2-a
- cpp-s42-1-dependent-child
- cpp-s44-1-h
- cpp-s63-7
- ei-s30-5

## Open or delegated ids

- cc-s235
- cc-s718.2
- irpa-s28
- clc-s124
- ei-s7
- fda-s30
- ita-s2
- cc-s21
- cc-s265
- cc-s322
- cc-s734
- ei-s12
- ei-s18
- oas-s22
- oas-s33
- irpa-s34
- irpa-s38
- irpa-s44
- fda-s5
- clc-s182
- cc-s46
- cc-s229
- cc-s131
- cit-s28
- cc-s25
- ei-s54
- cc-s319
- ei-s46
- ei-s25
- clc-s190
- oas-s11-1
- ei-s7-1
- ei-s7-2
- fd-s30-1
- irpa-s44-2

## Fixture notes (Dec 12, 2026)

- cpp-s8: the harvested text in provisions100.json carries
  no pre-registered faithful_model, so the provision cannot
  count toward the deterministic climb whatever its
  grounding does. Its harvested text also runs past the
  point where the contribution formula's operative rate is
  stated ("as is prescribed" language), which is delegated
  content. It stays classified deterministic by its head
  obligation and is recorded here as a fixture limitation,
  not a grounding failure. Replacing the harvest with the
  full Justice Laws text requires a reachable source; the
  audit of Dec 12, 2026 found laws-lois.justice.gc.ca
  unreachable from this environment.
- cc-s787: no pre-registered faithful_model either. Its
  "two years less a day" is a calendar duration, and no
  model was pre-registered for it, so it is grounded-no-model
  by the climb standard.
