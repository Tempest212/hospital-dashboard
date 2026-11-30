# MetroCare Healthcare Intelligence Hub

A hospital analytics and management agent built from the Module 7 workbook, set up for Google AI Studio Build mode. The app has 12 sections (Executive Overview to AI Management Assistant), global date, department and doctor filters, CSV export, a Gemini assistant that calls five data functions, document grounding and management workflows.

All 18 MetroCare CSV files are bundled with the app, so every section opens with real data.

## Files

```
server.ts            Express server: static files (gzip), /api/gemini proxy, /api/health
public/index.html    The app
public/data/         The 18 MetroCare CSV files, unmodified (143,648 records)
package.json         Dependencies: express, compression, @google/genai, tsx, dotenv
metadata.json        AI Studio app name and description
.env.example         GEMINI_API_KEY (and optional GEMINI_MODEL) for running outside AI Studio
agent_setup.md       System instructions, output schema, function declarations, implementation notes (Labs A-B)
test_log.csv         30-question test log: expected (pandas) vs app result, 30 of 30 pass (Lab F)
expected_results.py  Independent pandas calculation of all 30 expected results
```

## Run in Google AI Studio

1. Create a GitHub repository and upload everything in this folder, including `public/data`. Do not upload `node_modules`.
2. In AI Studio, open **Build**, click **+** in the prompt box, choose **Import from GitHub** and select the repository.
3. `GEMINI_API_KEY` is set automatically. To use a different model, add a secret named `GEMINI_MODEL`.
4. In **AI Management Assistant**, set **Answer engine** to **Gemini with function calling**. The **Local function router** works without any API quota.

When asking the AI Studio agent for changes, say: *"Keep the MetroCare functions running in the browser and keep /api/gemini as a thin proxy."*

## Run locally

```
npm install
cp .env.example .env      # add your Gemini API key
npm run dev               # open http://localhost:3000
```

The data loads from `public/data` through the server, so open the app through `npm run dev`, not by double-clicking `index.html`.

## How the assistant works

The browser sends the question, system instructions and function declarations to `/api/gemini`. The server calls Gemini with the API key, which never reaches the browser. When Gemini asks for a function, the browser runs it on the loaded CSVs and sends back the result. Gemini then returns the structured JSON answer. Raw function results are shown under each answer.

## Data handling

- **Counts use distinct IDs**: Patient_ID, Appointment_ID, Claim_ID, Inventory_Record_ID, Staff_ID.
- **Billing department and doctor** are not in the billing file. They are joined from Encounter Master on Encounter_ID. Encounter_ID is unique there, so there is no double counting, and the join matches all 22,000 bills. This lets department and doctor filters apply to revenue.
- **Pharmacy Stock_Status** is blank on 80 records. Headline counts use the recorded status; a derived status (same rule as the 4,920 recorded ones) is reported separately. A cleaned copy can be exported from Pharmacy Inventory. The original file is unchanged.
- **Patient tables** hide Patient_Name, Date_of_Birth and Pincode (system instruction rule 8).
- **OT utilisation** uses completed procedures, Mon-Sat operating days between the first and last Actual_Start, and Daily_Capacity_Hours from OT Master (16 h). It is always labelled estimated.
- **Supplier lead time** comes from Supplier Master (Average_Lead_Time_Days). It matches the inventory file for every supplier.

## Verified results (30-question test set)

All 30 answers from the app match independently calculated pandas results (`expected_results.py`, `test_log.csv`). Counts match exactly; averages and percentages are within the 0.01 tolerance.

| Q | Result | Q | Result |
|---|---|---|---|
| Q01 unique patients | 15,000 | Q16 avg completed procedure duration | 104.98 min |
| Q04 top department by appointments | Neurology | Q17 highest estimated OT utilisation | OT06 (7.00%) |
| Q05 no-show rate | 13.51% | Q18 gross revenue | ₹93,70,29,347 |
| Q07 IPD encounters | 4,567 | Q20 outstanding amount | ₹18,34,14,323.96 |
| Q08 average length of stay | 6.52 days | Q22 denied claims | 1,490 |
| Q09 30-day readmission rate | 1.31% | Q23 provider with most denials | Bharat Health Cover |
| Q10 bed occupancy on 2025-06-30 | 16.00% (48/300) | Q24 average claim TAT (resolved) | 24.39 days |
| Q11 highest ward occupancy | Ward 01 | Q25 low-stock records | 326 |
| Q13 average ED wait | 65.36 min | Q26 near-expiry records (90 days) | 368 |
| Q14 ED visits admitted | 32.53% | Q27 longest supplier lead time | SUP012 (14 days) |
| Q15 OT with most procedures | OT06 | Q29 attendance rate | 91.74% |

## Known limitations

- **Readmission flag inconsistency.** `Readmitted_Within_30_Days` is 0 for every admission, but 62 of the 4,749 discharges with a complete window (`Readmission_Window_Complete = Yes`) have a later admission of the same patient within 30 days. The app reports the calculated 1.31% and shows the recorded flag as a data-quality issue.
- **Q14 rounding.** 1,301 of 4,000 visits is exactly 32.525%. The app rounds half up (32.53); pandas rounds half to even (32.52).
- **Denial reasons.** Denial_Reason is filled on 3,639 claims but only 1,490 are Denied. Reason breakdowns count denied claims only.
- **Document grounding** needs SOP or policy files, which are not in the MetroCare data. It uses keyword retrieval and quotes passages without interpreting them.
- **Historical data.** Nothing in the app is live hospital status.
- **Shared apps use your Gemini quota**, and Gemini wording can vary between runs. The numbers always come from the function results.
