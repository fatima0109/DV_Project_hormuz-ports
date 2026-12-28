# Tableau Prep flow file (.tfl) format notes

Sources: `prep/template.tfl` and `prep/template_lod.tfl`, both saved by the installed **Tableau Prep Builder 2026.3** (`C:\Program Files\Tableau\Tableau Prep Builder 2026.3`). Each template was copied to a scratch folder and unzipped there; the template files themselves are never edited.

Items marked **[template]** are read directly from `template.tfl`, **[template_lod]** from `template_lod.tfl`. Items marked **[installed Prep]** are not in the template; their node type and property names were read from the installed Prep's own document library (`resources\app\loom-rest-api-1.0-SNAPSHOT.jar` → `maestro-document-library-20263…jar`, package `com.tableau.loom.doc.fileformat`) and its UI bundle (`BOOT-INF/classes/assets/app.js`). They are confirmed only when the flow opens in Prep.

## 1. Container

A `.tfl` is a ZIP (deflate) with these entries:

| Entry | Content | Needed |
|---|---|---|
| `flow` | JSON: the nodes, connections and graph | yes |
| `displaySettings` | JSON: node positions/colours on the canvas, field order in profiles | yes |
| `maestroMetadata` | JSON: features used, minimum Prep version | yes |
| `flowGraphImage.png`, `flowGraphThumbnail.svg` | picture of the flow for the start page | written by Prep on save; left out of generated files |

## 2. `flow` (top level) [template]

```
parameters: {parameters: {}}
initialNodes: [<id of each Input node>]
nodes: {<node id>: <node>, ...}
connections: {<connection id>: <connection>}
connectionIds: [<connection id>]
dataConnections: {}, dataConnectionIds: [], nodeProperties: {}, extensibility: {}, selection: []
majorVersion: 1, minorVersion: 3
documentId: <uuid>, obfuscatorId: <uuid>, performanceSettings: {}
```

Every node has: `nodeType`, `name` (the step name shown in Prep), `id` (uuid), `baseType`, `nextNodes`, `serialize: false`, `description` (text or null; shown as the step description).

Links: `nextNodes: [{namespace: "Default", nextNodeId: <id>, nextNamespace: "Default"}]`. One node can feed several (a branch). For a join input, `nextNamespace` is `"Left"` or `"Right"`.

### Connection (text file) [template]

```
connectionType: ".v1.SqlConnection", id, name: "<file name>", isPackaged: false,
connectionAttributes: {filename: "<absolute path>", class: "textscan", directory: "<absolute folder>"}
```

## 3. Node types

### 3.1 Input: `.v1.LoadCsv`, baseType `input` [template]

`template_lod.tfl` saves the same input as `.v2022_4_1.LoadCsv` (flow `minorVersion: 8`):
- The node's `connectionId` points to an entry in `dataConnections`: `{connectionType: ".QueryDataConnection", id, name: "<id>-cloned-<connection id>", isPackaged: false, baseConnectionId: <connection id>, modifiedConnectionAttributes: {}}`. That entry is also listed in `dataConnectionIds`.
- The connection itself has no `directory` attribute.
- `actions` holds `{nodeType: ".v1.RemoveColumns", name: null, id: "RemoveSourceRowNumberNodeTransform", columnNames: ["Source Row Number"], …}`. This is Prep's own hidden "Source Row Number" field.

Generated flows use the `.v1` form from `template.tfl` (flow `minorVersion: 3`). The first `flow_dim_date.tfl` got past reading the document and failed only at the expression stage (§3.2a), so Prep accepted the `.v1` form.

- `connectionId` → the connection above; `connectionAttributes: {}`.
- `fields`: one entry per CSV column: `{name, type, collation, caption: null, ordinal: null, isGenerated: false, prettifiedName: null}`. Types seen: `string` (collation `"LEN_RUS"`), `real`, `boolean` (collation null). `integer` and `date` are Prep's other names for those types.
- `actions: []`, `filters: []`, `originalDataTypes: {}`, `restrictedFields: {}`, `userRenamedFields: {}`, `selectedFields: null`, `samplingType: null`, `randomSampling: null`, `groupByFields: null`, `updateTimestamp: null`.
- Text settings: `separator: ","`, `locale: "en_US"`, `charSet: "UTF-8"`, `containsHeaders: true`, `textQualifier: "A"`.
- **Data Sample** [installed Prep, UI bundle]: `debugModeRowLimit` holds the choice. `1048576` = **Use all data** ("AllData"), `393216` or null = default sample ("AutomaticSample"), any other number = fixed number of rows. The template already has `1048576`.
- `samplingType` (only for a fixed number of rows) [installed Prep]: `RandomSampling`, `TopNSampling`, `StratifiedSampling`.
- `actions` [installed Prep]: changes made inside the Input step are stored here as transform nodes (the Input node class has `actions`/`addAction`). Unchecking fields is written as one `.v1.RemoveColumns` action.

### 3.2 Clean step: `.v1.Container`, baseType `container` [template]

A Clean step is a container holding a chain of transform nodes:

```
loomContainer: {
  parameters: {parameters: {}},
  initialNodes: [<first inner id>],
  nodes: {<inner id>: <transform node>, ...},     # chained by nextNodes; last has []
  connections: {}, dataConnections: {}, connectionIds: [], dataConnectionIds: [],
  nodeProperties: {}, extensibility: null
}
namespacesToInput:  {Default: {nodeId: <first inner id>, namespace: "Default"}}
namespacesToOutput: {Default: {nodeId: <last inner id>,  namespace: "Default"}}
providedParameters: null
```

Inner transform nodes (baseType `transform`, `nextNodes`, `serialize: false`, `description: null`):

| Operation | nodeType | Own properties | Source |
|---|---|---|---|
| Calculated field | `.v1.AddColumn` | `columnName`, `expression` (Tableau syntax, `[field]`; inner quotes escaped in JSON) | [template] |
| Filter > Calculation | `.v1.FilterOperation` | `filterExpression` (rows where it is true are kept) | [template] |
| Change data type | `.v1.ChangeColumnType` | `fields: {<field>: {type: "<type>", calc: null}}` (map; `type` required, `calc` nullable) | [installed Prep] |
| Remove fields | `.v1.RemoveColumns` | `columnNames: [<field>, ...]` | [installed Prep] |
| Keep only fields | `.v2019_2_2.KeepOnlyColumns` | not used; class exists | [installed Prep] |

#### Clean step, second saved form: `.v2018_2_3.SuperTransform` [template_lod]

`template_lod.tfl` (a Clean step with calculated fields only) stores the step as a super node rather than a container:

```
nodeType: ".v2018_2_3.SuperTransform", baseType: "superNode", name: "Clean 1",
beforeActionAnnotations: [{namespace: "Default", annotationNode: <AddColumn node>}, ...],   # in order
afterActionAnnotations: [], actionNode: null
```

Both forms were saved by the same Prep 2026.3. Generated flows use the container form (§3.2), the form `template.tfl` uses for a Clean step with a calculated field and a filter.

### 3.2a Expression encoding (calculated fields, filters) [template_lod + installed Prep]

**Rule.** If the formula as typed in Prep **starts with `{` and ends with `}`**, the file stores it inside **one extra pair of braces**. Any other formula is stored exactly as typed. Only the outermost pair is added; braces inside are not touched.

Prep's own code (UI bundle `assets/app.js`):
- `escapeOldParameterSyntax(e)`: if `e` starts with `{` and ends with `}`, return `"{" + e + "}"`.
- `unescapeOldParameterSyntax(e)` (used on load by `getAddedColumnExpression`):
  - If `e` starts with `{` and ends with `}` but is **not** wrapped as `{{…}}`, Prep reads it as an old-style parameter name and throws "… is a parameter name and must be resolved…". That is the crash on opening the first `flow_dim_date.tfl`.
  - If `e` is wrapped as `{{…}}`, Prep removes the first and last character.

Examples saved by Prep in `template_lod.tfl` (typed formula → stored `expression`):

| Typed in Prep | Stored in the file |
|---|---|
| `{FIXED : MIN([port_id])}` | `{{FIXED : MIN([port_id])}}` |
| `{FIXED [zone] : COUNT([port_id])}` | `{{FIXED [zone] : COUNT([port_id])}}` |
| `{ORDERBY [port_id] ASC : ROW_NUMBER()}` | `{{ORDERBY [port_id] ASC : ROW_NUMBER()}}` |
| `{PARTITION [zone] : {ORDERBY [port_id] ASC : RUNNING_SUM([dist_hormuz_km])}}` | `{{PARTITION [zone] : {ORDERBY [port_id] ASC : RUNNING_SUM([dist_hormuz_km])}}}` (inner `{ORDERBY … }` unchanged) |
| `{ORDERBY [port_id] ASC : LOOKUP([dist_hormuz_km], -1)}` | `{{ORDERBY [port_id] ASC : LOOKUP([dist_hormuz_km], -1)}}` |
| `[port_id] + "_x"` (template.tfl) | `[port_id] + \"_x\"` (unchanged; `\"` is only JSON string escaping) |

Other points from the template:
- An ORDERBY has an explicit direction (`ASC`). Partition and order fields are written `[field]`.
- `LOOKUP` takes a negative integer literal (`-1`).
- No formula failed in Prep 2026.3 (no field was deleted).

**Filters.** The same function is the one Prep uses for expressions in general. Neither template has a filter formula that starts with `{`, so generated flows apply the same rule to `filterExpression`. The rule changes nothing for a filter that does not start with `{`.

**Checker.** `scripts/P00_scan_tfl_expressions.py <flow.tfl>` does three things:
- lists every expression in a flow;
- checks the stored brace form against this rule (exit code 1 if any is wrong);
- marks each function, keyword, operator and literal kind that appears in neither template.

### 3.3 Join: `.v2018_2_3.SuperJoin`, baseType `superNode` [template]

```
beforeActionAnnotations: [], afterActionAnnotations: [],
actionNode: {nodeType: ".v1.SimpleJoin", name, id, baseType: "transform", nextNodes: [], serialize: false, description: null,
             conditions: [{leftExpression: "[port_id]", rightExpression: "[port_id]", comparator: "=="}],
             joinType: "inner"}
```

The two inputs link to the join with `nextNamespace: "Left"` / `"Right"`.

[installed Prep] `joinType` codes: `inner`, `left`, `right`, `leftOnly`, `rightOnly`, `full`, `notInner`. Clause `comparator` codes: `==`, `!=`, `>=`, `>`, `<=`, `<` (and `st_intersects` for spatial fields). So a join clause can use `<=` and `>=`.

[installed Prep] Aggregate `function` codes include `GroupBy`, `COUNT`, `COUNTD`, `SUM`, `AVG`, `MIN`, `MAX`, `MEDIAN`.

### 3.4 Aggregate: `.v2018_2_3.SuperAggregate`, baseType `superNode` [template]

```
beforeActionAnnotations: [], afterActionAnnotations: [],
actionNode: {nodeType: ".v1.Aggregate", name, id, baseType: "transform", nextNodes: [], serialize: false, description: null,
             groupByFields:   [{columnName: "zone",    function: "GroupBy", newColumnName: null, specialFieldType: null}],
             aggregateFields: [{columnName: "port_id", function: "COUNT",   newColumnName: null, specialFieldType: null}]}
```

Fields not listed in either list are dropped. `aggregateFields: []` gives the distinct values of the group-by fields.

### 3.5 Output

| Output | nodeType (baseType `output`) | Properties | Source |
|---|---|---|---|
| CSV | `.v1.WriteToCsv` | `csvOutputFile: "<absolute path>"`, `separator: null` (comma) | [template] |
| Hyper | `.v1.WriteToHyper` | `hyperOutputFile: "<absolute path>"`; optional `tdsOutput` (not used) | [installed Prep] |

## 4. `displaySettings` [template]

```
majorVersion: 1, minorVersion: 0,
fieldOrder: {fieldOrdinals: {"<nodeId>-<field>": <int>, ...}, minOrdinal, maxOrdinal},
flowDisplaySettings: {
  flowGroupNodeDisplay: {},
  flowSelection: {type: "nothing", selectedNodePath: null, selectedType: null},
  flowNodeDisplaySettings: {<top-level node id>: {color: {hexCss: "#3D7FA6", rgba: ["61","127","166","1"]},
                                                  position: {x, y}, size: {width: 1, height: 1}}}
},
hiddenColumns: []
```

Positions are grid cells (x = column, y = row). `fieldOrdinals` only orders fields in the profile pane; generated files leave it empty and Prep fills it on save.

## 5. `maestroMetadata` [template]

```
majorVersion: 1, minorVersion: 0, flowEntryName: "flow", displaySettingsEntryName: "displaySettings",
isPackagedMaestroDocument: false,
documentFeaturesUsedInDocument: [<feature>, ...]
```

Features in the template: `document.v2018_3_1.Flow` (always), `node.v2018_2_3.SuperJoin` (flow has a join), `node.v2018_2_3.SuperAggregate` (flow has an aggregate). Each holds `firstSoftwareVersionSupportedIn`, `minimumCompatibleSoftwareVersion` and localised messages; generated files copy the entries they need from the template.

## 7. Method: steps inserted into a skeleton saved by Prep (current method)

**Why.** Input and Output nodes written by hand failed in Prep 2026.3 (version 2 of `flow_dim_date.tfl`):
- Every step showed 0 fields.
- The Hyper output reported `WriteToHyper.getTdsOutput() is null`.

Prep writes things into these nodes that the templates did not show:
- A Hyper output always carries `tdsOutput` (a `.tds` path next to the `.hyper`).
- Input field types are as Prep itself detects them; for example `date` is already `date` in `ports_daily_raw.csv`.

**Skeleton.** For each branch, a person makes a flow in Prep that contains only:
- the branch's real Input node(s), connected and loaded, Data Sample = Use all data (`debugModeRowLimit 1048576`), with any Input-step settings the build sheet asks for (field types, text settings);
- its Output nodes (one CSV and one Hyper per output table), with the build sheet's paths.

It is saved as `prep/skeleton_<branch>.tfl`. Skeletons are read-only.

**What the generator does** (`scripts/P_tfl_lib.py`, class `Skeleton`):
1. Reads the skeleton ZIP (all entries, in Prep's order).
2. Finds each Input by its connection's file name and each Output by its output file name. It stops if one is missing or found twice.
3. Builds the build-sheet steps as new nodes:
   - Clean steps in the container form of §3.2;
   - Aggregate in the form of §3.4;
   - formulas encoded as in §3.2a;
   - fixed `uuid5` ids, so re-runs give the same file.
4. Rewires the graph: the Input's `nextNodes` points to the first step; steps chain in order; the last step's `nextNodes` lists the Output nodes.
5. Adds a canvas position for each new step in `displaySettings`, and moves the Outputs to the right. Field ordinals stay as Prep wrote them.
6. Adds any `maestroMetadata` feature entry the new steps need (copied from `template.tfl`), for example `node.v2018_2_3.SuperAggregate`.
7. Checks that every skeleton node is unchanged except the Inputs' `nextNodes`:
   - same id, name, fields, settings, output paths and `tdsOutput`;
   - same `connections`, `dataConnections`, `initialNodes`, `documentId` and flow `minorVersion`.
8. Writes `prep/flow_<branch>.tfl` with the same ZIP entries in the same order. `flowGraphImage.png` and `flowGraphThumbnail.svg` are copied unchanged; Prep redraws them on save.

**Consequences.**
- Input and Output node names are Prep's (`ports_daily_raw`, `Output`, `Output 2`) unless the person renames them in the skeleton. Build-sheet names are best typed there.
- Anything the build sheet asks for *inside the Input step* must be set in the skeleton: field types (e.g. `update_no` as String, because reading it as a number loses the leading zero), unchecked fields, text qualifier, character set. The generator never changes the Input node.

**Checker.** Run `scripts/P00_scan_tfl_expressions.py prep/flow_<branch>.tfl` after every generation.

## 6. Generated flows

| Flow | Script | Build sheet |
|---|---|---|
| `prep/flow_dim_date.tfl` | `scripts/P01_write_flow_dim_date.py` (skeleton `prep/skeleton_dim_date.tfl`) | `prep/build_sheet_dim_date.md` |
| `prep/flow_dim_port.tfl` | `scripts/P02_write_flow_dim_port.py` (skeleton `prep/skeleton_dim_port.tfl`) | `prep/build_sheet_dim_port.md` |

Notes for `flow_dim_port.tfl`:
- Graph:
  - Input `dim_port` → `R-E2 types`, which feeds `Output` (CSV), `Output 2` (Hyper) and three check branches.
  - `R-E1 check Gwadar note` is a filter plus `gwadar_ok`.
  - `R-E2 check completeness (key)` → aggregate `R-E2 check completeness` (COUNT of 10 fields).
  - `R-E2 check flags (calc)` → aggregate `R-E2 check flags` (SUM of 3).
- Step 4 and step 5 of the build sheet are each a Clean step followed by an Aggregate. The Clean step takes the step name plus ` (key)` / ` (calc)`.
- The skeleton's Input already reads `lat`, `lon`, `dist_hormuz_km` as `real` and the three flags as `boolean`. Step 2 confirms the decimal types with one type change per field. The Boolean fallback (`[field] = "True"`) is not needed; the generator stops if a flag is not Boolean in the skeleton.
- A branch from one step to several is a `nextNodes` list with several entries, as the template's Input feeding both a Clean step and a join (§2). Library: `Skeleton.add` + `Skeleton.wire`.
- Syntax in neither template: `IIF`. `=` already ran in `flow_dim_date`.
- Confirmed in Prep: opens and runs with the expected counts.

| `prep/flow_events.tfl` | `scripts/P03_write_flow_events.py` (skeleton `prep/skeleton_events.tfl`) | `prep/build_sheet_events.md` |

Notes for `flow_events.tfl`:
- Three skeleton inputs, two output pairs:
  - `crisis_phase` → P2 → P3 → P4 → `Output` / `Output 2`;
  - `events_final` → V2 → `Output 3` / `Output 4`;
  - `dim_date` feeds only the K check branch.
- Joins (K3, W2) use the `SuperJoin`/`SimpleJoin` form of §3.3: inner, `[one] == [one]`. The left input links with `nextNamespace "Left"` and the right with `"Right"`. K1 (phases with key) feeds both joins: Left of K3, Right of W2.
- P3 and P4 replace a field the build-sheet way: `AddColumn` new field, `RemoveColumns` old field, then `.v1.RenameColumn {columnName, rename}`. RenameColumn is first used here; it was read from the installed Prep (class `v1/RenameColumn`).
- Aggregate output names: K5 sets `newColumnName: "n_phases"`; the other aggregates keep Prep's default name.
- Skeleton notes, not changed by the generator:
  - `crisis_phase` and `events_final` are on the default sample (`debugModeRowLimit 393216`), not Use all data. They have 5 and 17 rows, so the result is the same.
  - `events_final` has `textQualifier "A"`, as in `template.tfl` and the dim_date skeleton; the dim_port skeleton has `"`. To confirm on screen: 17 fields, 17 rows.
  - Prep already reads `start_date`, `end_date` and `event_date` as Date, so P2 and V2 confirm the type.
- Syntax in neither template nor a confirmed flow: `ISNULL`, `#yyyy-mm-dd#` date literals, `<`, `>`.
- Checker: `P00_scan_tfl_expressions.py` treats syntax and constructs from the confirmed flows (`flow_dim_date`, `flow_dim_port`, `flow_events`) as known, and detects `#…#` date literals.

**Confirmed in a run (7 Dec 2026).** `flow_events.tfl` was opened and run in Prep; every expected count matched, the outputs were written and Lane E verified them. Now confirmed:
- the two joins (cross join and events x phases): `SuperJoin`/`SimpleJoin`, inner, `==`, `Left`/`Right` links;
- renames (`.v1.RenameColumn`);
- `ISNULL`, the `<` and `>` operators, `#date#` literals.
- `events_final` with `textQualifier "A"` showed **17 fields** on screen.

**Column order after a rename.** In `crisis_phase_typed.csv` the renamed fields `days` and `start_date` came out as the first columns. A field with no `fieldOrdinals` entry is placed first.

Version 3 of `flow_dim_date.tfl` (skeleton method, §7):
- Input `ports_daily_raw` → `R-A1 date` → `dim_date distinct days` → `R-A10 window guard` → `dim_date check no gaps` → `dim_date attributes` → `Output fields` → `Output` (CSV) + `Output 2` (Hyper).
- The skeleton's Input already types `date` as `date`, so step 2's type change to Date confirms the type and does not convert it. `ChangeColumnType` is the one inserted node type that appears in neither template (§3.2).
- The Input step keeps all 30 fields, as the skeleton has them. Build-sheet step 1 unchecks all but `date`. Step 3 (group by `date` only) drops the other 29 fields, so the output is the same either way.

Version 3 opened and ran in Prep with no alerts and the expected counts. Version 4 fixes two things:
- `month_start` = `DATE(DATETRUNC('month', [date]))`. `DATETRUNC` alone gave a date-time (`8/1/2022 12:00:00 AM`); the reference has a plain date.
- Field order. Version 3 wrote `date` last. Version 4 adds `fieldOrdinals` for the calculated fields right after the input field `date` (ordinal 100): 108 … 156 for the 7 output fields, then the 4 check fields. The key is `<AddColumn node id>-<field>`, as in `template.tfl`. To confirm on screen.

**CSV date format.** Prep's CSV writer writes dates as `M/D/YYYY` (e.g. `8/10/2022`). The reference has `YYYY-MM-DD`, so a CSV comparison has to parse dates.

Notes for versions 1-2 (Input/Output written by hand; superseded):
- Step 1: `date` is declared as `string` so step 2 (`R-A1 date`) performs the change to Date, as the build sheet describes. The other 29 fields are declared with the types found in the file and removed by one `RemoveColumns` action in the Input step (the unchecked fields).
- Step 8 has two output nodes: `Output dim_date` (CSV) and `Output dim_date hyper` (Hyper), both fed by step 7.
- Step descriptions carry the rule ID and the expected counts from the build sheet.
- Version 1 crashed Prep on open: `{FIXED : …}` was stored without the extra braces (§3.2a). Version 2 stores the three FIXED fields as `{{FIXED : MIN([date])}}`, `{{FIXED : MAX([date])}}` and `{{FIXED : COUNT([date])}}`.
- Syntax in this flow that is in neither template. It is not affected by the brace rule; a formula Prep rejects deletes that field and does not crash the flow. Confirm on open:
  - functions `MAKEDATE`, `MAX`, `DATEDIFF`, `YEAR`, `MONTH`, `DAY`, `STR`, `RIGHT`, `DATETRUNC`, `DATENAME`;
  - keywords `AND`, `OR`;
  - operators `=`, `<=`, `>=`;
  - single-quoted date-part literals (`'day'`, `'month'`, `'weekday'`).

## 8. `flow_chokepoints.tfl` and `flow_brent.tfl` (not yet run)

| Flow | Script | Build sheet |
|---|---|---|
| `prep/flow_chokepoints.tfl` | `scripts/P04_write_flow_chokepoints.py` | `prep/build_sheet_chokepoints.md` |
| `prep/flow_brent.tfl` | `scripts/P05_write_flow_brent.py` | `prep/build_sheet_brent.md` |

`flow_chokepoints.tfl`
- 14 steps: main line 2, 3, 4, 8 to 15; check branches 5, 6, 7 off step 4.
- Column order: the renamed fields take the `fieldOrdinals` of `portid` / `portname`, keyed `<RenameColumn node id>-<new name>`; `low_confidence`, `outlier_flag` follow `capacity`. The rename key form is to confirm on screen.
- To confirm: `IF/THEN/ELSE/END`, `MEDIAN` inside FIXED, `ABS`, `IFNULL`, `FALSE`, `*`, `/`, decimal literal.

`flow_brent.tfl`
- Daily output by **Method 1**: the installed Prep accepts `<=` and `>=` join clauses. The clauses are stored with the `dim_date` (left) field first: `[date] >= [brent_date]`, `[date_lb] <= [brent_date]`, the same condition as the sheet's `brent_date <= date`, `brent_date >= date_lb`. Method 2 is not built.
- Step B7's removal of the extra `brent_date` is the first operation of step B8.
- B10 is a Clean step `R-B3 check (calc)` followed by the Aggregate `R-B3 check`.
- Column order: `brent_usd`, `brent_imputed` are placed after `date`; the position of aggregated fields (`last_trading_date`, the monthly fields) is left to Prep.
- To confirm: left join, `<=`/`>=` join clauses, aggregate `MAX` on a date and `AVG`, `FLOAT`, `NOT`, `DATEADD`, decimal literal.
- **Run 1 (7 Dec 2026): refused.** Alert on `R-B3 bounded join`: the fields in a join clause must have the same data type; left `datetime`, right `date`. Cause: `date_lb = DATEADD('day', -7, [date])` is a date-time, `brent_date = DATE([observation_date])` is a Date. Fixed: `date_lb = DATE(DATEADD('day', -7, [date]))`. This differs from the build sheet's B4 formula (sheet not edited). No other date-time field in the flow: `brent_date`, `month_start` (MAKEDATE; X2 DATE) are Date, `last_trading_date` is MAX of a Date.

## 9. Union and left join (`template_union.tfl`)

Saved by Prep (flow `minorVersion: 3`): two inputs unioned, then one left join.

### Union: `.v2018_2_3.SuperUnion`, baseType `superNode` [template_union]

```
beforeActionAnnotations: [], afterActionAnnotations: [],
actionNode: {nodeType: ".v1.SimpleUnion", name, id, baseType: "transform", nextNodes: [], serialize: false, description: null,
             namespaceFieldMappings: [{namespaceName: "Union-Namespace-<uuid>", fieldMappings: {}},
                                      {namespaceName: "Union-Namespace-<uuid>", fieldMappings: {}}]}
```

- One `namespaceFieldMappings` entry per input. Each input links to the union with `nextNamespace` = its `Union-Namespace-<uuid>`. The union links onward with `Default` (or `Left`/`Right` into a join).
- `fieldMappings: {}`: fields are matched by name. A field present in one input only is kept, null for the other.
- The union adds a field **`Table Names`** (`fieldOrdinals` key `<SimpleUnion id>-Table Names`).
- Union output fields have ordinal keys `<input id>-<field>-<SimpleUnion id>-<field>`.
- Feature entry: `node.v2018_2_3.SuperUnion`.

### Left join [template_union]

The same `SuperJoin`/`SimpleJoin` form as §3.3 with `joinType: "left"`, clause `[port_or_country] == [port_or_country]`. The union links with `Left`, the lookup input with `Right`.

## 10. `flow_official.tfl` (not yet run)

Script `scripts/P06_write_flow_official.py`, skeleton `prep/skeleton_official.tfl`, build sheet `prep/build_sheet_official.md`.

- 27 steps: union, 6 joins, 20 Clean steps. 8 Inputs, 4 Outputs.
- Remove Fields and type changes that the sheet places on a join step are a Clean step directly after the join, named `<step name> (fields)` (S06, S07, S08, S11, S12, V01). K01, K02 and S09 start from the S08 `(fields)` step.
- `Table Names` is removed as the first operation of S04.
- V02's null-value filter is written as the calculation filter `NOT ISNULL([period_start])`.
- Output column order is left to Prep (the sheet compares by name).
- To confirm on screen: the duplicate join keys are named `<field>-1` (`port_or_country-1`, `unit-1`, `period_label_as_written-1`, `row_key-1`, `metric-1`).
- To confirm: `IF/THEN/ELSEIF/ELSE/END`, `FLOAT` (including empty text), `REPLACE` with the en dash, `STARTSWITH`, `CONTAINS`, `IFNULL`, `*`, `!=`, `NOT`.
- The checker takes `template_union.tfl` as a reference, so union and left join are not listed as unconfirmed constructs.

## 11. Date-time and Date are different types

- `DATEADD` and `DATETRUNC` return a **date-time** even when their input is a Date (`flow_dim_date` `month_start`; `flow_brent` `date_lb`).
- Prep refuses a join clause whose two fields differ in type ("The fields in the join clause must have the same data type").
- Rule for generated flows: a calculated date that is joined, compared or output as a date is wrapped in `DATE(...)`, e.g. `DATE(DATEADD('day', -7, [date]))`, `DATE(DATETRUNC('month', [date]))`.
- Date results already: `DATE(...)`, `MAKEDATE(...)`, `#yyyy-mm-dd#` literals, `MIN`/`MAX` of a Date, a field typed Date. `DATEDIFF` returns a whole number.
- Checker (`P00_scan_tfl_expressions.py`): flags, and exits 1 on, any calculated field made with `DATEADD`, `DATETRUNC`, `DATEPARSE`, `DATETIME`, `MAKEDATETIME` or `NOW` without `DATE(...)` around it that is used in a join clause or a comparison, and any such call compared directly. Tested: it reports the old `flow_brent` B5; the current `flow_brent`, `flow_official`, `flow_chokepoints`, `flow_dim_date` and `flow_events` give none.
- `flow_official`: `DATE("2026-11-27")` (S09 `freeze_status`, compared with `period_start` and `period_end`) and `DATE("2024-01-01")` (S09 `pre_2024`, compared with `period_end`) are Date, and `period_start`/`period_end` are Date in the skeleton and in S08 `(fields)`. Comparisons, not join clauses. To confirm on screen.

## 12. `flow_ports.tfl` and `flow_incidents.tfl` (not yet run)

| Flow | Script | Build sheet |
|---|---|---|
| `prep/flow_ports.tfl` | `scripts/P07_write_flow_ports.py` (skeleton `prep/skeleton_ports.tfl`) | `prep/build_sheet_ports.md` |
| `prep/flow_incidents.tfl` | `scripts/P08_write_flow_incidents.py` (skeleton `prep/skeleton_incidents.tfl`) | `prep/build_sheet_incidents.md` |

`flow_ports.tfl`
- 2 Inputs, 2 Outputs, 36 steps. Main line 4, 5, 6, 10 (left join, `[portid] == [port_id]`), 11, 12 … 35. dim_port → 3 → join Right. Check branches: 6 → 7, 8, 9; 19b → 20 → 21; 25 → 26 (filter) → 26 (aggregate); 31 → 32.
- Every "new Clean step" of the sheet is its own Clean step; steps 18 and 19 are two Clean steps each (`… (rank)`, `… (length)`).
- The skeleton reads `import`/`export` fields as whole numbers; step 5 changes them to decimal. `context_only` is Boolean in the skeleton, so the step 3 fallback is not built.
- Column order: the writer moves the dim_port **Input** profile ordinals of `port_name_std` (after `port_id`) and `zone`, `dist_hormuz_km`, `context_only` (after `export`), and adds the five flags after them. The Input node is not changed. Whether a field coming through a join keeps its Input key is not confirmed (template.tfl shows join keys of the form `<input id>-<field>-<id>`). To confirm on screen.
- To confirm: analytic functions (`ROW_NUMBER`, `RUNNING_SUM`, `LOOKUP` with -31 / -91) inside PARTITION/ORDERBY, `MEDIAN` and `AVG` inside FIXED (and MEDIAN of an even count, Q-A-16), `ZN`, `NULL`, `ELSEIF`, aggregate with no aggregated field (step 32).

`flow_incidents.tfl`
- 11 Inputs, 6 Outputs, 66 steps (13 joins, 5 aggregates, 48 Clean steps).
- Join convention as P06: Join step carries the sheet name; then `<name> (fields)` (only the duplicate key `<key>-1` removed) or `<name> (clean)` (the sheet's Clean part). Keys made before a join are a `<name> (key)` step.
- A lookup table's "keep / rename in the Input step" is a Clean step `<table> fields` between that Input and its Join (Input nodes are never changed). `portwatch_type_map` keeps both fields and links straight to its join.
- The writer tracks the field list through every step (`Fields` class): a removal or rename of a field that does not exist stops it, and the 32 output names must equal the columns of `incidents_typed.csv`.
- Join field names assumed: a right-side field whose name is already on the left gets `-1` (sheet S10). Two-clause joins (S08, S09) are the first in a generated flow.
- Aggregates with no group-by field (S03b, S34b: COUNT of `row_id`) are first used here.
- To confirm on screen: the regular-expression functions and patterns (`\s`, `\D`, `\b`, `(?:…)`), `REGEXP_EXTRACT` returning NULL on no match, `CHAR(10)`, `DIV`, `FIND`, `MID`, `INT` of a blank string, FIXED on a String field, aggregate `MAX` (S07) and `SUM` (R2), aggregate with no group-by.
- Open points: `reports/pending_decisions_P.md` (Q-P-1 … Q-P-5).

## 13. Flows without a skeleton: `flow_disruptions.tfl`, `flow_ports_static.tfl` (Lane F1, not yet run)

| Flow | Script | Build sheet |
|---|---|---|
| `prep/flow_disruptions.tfl` | `scripts/F11_write_flows_F1.py` | `prep/build_sheet_disruptions.md` |
| `prep/flow_ports_static.tfl` | `scripts/F11_write_flows_F1.py` | `prep/build_sheet_ports_static.md` |

**Why no skeleton.** No Prep-saved skeleton exists for `disruptions_raw.csv`, `disruption_ports_raw.csv`, `ports_db.csv` (static) or `dim_port_typed.csv`, and agents do not operate Prep. So the Input/Output nodes are **copied from a Prep-saved node** instead of written from the notes (versions 1–2 of `flow_dim_date`, §7, failed with hand-written nodes).

**How the Input/Output nodes are made** (`F11` class `Base`, a subclass of `P_tfl_lib.Skeleton`):
1. Open `prep/skeleton_chokepoints.tfl` (read-only) and take its three nodes and its connection as templates:
   - Input `.v1.LoadCsv`: every key kept (`debugModeRowLimit 1048576`, `separator ","`, `textQualifier "A"`, `charSet "UTF-8"`, `locale "en_US"`, `containsHeaders true`, empty `actions`/`filters`/`originalDataTypes`). Changed: `id` (uuid5), `name`, `connectionId`, `nextNodes`, `fields`.
   - `fields`: one entry per CSV column, copied from the template's field entry with `name`, `type` set; `collation "LEN_RUS"` for `string`, null otherwise (as Prep writes them). Types are the ones Prep is expected to detect (integers `integer`, decimals `real`, text `string`; `dim_port_typed.csv` as in `skeleton_dim_port.tfl`, flags `boolean`). **To confirm on open.**
   - Connection `.v1.SqlConnection` (`class "textscan"`, no `directory`, as in the skeleton): new id, `name` = file name, `filename` = this laptop's absolute path (`D:\DV_Project_hormuz-ports-main\…`).
   - Outputs: the `.v1.WriteToCsv` (`separator null`) and `.v1.WriteToHyper` nodes copied with new id, name and paths; the Hyper node gets `tdsOutput` = same path with `.tds` (Prep always writes one, §7).
2. Clear the skeleton's nodes/connections; set `initialNodes`, `connectionIds`, a new `documentId`/`obfuscatorId` (uuid5). Flow `minorVersion` 2 and `maestroMetadata` of the skeleton are kept; features `SuperJoin`, `SuperAggregate` (from `template.tfl`) and `SuperUnpivot` are added.
3. `displaySettings.fieldOrder`: `<input id>-Source Row Number` = 0 and `<input id>-<field>` = 100, 200, … (the skeleton's pattern). The event output's derived fields get ordinals after `Shape__Length`; the ports output's after `ObjectId` (`Skeleton.order_fields`).
4. The copied Input/Output nodes are then frozen as the "skeleton" nodes, so `check_untouched()` guards them like a real skeleton. `flowGraphImage.png` / `flowGraphThumbnail.svg` are the chokepoints skeleton's pictures (Prep redraws them on save).

**Split and Pivot, copied from Prep's own saved flow.** The installed Prep ships `help\Samples\en_US\Superstore.tflx` (read-only), saved by Prep:
- **Split** ("Split Values > Custom Split") is stored as ordinary `.v1.AddColumn` nodes: `columnName "Notes - Split 1"`, `expression "TRIM( SPLIT( [Notes], \"-\", 1 ) )"`. F11 writes `ports_list - Split k` = `TRIM( SPLIT( [ports_list], ";", k ) )`, k = 1 … 37.
- **Pivot** (Columns to Rows): `.v2018_2_3.SuperUnpivot` (baseType `superNode`, `beforeActionAnnotations`, `afterActionAnnotations`) with actionNode `.v1.Unpivot`: `usesSmartDefaults false`, `unpivotGroups: [{expressions: [{bindings: [{bindingType "literal", newColumnName <names field>, groupName <label>}, {bindingType "column", newColumnName <values field>, columnName <pivoted field>}]}, …]}]`. One expression per pivoted field. Feature entry `node.v2018_2_3.SuperUnpivot` (`firstSoftwareVersionSupportedIn` 2018.2.3) copied from the sample's `maestroMetadata` (English message only).
- `WorldIndicators.tflx` has the same Unpivot form (`usesSmartDefaults true`).

**Other constructs first used here:** Full join (`joinType "full"`, check C1); two-clause join with keys renamed first (`p_eventid`, `p_portid`) to avoid `<field>-1` names; aggregate `COUNTD` (ports Q2). Functions not yet run: `DATEADD` with `INT([ms] / 1000)` on `#1970-01-01#`, `SPLIT`, `TRIM`, `LEN`, `REPLACE`, `CONTAINS`, `STARTSWITH`, `FLOAT`.

**Fallback if Prep refuses the copied Input nodes** (e.g. 0 fields, as version 2 of `flow_dim_date`): a person saves `prep/skeleton_disruptions.tfl` / `prep/skeleton_ports_static.tfl` in Prep with only the Inputs and Outputs (names as in the build sheets), and F11 is switched to `P_tfl_lib.Skeleton` on those files; the steps are unchanged.

Checker: `P00_scan_tfl_expressions.py prep/flow_disruptions.tfl prep/flow_ports_static.tfl` → exit 0 (brace form ok, no date-time comparisons). F11 also checks every link target exists, every node is reachable and every join has one Left and one Right input.

## 14. `flow_merge.tfl` (Phase 3, not yet run)

Script `scripts/P09_write_flow_merge.py`, build sheet `prep/build_sheet_merge.md`. 11 Inputs, 6 Outputs, 60 steps. No skeleton: Output nodes copied from `skeleton_chokepoints.tfl`, the raw ports Input (X7) from `skeleton_dim_date.tfl`; paths `D:\DV_Project_hormuz-ports-main\…`.

**`.hyper` Input node [installed Prep, UI bundle; no Prep-saved example exists].**
- Node `.v1.LoadSql`, baseType `input`: the common Input keys of §3.1 without the text settings, plus `relation: {type: "table", table: "[Extract].[Extract]"}` and `connectionAttributes: {schema: "Extract"}` (`createLoadSqlTable`).
- Connection `.v1.SqlConnection`: `{class: "hyper", dbname: <path>, username: "tableau_internal_user", password: "", "default-settings": "yes"}` (as `getWriteToHyperConnectionAttributes`).
- `fields` from the extract's own schema. **To confirm on open:** each Input shows its fields with date / boolean icons.

**Fallback `P09 --csv`** (writes the same `flow_merge.tfl`): CSV Inputs, date columns read as text, then a `<table> dates` Clean step `MAKEDATE(INT(SPLIT(..)))`. `data/clean` CSVs mix formats (ports_clean, brent_filled, incidents_clean `dd/mm/yyyy`; dim_date, chokepoints_clean and others `M/D/YYYY`), so the writer reads the day/month order of each file. Re-run it if a CSV is rewritten.

**Choices.** P5 has no step of its own: the P4 Clean step is named `master field order`, and column order is set with `fieldOrdinals` (to confirm; M02 only warns on order). Join duplicates assumed `<field>-1`. Unconfirmed: aggregate `AVG`, `COUNTD`, `MIN`, `MAX`; `ROW_NUMBER` with six ORDERBY fields (V1).

Checker: `P00_scan_tfl_expressions.py` exit 0 for both modes.
